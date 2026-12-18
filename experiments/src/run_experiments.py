"""Full Zh -> Vi experiment pipeline comparing Branches A, B, C, and D on flagged sentences."""

import argparse
import json
import os
import random
import time
import numpy as np
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from data import load_zh_vi
from metrics import compute_chrf_pp, compute_comet22, compute_labse_cosine, has_han_leakage


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def generate_one(model, tok, system_msg: str, user_msg: str, max_new_tokens: int = 256) -> str:
    msgs = [{"role": "system", "content": system_msg}, {"role": "user", "content": user_msg}]
    prompt = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    inputs = tok(prompt, return_tensors="pt").to(model.device)
    with torch.no_grad():
        out = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
    return tok.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()


def parse_branch_d(raw: str) -> tuple[str, str]:
    """Split Branch D output into (diagnosis, final_translation)."""
    if "FINAL:" in raw:
        diag, final = raw.split("FINAL:", 1)
        return diag.strip(), final.strip()
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    if len(lines) >= 2:
        return lines[0], lines[-1]
    return "", raw.strip()


def score_branch(name: str, srcs, refs, hyps, labse_th: float, run_comet: bool, gpus: int) -> dict:
    cos = compute_labse_cosine(srcs, hyps)
    han = [has_han_leakage(h) for h in hyps]
    res = {
        "branch": name,
        "chrf_pp": round(compute_chrf_pp(hyps, refs), 2),
        "han_leak_pct": round(100.0 * sum(han) / len(hyps), 2),
        "low_labse_pct": round(100.0 * sum(c < labse_th for c in cos) / len(hyps), 2),
        "labse_mean": round(float(np.mean(cos)), 4),
    }
    if run_comet:
        res["comet22"] = round(compute_comet22(srcs, hyps, refs, gpus=min(gpus, 1)), 2)
    return res, cos, han


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen2.5-3B-Instruct")
    ap.add_argument("--dataset", choices=["auto", "vlsp", "flores"], default="vlsp")
    ap.add_argument("--split", default="test")
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--labse-th", type=float, default=0.70)
    ap.add_argument("--out-dir", default="outputs")
    ap.add_argument("--skip-comet", action="store_true")
    args = ap.parse_args()

    set_seed(args.seed)
    os.makedirs(args.out_dir, exist_ok=True)
    n_gpus = torch.cuda.device_count()
    srcs, refs, used_ds = load_zh_vi(args.dataset, args.split, args.n)
    N = len(srcs)
    print(f"Running {used_ds}:{args.split} (N={N}) on {n_gpus} GPU(s), seed={args.seed}")

    tok = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=torch.float16, device_map="auto")
    model.eval()

    # Branch A: 1-pass baseline
    t0 = time.time()
    hyps_a = []
    for i, s in enumerate(srcs):
        hyps_a.append(generate_one(model, tok, "Translate Chinese to natural Vietnamese. Output only the translation.", s))
        if (i + 1) % 100 == 0:
            print(f"[A] {i + 1}/{N}")
    time_a = time.time() - t0

    # Selective Gate: Han leakage OR LaBSE < tau
    cos_a = compute_labse_cosine(srcs, hyps_a)
    han_a = [has_han_leakage(h) for h in hyps_a]
    flagged_ids = [i for i in range(N) if han_a[i] or cos_a[i] < args.labse_th]
    K = len(flagged_ids)
    print(f"[Gate] Flagged {K}/{N} ({100*K/N:.1f}%) | Han={sum(han_a)} | LaBSE<{args.labse_th}={sum(c < args.labse_th for c in cos_a)}")

    # Branches B, C, D on identical flagged_ids (unflagged keep y_a)
    hyps_b, hyps_c, hyps_d = list(hyps_a), list(hyps_a), list(hyps_a)
    diags_d = {}

    t0 = time.time()
    for idx in flagged_ids:
        hyps_b[idx] = generate_one(
            model, tok,
            "Translate Chinese to natural Vietnamese. Do NOT leave any Chinese characters untranslated. Output only the Vietnamese translation.",
            srcs[idx],
        )
    time_b = time_a + (time.time() - t0)

    t0 = time.time()
    for idx in flagged_ids:
        hyps_c[idx] = generate_one(
            model, tok,
            "Rewrite this Vietnamese translation so it is natural Vietnamese with zero untranslated Chinese characters. Output only the rewritten Vietnamese.",
            hyps_a[idx],
        )
    time_c = time_a + (time.time() - t0)

    t0 = time.time()
    for idx in flagged_ids:
        raw_d = generate_one(
            model, tok,
            "Compare the Chinese source and the draft Vietnamese translation. First write 1 short line diagnosing any untranslated Chinese characters, added/wrong meaning, or omissions. Then write the corrected Vietnamese translation on a new line starting with 'FINAL:'.",
            f"Source (Chinese): {srcs[idx]}\nDraft (Vietnamese): {hyps_a[idx]}",
            max_new_tokens=320,
        )
        diag, final_d = parse_branch_d(raw_d)
        diags_d[idx] = diag
        hyps_d[idx] = final_d
    time_d = time_a + (time.time() - t0)

    # Evaluate A, B, C, D
    run_comet = not args.skip_comet
    rows = []
    for name, hyps, calls, dt in [
        ("A_baseline", hyps_a, N, time_a),
        ("B_blind_retrans", hyps_b, N + K, time_b),
        ("C_direct_edit", hyps_c, N + K, time_c),
        ("D_source_guided", hyps_d, N + K, time_d),
    ]:
        metrics_dict, _, _ = score_branch(name, srcs, refs, hyps, args.labse_th, run_comet, n_gpus)
        metrics_dict["llm_calls"] = calls
        metrics_dict["sec"] = round(dt, 1)
        rows.append(metrics_dict)
        print(metrics_dict)

    # Save per-sentence records & summary
    out_jsonl = os.path.join(args.out_dir, f"results_{args.split}.jsonl")
    with open(out_jsonl, "w", encoding="utf-8") as f:
        for i in range(N):
            f.write(json.dumps({
                "id": i, "src": srcs[i], "ref": refs[i], "flagged": i in diags_d or han_a[i] or cos_a[i] < args.labse_th,
                "y_a": hyps_a[i], "y_b": hyps_b[i], "y_c": hyps_c[i], "y_d": hyps_d[i],
                "diag_d": diags_d.get(i, ""),
            }, ensure_ascii=False) + "\n")

    # Export blind judge sample (shuffled branch labels per flagged item)
    judge_path = os.path.join(args.out_dir, f"judge_blind_{args.split}.jsonl")
    with open(judge_path, "w", encoding="utf-8") as f:
        for idx in flagged_ids[:100]:
            items = [("A", hyps_a[idx]), ("B", hyps_b[idx]), ("C", hyps_c[idx]), ("D", hyps_d[idx])]
            random.shuffle(items)
            f.write(json.dumps({
                "id": idx, "src": srcs[idx], "ref": refs[idx],
                "candidates": [{"blind_id": k + 1, "branch": b, "hyp": h} for k, (b, h) in enumerate(items)],
            }, ensure_ascii=False) + "\n")

    summary_path = os.path.join(args.out_dir, f"summary_{args.split}.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump({"dataset": used_ds, "split": args.split, "N": N, "K_flagged": K, "labse_th": args.labse_th, "seed": args.seed, "results": rows}, f, indent=2)


if __name__ == "__main__":
    main()
