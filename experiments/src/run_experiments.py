"""Zh -> Vi experiment pipeline comparing Branches A, B, C, and D on flagged sentences."""

import argparse
import gc
import json
import os
import random
import re
import time

# Prevent transformers from importing Kaggle's preinstalled TensorFlow
os.environ.setdefault("USE_TF", "0")

import numpy as np
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from data import load_zh_vi
from metrics import (
    compute_chrf_pp,
    compute_comet22,
    compute_labse_cosine,
    has_han_leakage,
    load_comet22,
    load_labse,
)

FINAL_RE = re.compile(r"final\s*:", re.IGNORECASE)


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def generate_batch(
    model,
    tok,
    system_msg: str,
    user_msgs: list[str],
    batch_size: int = 16,
    max_new_tokens: int = 256,
    tag: str = "",
) -> list[str]:
    """Greedy batched generation with left-padding."""
    if not user_msgs:
        return []
    outputs = []
    total = len(user_msgs)
    for start in range(0, total, batch_size):
        chunk = user_msgs[start : start + batch_size]
        prompts = [
            tok.apply_chat_template(
                [{"role": "system", "content": system_msg}, {"role": "user", "content": u}],
                tokenize=False,
                add_generation_prompt=True,
            )
            for u in chunk
        ]
        inputs = tok(prompts, return_tensors="pt", padding=True).to(model.device)
        prompt_len = inputs["input_ids"].shape[1]
        with torch.no_grad():
            gen = model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                do_sample=False,
                pad_token_id=tok.pad_token_id,
            )
        for row in gen:
            outputs.append(tok.decode(row[prompt_len:], skip_special_tokens=True).strip())
        done = min(start + batch_size, total)
        if tag and (done == total or done % 100 < batch_size):
            print(f"[{tag}] {done}/{total}")
    return outputs


def parse_branch_d(raw: str, fallback: str) -> tuple[str, str]:
    """Split Branch D output into (diagnosis, final_translation); falls back if empty."""
    parts = FINAL_RE.split(raw, maxsplit=1)
    if len(parts) == 2:
        diag, final = parts[0].strip(), parts[1].strip()
        return diag, (final or fallback)
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    if len(lines) >= 2:
        return lines[0], (lines[-1] or fallback)
    return "", (raw.strip() or fallback)


