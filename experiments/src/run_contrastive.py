"""Selective Contrastive Decoding (Sennrich et al., EACL 2024) on flagged Zh -> Vi sentences."""

import argparse
import gc
import json
import os
import random
import time

os.environ.setdefault("USE_TF", "0")

import numpy as np
import torch
import torch.nn.functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer

from metrics import (
    compute_chrf_pp,
    compute_comet22,
    compute_labse_cosine,
    has_han_leakage,
    load_comet22,
    load_labse,
)

SYS_TRUE = "Translate Chinese to natural Vietnamese. Output only the translation."
SYS_LANG_WRONG = "Rewrite the following sentence in Chinese. Output only Chinese."


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def contrastive_next_token(
    logits_true: torch.Tensor,
    logits_src: torch.Tensor,
    logits_lang: torch.Tensor,
    lambda_src: float = 0.7,
    lambda_lang: float = 0.5,
) -> int:
    """Sennrich et al. (2024) Eq. 1-2 greedy token selection: argmax(p_true - l_src*p_src - l_lang*p_lang)."""
    p_true = F.softmax(logits_true.float(), dim=-1)
    p_src = F.softmax(logits_src.float(), dim=-1)
    p_lang = F.softmax(logits_lang.float(), dim=-1)
    score = p_true - lambda_src * p_src - lambda_lang * p_lang
    return int(torch.argmax(score, dim=-1).item())


def build_prompt(tok, system_msg: str, user_msg: str) -> torch.Tensor:
    msgs = [{"role": "system", "content": system_msg}, {"role": "user", "content": user_msg}]
    text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    return tok(text, return_tensors="pt")["input_ids"]


@torch.no_grad()
def contrastive_decode_one(
    model,
    tok,
    src: str,
    rand_src: str,
    lambda_src: float = 0.7,
    lambda_lang: float = 0.5,
    max_new_tokens: int = 200,
) -> str:
    """Run 3-branch Source- & Language-Contrastive Decoding with KV-cache for one sentence."""
    dev = model.device
    ids_t = build_prompt(tok, SYS_TRUE, src).to(dev)
    ids_s = build_prompt(tok, SYS_TRUE, rand_src).to(dev)
    ids_l = build_prompt(tok, SYS_LANG_WRONG, src).to(dev)

    out_t = model(input_ids=ids_t, use_cache=True)
    out_s = model(input_ids=ids_s, use_cache=True)
    out_l = model(input_ids=ids_l, use_cache=True)

    past_t, past_s, past_l = out_t.past_key_values, out_s.past_key_values, out_l.past_key_values
    generated = []
    eos_id = tok.eos_token_id

    for _ in range(max_new_tokens):
        nxt = contrastive_next_token(
            out_t.logits[0, -1], out_s.logits[0, -1], out_l.logits[0, -1],
            lambda_src=lambda_src, lambda_lang=lambda_lang,
        )
        if nxt == eos_id:
            break
        generated.append(nxt)
        tok_in = torch.tensor([[nxt]], device=dev)
        out_t = model(input_ids=tok_in, past_key_values=past_t, use_cache=True)
        out_s = model(input_ids=tok_in, past_key_values=past_s, use_cache=True)
        out_l = model(input_ids=tok_in, past_key_values=past_l, use_cache=True)
        past_t, past_s, past_l = out_t.past_key_values, out_s.past_key_values, out_l.past_key_values

    return tok.decode(generated, skip_special_tokens=True).strip()


