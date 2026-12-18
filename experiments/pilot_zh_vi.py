"""Minimal Week-1 pilot: test Qwen2.5 Zh->Vi hallucinations on FLORES-200 (Kaggle/Colab GPU)."""

import argparse
import json
import re
import torch
from datasets import load_dataset
from sacrebleu.metrics import CHRF
from sentence_transformers import SentenceTransformer
from transformers import AutoModelForCausalLM, AutoTokenizer

HAN_RE = re.compile(r"[\u4e00-\u9fff]")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen2.5-3B-Instruct")
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--labse-th", type=float, default=0.70)
    ap.add_argument("--out", default="pilot_results.jsonl")
    args = ap.parse_args()

    # 1. Load FLORES-200 dev (zho_Hans -> vie_Latn)
    ds = load_dataset("facebook/flores", "zho_Hans-vie_Latn", split=f"dev[:{args.n}]")
    srcs = ds["sentence_zho_Hans"]
    refs = ds["sentence_vie_Latn"]

    # 2. Load Qwen2.5 in FP16
    tok = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForCausalLM.from_pretrained(
        args.model, torch_dtype=torch.float16, device_map="auto"
    )
    model.eval()

    hyps = []
    for i, src in enumerate(srcs):
        msgs = [
            {"role": "system", "content": "Translate Chinese to natural Vietnamese. Output only the translation."},
            {"role": "user", "content": src},
        ]
        prompt = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        inputs = tok(prompt, return_tensors="pt").to(model.device)
        with torch.no_grad():
            out = model.generate(**inputs, max_new_tokens=256, do_sample=False)
        hyp = tok.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()
        hyps.append(hyp)
        if (i + 1) % 20 == 0:
            print(f"Translated {i + 1}/{len(srcs)}")

    # 3. Compute LaBSE cosine + Han leakage + chrF++
    labse = SentenceTransformer("sentence-transformers/LaBSE")
    emb_s = labse.encode(srcs, normalize_embeddings=True, show_progress_bar=False)
    emb_h = labse.encode(hyps, normalize_embeddings=True, show_progress_bar=False)
    cos_scores = (emb_s * emb_h).sum(axis=1).tolist()

    chrf = CHRF(word_order=2).corpus_score(hyps, [refs]).score

    han_count = 0
    low_labse_count = 0
    flagged = []
    with open(args.out, "w", encoding="utf-8") as f:
        for i, (s, r, h, c) in enumerate(zip(srcs, refs, hyps, cos_scores)):
            has_han = bool(HAN_RE.search(h))
            low_cos = c < args.labse_th
            han_count += int(has_han)
            low_labse_count += int(low_cos)
            rec = {"id": i, "src": s, "ref": r, "hyp": h, "labse": round(c, 4), "han_leak": has_han, "low_labse": low_cos}
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            if has_han or low_cos:
                flagged.append(rec)

    print(f"\n=== Pilot Summary ({args.model}, n={len(srcs)}) ===")
    print(f"chrF++:          {chrf:.2f}")
    print(f"Han leakage:     {han_count}/{len(srcs)} ({100*han_count/len(srcs):.1f}%)")
    print(f"LaBSE < {args.labse_th}:   {low_labse_count}/{len(srcs)} ({100*low_labse_count/len(srcs):.1f}%)")
    print(f"Total flagged:   {len(flagged)}/{len(srcs)} ({100*len(flagged)/len(srcs):.1f}%)")
    print("\n--- Sample flagged outputs (up to 5) ---")
    for rec in flagged[:5]:
        print(f"[{rec['id']}] LaBSE={rec['labse']} Han={rec['han_leak']}\n  SRC: {rec['src']}\n  HYP: {rec['hyp']}\n  REF: {rec['ref']}")


if __name__ == "__main__":
    main()
