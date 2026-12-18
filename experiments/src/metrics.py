"""Evaluation metrics: Han leakage, LaBSE cosine, chrF++, and COMET-22."""

import re
from sacrebleu.metrics import CHRF
from sentence_transformers import SentenceTransformer

HAN_RE = re.compile(r"[\u4e00-\u9fff]")


def has_han_leakage(text: str) -> bool:
    """Return True if text contains any CJK Unified Ideograph."""
    return bool(HAN_RE.search(text))


def compute_labse_cosine(srcs: list[str], hyps: list[str], device: str | None = None) -> list[float]:
    """Compute pairwise LaBSE cosine similarity between source and hypothesis."""
    model = SentenceTransformer("sentence-transformers/LaBSE", device=device)
    emb_s = model.encode(srcs, normalize_embeddings=True, show_progress_bar=False)
    emb_h = model.encode(hyps, normalize_embeddings=True, show_progress_bar=False)
    return (emb_s * emb_h).sum(axis=1).tolist()


def compute_chrf_pp(hyps: list[str], refs: list[str]) -> float:
    """Compute corpus-level chrF++ (word_order=2)."""
    return CHRF(word_order=2).corpus_score(hyps, [refs]).score


def compute_comet22(srcs: list[str], hyps: list[str], refs: list[str], gpus: int = 1) -> float:
    """Compute corpus-level COMET-22 (Unbabel/wmt22-comet-da) in 0-100 scale."""
    from comet import download_model, load_from_checkpoint

    ckpt = download_model("Unbabel/wmt22-comet-da")
    model = load_from_checkpoint(ckpt)
    data = [{"src": s, "mt": h, "ref": r} for s, h, r in zip(srcs, hyps, refs)]
    out = model.predict(data, batch_size=32, gpus=gpus, progress_bar=False)
    return float(out.system_score) * 100.0