def score_branch(name: str, srcs, refs, hyps, labse_th: float, labse_model, comet_model, gpus: int) -> dict:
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
            print(f"[WARN] COMET-22 scoring failed for {name} ({e}); skipping COMET-22.")
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen2.5-3B-Instruct")
    ap.add_argument("--dataset", choices=["auto", "vlsp", "flores"], default="vlsp")
    ap.add_argument("--split", default="test")
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--labse-th", type=float, default=0.70)
    ap.add_argument("--out-dir", default="outputs")
    ap.add_argument("--from-results", default=None, help="Score an existing results_<split>.jsonl without re-running LLM")
    ap.add_argument("--baseline-only", action="store_true", help="Run Branch A + Gate only (pilot mode)")
    ap.add_argument("--skip-comet", action="store_true")
    args = ap.parse_args()

    set_seed(args.seed)
    os.makedirs(args.out_dir, exist_ok=True)
    n_gpus = torch.cuda.device_count()

    if args.from_results:
        recs = [json.loads(ln) for ln in open(args.from_results, encoding="utf-8") if ln.strip()]
        srcs = [r["src"] for r in recs]
        refs = [r["ref"] for r in recs]
        hyps_a = [r["y_a"] for r in recs]
        hyps_b = [r["y_b"] for r in recs]
        hyps_c = [r["y_c"] for r in recs]
        hyps_d = [r["y_d"] for r in recs]
        N = len(recs)
        K = sum(bool(r.get("flagged")) for r in recs)
        used_ds = args.dataset
        time_a = time_b = time_c = time_d = 0.0
        labse_dev = "cuda:0" if n_gpus >= 1 else "cpu"
        labse_model = load_labse(device=labse_dev)
        print(f"Loaded {N} saved results (K={K} flagged) from {args.from_results}")
    else:
        srcs, refs, used_ds = load_zh_vi(args.dataset, args.split, args.n)
        N = len(srcs)
        print(f"Running {used_ds}:{args.split} (N={N}, batch={args.batch_size}) on {n_gpus} GPU(s), seed={args.seed}")

        tok = AutoTokenizer.from_pretrained(args.model)
        tok.padding_side = "left"
        if tok.pad_token is None:
            tok.pad_token = tok.eos_token

        # Qwen2.5-3B FP16 (~6 GB) fits on a single T4 without PCIe split overhead
        device_map = {"": 0} if n_gpus >= 1 else None
        model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=torch.float16, device_map=device_map)
        model.eval()

        # Branch A: 1-pass baseline
        t0 = time.time()
        hyps_a = generate_batch(
            model, tok,
            "Translate Chinese to natural Vietnamese. Output only the translation.",
            srcs, batch_size=args.batch_size, tag="A",
        )
        time_a = time.time() - t0

        # Selective Gate (load LaBSE once; keep on GPU 1 if 2 GPUs, else CPU/GPU 0)
        labse_dev = "cuda:1" if n_gpus >= 2 else ("cuda:0" if n_gpus == 1 else "cpu")
        labse_model = load_labse(device=labse_dev)
        cos_a = compute_labse_cosine(srcs, hyps_a, model=labse_model)
        han_a = [has_han_leakage(h) for h in hyps_a]
        flagged_ids = [i for i in range(N) if han_a[i] or cos_a[i] < args.labse_th]
        flagged_set = set(flagged_ids)
        K = len(flagged_ids)
        print(f"[Gate] Flagged {K}/{N} ({100*K/N:.1f}%) | Han={sum(han_a)} | LaBSE<{args.labse_th}={sum(c < args.labse_th for c in cos_a)}")

        hyps_b, hyps_c, hyps_d = list(hyps_a), list(hyps_a), list(hyps_a)
        diags_d = {}
        time_b = time_c = time_d = time_a

        if not args.baseline_only and flagged_ids:
            flagged_srcs = [srcs[i] for i in flagged_ids]
            flagged_drafts = [hyps_a[i] for i in flagged_ids]

            t0 = time.time()
            rep_b = generate_batch(
                model, tok,
                "Translate Chinese to natural Vietnamese. Do NOT leave any Chinese characters untranslated. Output only the Vietnamese translation.",
                flagged_srcs, batch_size=args.batch_size, tag="B",
            )
            for idx, h in zip(flagged_ids, rep_b):
                hyps_b[idx] = h
            time_b = time_a + (time.time() - t0)

            t0 = time.time()
            rep_c = generate_batch(
                model, tok,
                "Rewrite this Vietnamese translation so it is natural Vietnamese with zero untranslated Chinese characters. Output only the rewritten Vietnamese.",
                flagged_drafts, batch_size=args.batch_size, tag="C",
            )
            for idx, h in zip(flagged_ids, rep_c):
                hyps_c[idx] = h
            time_c = time_a + (time.time() - t0)

            t0 = time.time()
            d_prompts = [f"Source (Chinese): {s}\nDraft (Vietnamese): {d}" for s, d in zip(flagged_srcs, flagged_drafts)]
            raw_ds = generate_batch(
                model, tok,
                "Compare the Chinese source and the draft Vietnamese translation. First write 1 short line diagnosing any untranslated Chinese characters, added/wrong meaning, or omissions. Then write the corrected Vietnamese translation on a new line starting with 'FINAL:'.",
                d_prompts, batch_size=args.batch_size, max_new_tokens=320, tag="D",
            )
            for idx, raw_d in zip(flagged_ids, raw_ds):
                diag, final_d = parse_branch_d(raw_d, fallback=hyps_a[idx])
                diags_d[idx] = diag
                hyps_d[idx] = final_d
            time_d = time_a + (time.time() - t0)

        # Save raw generations immediately BEFORE scoring so GPU/COMET errors cannot lose work
        out_jsonl = os.path.join(args.out_dir, f"results_{args.split}.jsonl")
        with open(out_jsonl, "w", encoding="utf-8") as f:
            for i in range(N):
                f.write(json.dumps({
                    "id": i, "src": srcs[i], "ref": refs[i], "flagged": i in flagged_set,
                    "y_a": hyps_a[i], "y_b": hyps_b[i], "y_c": hyps_c[i], "y_d": hyps_d[i],
                    "diag_d": diags_d.get(i, ""),
                }, ensure_ascii=False) + "\n")
        print(f"Saved generations to {out_jsonl}")

        # Export truly blind judge sample + separate answer key
        if not args.baseline_only and flagged_ids:
            judge_path = os.path.join(args.out_dir, f"judge_blind_{args.split}.jsonl")
            key_path = os.path.join(args.out_dir, f"judge_key_{args.split}.json")
            key_map = {}
            with open(judge_path, "w", encoding="utf-8") as f:
                for idx in flagged_ids[:100]:
                    items = [("A", hyps_a[idx]), ("B", hyps_b[idx]), ("C", hyps_c[idx]), ("D", hyps_d[idx])]
                    random.shuffle(items)
                    key_map[str(idx)] = {str(k + 1): b for k, (b, _) in enumerate(items)}
                    f.write(json.dumps({
                        "id": idx, "src": srcs[idx], "ref": refs[idx],
                        "candidates": [{"blind_id": k + 1, "hyp": h} for k, (_, h) in enumerate(items)],
                    }, ensure_ascii=False) + "\n")
            with open(key_path, "w", encoding="utf-8") as f:
                json.dump(key_map, f, indent=2)

        # Free LLM VRAM before loading COMET-22
        del model
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    comet_model = None
    if not args.skip_comet:
        try:
            comet_model = load_comet22()
        except Exception as e:
            print(f"[WARN] COMET-22 unavailable ({e}); continuing without COMET-22.")

    branches = [("A_baseline", hyps_a, N, time_a)]
    if not args.baseline_only:
        branches += [
            ("B_blind_retrans", hyps_b, N + K, time_b),
            ("C_direct_edit", hyps_c, N + K, time_c),
            ("D_source_guided", hyps_d, N + K, time_d),
        ]

    rows = []
    for name, hyps, calls, dt in branches:
        m = score_branch(name, srcs, refs, hyps, args.labse_th, labse_model, comet_model, n_gpus)
        m["llm_calls"] = calls
        m["sec"] = round(dt, 1)
        rows.append(m)
        print(m)

    summary_path = os.path.join(args.out_dir, f"summary_{args.split}.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump({
            "model": args.model, "dataset": used_ds, "split": args.split,
            "N": N, "K_flagged": K, "labse_th": args.labse_th, "seed": args.seed,
            "batch_size": args.batch_size, "results": rows,
        }, f, indent=2)


if __name__ == "__main__":
    main()
