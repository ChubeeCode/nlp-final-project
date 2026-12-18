"""Evaluation metrics: Han-character leakage, LaBSE cosine similarity, and chrF++."""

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
