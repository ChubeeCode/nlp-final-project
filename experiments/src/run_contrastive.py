"""Exact Sennrich et al. (EACL 2024, §5 & App. E) Language-Contrastive Decoding for LLMs on flagged Zh -> Vi sentences."""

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

# Exact Appendix E prompt template from Sennrich et al. (EACL 2024), varying ONLY the target language
SYS_TMPL = (
    "You are a machine translation system that translates sentences from Chinese to {tgt_lang}. "
    "You just respond with the translation, without any additional comments."
)
USR_TMPL = "{src}\nTranslate to {tgt_lang}"


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def contrastive_next_tokens(
    logits_true: torch.Tensor,
    logits_lang: torch.Tensor,
    lambda_lang: float = 0.3,
    logits_src: torch.Tensor | None = None,
    lambda_src: float = 0.0,
) -> torch.Tensor:
    """Sennrich et al. (2024) Eq. 2 (and optional Eq. 1): argmax(p_true - l_lang*p_lang - l_src*p_src)."""
    score = F.softmax(logits_true.float(), dim=-1) - lambda_lang * F.softmax(logits_lang.float(), dim=-1)
    if logits_src is not None and lambda_src > 0.0:
        score = score - lambda_src * F.softmax(logits_src.float(), dim=-1)
    return torch.argmax(score, dim=-1)


def build_chat_prompts(tok, srcs: list[str], tgt_lang: str) -> list[str]:
    sys_msg = SYS_TMPL.format(tgt_lang=tgt_lang)
    return [
        tok.apply_chat_template(
            [
                {"role": "system", "content": sys_msg},
                {"role": "user", "content": USR_TMPL.format(src=s, tgt_lang=tgt_lang)},
            ],
            tokenize=False,
            add_generation_prompt=True,
        )
        for s in srcs
    ]


@torch.no_grad()
def language_contrastive_decode_batch(
    model,
    tok,
    srcs: list[str],
    lambda_lang: float = 0.3,
    batch_size: int = 8,
    max_new_tokens: int = 200,
) -> list[str]:
    """Batched 2-branch Language-Contrastive Decoding (Sennrich et al., 2024 §5, Eq. 2) with KV-cache."""
    dev = model.device
    eos_id = tok.eos_token_id
    results = []
    total = len(srcs)

    for start in range(0, total, batch_size):
        chunk = srcs[start : start + batch_size]
        bsz = len(chunk)
        # True prompts (Chinese -> Vietnamese) and Contrastive prompts (Chinese -> Chinese)
        prompts_t = build_chat_prompts(tok, chunk, "Vietnamese")
        prompts_l = build_chat_prompts(tok, chunk, "Chinese")

        enc_t = tok(prompts_t, return_tensors="pt", padding=True).to(dev)
        enc_l = tok(prompts_l, return_tensors="pt", padding=True).to(dev)

        out_t = model(input_ids=enc_t["input_ids"], attention_mask=enc_t["attention_mask"], use_cache=True)
        out_l = model(input_ids=enc_l["input_ids"], attention_mask=enc_l["attention_mask"], use_cache=True)

        past_t, past_l = out_t.past_key_values, out_l.past_key_values
        mask_t, mask_l = enc_t["attention_mask"], enc_l["attention_mask"]

        finished = torch.zeros(bsz, dtype=torch.bool, device=dev)
        gen_tokens = [[] for _ in range(bsz)]

        for _ in range(max_new_tokens):
            nxt = contrastive_next_tokens(out_t.logits[:, -1, :], out_l.logits[:, -1, :], lambda_lang=lambda_lang)
            nxt = torch.where(finished, torch.full_like(nxt, eos_id), nxt)
            for b in range(bsz):
                if not finished[b]:
                    tok_id = int(nxt[b].item())
                    if tok_id == eos_id:
                        finished[b] = True
                    else:
                        gen_tokens[b].append(tok_id)
            if bool(finished.all()):
                break

            tok_in = nxt.unsqueeze(1)
            ones = torch.ones((bsz, 1), dtype=mask_t.dtype, device=dev)
            mask_t = torch.cat([mask_t, ones], dim=1)
            mask_l = torch.cat([mask_l, ones], dim=1)
            out_t = model(input_ids=tok_in, attention_mask=mask_t, past_key_values=past_t, use_cache=True)
            out_l = model(input_ids=tok_in, attention_mask=mask_l, past_key_values=past_l, use_cache=True)
            past_t, past_l = out_t.past_key_values, out_l.past_key_values

        for b in range(bsz):
            results.append(tok.decode(gen_tokens[b], skip_special_tokens=True).strip())

        done = min(start + batch_size, total)
        if done == total or done % 40 < batch_size:
            print(f"[F_LangCD] {done}/{total}")

    return results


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
    ap.add_argument("--lambda-lang", type=float, default=0.3, help="Sennrich §5 App. D optimal range: 0.3-0.5")
    ap.add_argument("--batch-size", type=int, default=8)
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
    print(f"Sennrich §5 Selective Language-CD: N={N}, K={K} flagged, lambda_lang={args.lambda_lang}, batch={args.batch_size}")

    tok = AutoTokenizer.from_pretrained(args.model)
    tok.padding_side = "left"
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token

    device_map = {"": 0} if n_gpus >= 1 else None
    model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=torch.float16, device_map=device_map)
    model.eval()

    t0 = time.time()
    flagged_srcs = [srcs[i] for i in flagged_ids]
    repaired = language_contrastive_decode_batch(
        model, tok, flagged_srcs, lambda_lang=args.lambda_lang, batch_size=args.batch_size
    )
    for idx, hyp in zip(flagged_ids, repaired):
        hyps_cd[idx] = hyp
    cd_sec = time.time() - t0

    # Save immediately before scoring
    out_jsonl = os.path.join(args.out_dir, "results_cd.jsonl")
    with open(out_jsonl, "w", encoding="utf-8") as f:
        for i, r in enumerate(recs):
            row = dict(r)
            row["y_lang_cd"] = hyps_cd[i]
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Saved {out_jsonl} ({cd_sec:.1f}s)")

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

    res = score_hyps(f"F_lang_cd_{args.lambda_lang}", srcs, refs, hyps_cd, args.labse_th, labse_model, comet_model, n_gpus)
    res["llm_calls_equiv"] = N + 2 * K  # 2 parallel branches on K flagged sentences
    res["cd_sec"] = round(cd_sec, 1)
    print(res)

    with open(os.path.join(args.out_dir, "summary_cd.json"), "w", encoding="utf-8") as f:
        json.dump({
            "model": args.model, "N": N, "K_flagged": K,
            "method": "Sennrich et al. (EACL 2024) §5 Language-Contrastive Decoding (Eq. 2, App. E)",
            "lambda_lang": args.lambda_lang, "seed": args.seed, "result": res,
        }, f, indent=2)


if __name__ == "__main__":
    main()