def score_hyps(name: str, srcs, refs, hyps, labse_th: float, labse_model, comet_model, gpus: int) -> dict:
    cos = compute_labse_cosine(srcs, hyps, model=labse_model)
    han = [has_han_leakage(h) for h in hyps]
    res = {
        "branch": name,
        "chrf_pp": round(compute_chrf_pp(hyps, refs), 2),
        "han_leak_pct": round(100.0 * sum(han) / len(hyps), 2),
        "low_labse_pct": round(100.0 * sum(c < labse_th for c in cos) / len(hyps), 2),
        "labse_mean": round(float(np.mean(cos)), 4),
    }
    if comet_model is not None:
        try:
            res["comet22"] = round(compute_comet22(srcs, hyps, refs, model=comet_model, gpus=min(gpus, 1)), 2)
        except Exception as e:
            print(f"[WARN] COMET-22 failed for {name}: {e}")
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-results", required=True, help="Existing results_test.jsonl from run_experiments.py")
    ap.add_argument("--model", default="Qwen/Qwen2.5-3B-Instruct")
    ap.add_argument("--lambda-src", type=float, default=0.7)
    ap.add_argument("--lambda-lang", type=float, default=0.5)
    ap.add_argument("--labse-th", type=float, default=0.70)
    ap.add_argument("--max-flagged", type=int, default=None, help="Cap flagged count for smoke test")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out-dir", default="outputs_cd")
    ap.add_argument("--skip-comet", action="store_true")
    args = ap.parse_args()

    set_seed(args.seed)
    os.makedirs(args.out_dir, exist_ok=True)
    recs = [json.loads(ln) for ln in open(args.from_results, encoding="utf-8") if ln.strip()]
    if args.max_flagged is not None:
        # Keep a small subset containing up to max_flagged flagged items for fast smoke test
        flagged_sub = [r for r in recs if r.get("flagged")][: args.max_flagged]
        clean_sub = [r for r in recs if not r.get("flagged")][: args.max_flagged]
        recs = flagged_sub + clean_sub

    N = len(recs)
    srcs = [r["src"] for r in recs]
    refs = [r["ref"] for r in recs]
    hyps_cd = [r["y_a"] for r in recs]
    flagged_ids = [i for i, r in enumerate(recs) if r.get("flagged")]
    K = len(flagged_ids)

    n_gpus = torch.cuda.device_count()
    print(f"Selective Contrastive Decoding: N={N}, K={K} flagged, l_src={args.lambda_src}, l_lang={args.lambda_lang}")

    tok = AutoTokenizer.from_pretrained(args.model)
    device_map = {"": 0} if n_gpus >= 1 else None
    model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=torch.float16, device_map=device_map)
    model.eval()

    t0 = time.time()
    for step, idx in enumerate(flagged_ids, 1):
        # Pick a deterministic unrelated Chinese source sentence X'
        rand_idx = (idx + 17) % N
        if rand_idx == idx:
            rand_idx = (idx + 1) % N
        hyps_cd[idx] = contrastive_decode_one(
            model, tok, srcs[idx], srcs[rand_idx],
            lambda_src=args.lambda_src, lambda_lang=args.lambda_lang,
        )
        if step % 25 == 0 or step == K:
            print(f"[F_CD] {step}/{K} ({time.time() - t0:.1f}s)")
    cd_sec = time.time() - t0

    # Save immediately before scoring
    out_jsonl = os.path.join(args.out_dir, "results_cd.jsonl")
    with open(out_jsonl, "w", encoding="utf-8") as f:
        for i, r in enumerate(recs):
            row = dict(r)
            row["y_cd"] = hyps_cd[i]
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Saved {out_jsonl}")

    del model
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    labse_model = load_labse(device="cuda:0" if n_gpus >= 1 else "cpu")
    comet_model = None
    if not args.skip_comet:
        try:
            comet_model = load_comet22()
        except Exception as e:
            print(f"[WARN] COMET-22 unavailable ({e})")

    res = score_hyps("F_selective_cd", srcs, refs, hyps_cd, args.labse_th, labse_model, comet_model, n_gpus)
    res["llm_calls_equiv"] = N + 3 * K  # 3 parallel branches on K flagged sentences
    res["cd_sec"] = round(cd_sec, 1)
    print(res)

    with open(os.path.join(args.out_dir, "summary_cd.json"), "w", encoding="utf-8") as f:
        json.dump({
            "model": args.model, "N": N, "K_flagged": K,
            "lambda_src": args.lambda_src, "lambda_lang": args.lambda_lang,
            "seed": args.seed, "result": res,
        }, f, indent=2)


if __name__ == "__main__":
    main()
