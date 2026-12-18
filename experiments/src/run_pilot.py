"""2-GPU capable pilot runner for Qwen2.5 Zh -> Vi hallucination check."""

import argparse
import json
import random
import numpy as np
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from data import load_zh_vi
from metrics import compute_chrf_pp, compute_labse_cosine, has_han_leakage


def set_seed(seed: int) -> None:
    """Fix random seeds for reproducible runs."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def translate_batch(model, tok, srcs: list[str], max_new_tokens: int = 256) -> list[str]:
    """Greedy 1-pass Zh -> Vi translation."""
    hyps = []
    for i, src in enumerate(srcs):
        msgs = [
            {"role": "system", "content": "Translate Chinese to natural Vietnamese. Output only the translation."},
            {"role": "user", "content": src},
        ]
        prompt = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        inputs = tok(prompt, return_tensors="pt").to(model.device)
        with torch.no_grad():
            out = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
        hyp = tok.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()
        hyps.append(hyp)
        if (i + 1) % 20 == 0:
            print(f"Translated {i + 1}/{len(srcs)}")
    return hyps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen2.5-3B-Instruct")
    ap.add_argument("--dataset", choices=["auto", "vlsp", "flores"], default="auto")
    ap.add_argument("--split", default="dev")
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--hf-token", default=None, help="Optional Hugging Face token (or set HF_TOKEN env var)")
    ap.add_argument("--labse-th", type=float, default=0.70)
    ap.add_argument("--out", default="pilot_results.jsonl")
    args = ap.parse_args()

    set_seed(args.seed)
    n_gpus = torch.cuda.device_count()
    srcs, refs, used_dataset = load_zh_vi(args.dataset, args.split, args.n, args.hf_token)
    print(f"Using {n_gpus} GPU(s) | seed={args.seed} | model={args.model} | dataset={used_dataset}[:{len(srcs)}]")

    tok = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForCausalLM.from_pretrained(
        args.model,
        torch_dtype=torch.float16,
        device_map="auto",  # automatically spreads across 2x T4 GPUs when available
    )
    model.eval()

    hyps = translate_batch(model, tok, srcs)
    cos_scores = compute_labse_cosine(srcs, hyps)
    chrf = compute_chrf_pp(hyps, refs)

    han_count = 0
    low_labse_count = 0
    flagged = []
    with open(args.out, "w", encoding="utf-8") as f:
        for i, (s, r, h, c) in enumerate(zip(srcs, refs, hyps, cos_scores)):
            han = has_han_leakage(h)
            low = c < args.labse_th
            han_count += int(han)
            low_labse_count += int(low)
            rec = {"id": i, "src": s, "ref": r, "hyp": h, "labse": round(c, 4), "han_leak": han, "low_labse": low}
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            if han or low:
                flagged.append(rec)

    summary = {
        "model": args.model,
        "dataset": used_dataset,
        "split": args.split,
        "n": len(srcs),
        "seed": args.seed,
        "labse_th": args.labse_th,
        "n_gpus": n_gpus,
        "chrf_pp": round(chrf, 2),
        "han_leakage": han_count,
        "low_labse": low_labse_count,
        "total_flagged": len(flagged),
    }
    with open("pilot_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print(f"\n=== Pilot Summary ({args.model}, n={len(srcs)}, seed={args.seed}) ===")
    print(f"chrF++:          {chrf:.2f}")
    print(f"Han leakage:     {han_count}/{len(srcs)} ({100*han_count/len(srcs):.1f}%)")
    print(f"LaBSE < {args.labse_th}:   {low_labse_count}/{len(srcs)} ({100*low_labse_count/len(srcs):.1f}%)")
    print(f"Total flagged:   {len(flagged)}/{len(srcs)} ({100*len(flagged)/len(srcs):.1f}%)")
    for rec in flagged[:5]:
        print(f"\n[{rec['id']}] LaBSE={rec['labse']} Han={rec['han_leak']}\n  SRC: {rec['src']}\n  HYP: {rec['hyp']}\n  REF: {rec['ref']}")


if __name__ == "__main__":
    main()
