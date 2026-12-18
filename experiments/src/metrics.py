"""Evaluation metrics: Han leakage, LaBSE cosine, chrF++, and COMET-22."""

import re
from sacrebleu.metrics import CHRF

HAN_RE = re.compile(r"[\u4e00-\u9fff]")


def has_han_leakage(text: str) -> bool:
    """Return True if text contains any CJK Unified Ideograph."""
    return bool(HAN_RE.search(text))


def load_labse(device: str | None = None):
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer("sentence-transformers/LaBSE", device=device)


def compute_labse_cosine(srcs: list[str], hyps: list[str], model=None) -> list[float]:
    """Compute pairwise LaBSE cosine similarity, reusing a loaded model when passed."""
    m = model or load_labse()
    emb_s = m.encode(srcs, normalize_embeddings=True, show_progress_bar=False)
    emb_h = m.encode(hyps, normalize_embeddings=True, show_progress_bar=False)
    return (emb_s * emb_h).sum(axis=1).tolist()


def compute_chrf_pp(hyps: list[str], refs: list[str]) -> float:
    """Compute corpus-level chrF++ (word_order=2)."""
    return CHRF(word_order=2).corpus_score(hyps, [refs]).score


def load_comet22():
    from comet import download_model, load_from_checkpoint

    ckpt = download_model("Unbabel/wmt22-comet-da")
    m = load_from_checkpoint(ckpt)
    # Compat shim for transformers 5.x where XLMRoberta (add_pooling_layer=False) returns 2 items
    orig_fwd = m.encoder.model.forward

    def _compat_fwd(*args, **kwargs):
        out = orig_fwd(*args, **kwargs)
        if isinstance(out, tuple) and len(out) == 2:
            return (out[0], None, out[1])
        return out

    m.encoder.model.forward = _compat_fwd
    return m


def compute_comet22(srcs: list[str], hyps: list[str], refs: list[str], model=None, gpus: int = 1) -> float:
    """Compute corpus-level COMET-22 (0-100 scale), reusing a loaded model when passed."""
    m = model or load_comet22()
    data = [{"src": s, "mt": h, "ref": r} for s, h, r in zip(srcs, hyps, refs)]
    out = m.predict(data, batch_size=32, gpus=gpus, progress_bar=False)
    return float(out.system_score) * 100.0
