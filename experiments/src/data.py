"""Dataset loaders for Zh -> Vi hallucination pilot (VLSP 2022 with FLORES-200 fallback)."""

import os
from datasets import load_dataset


def _extract_vlsp_pairs(ds) -> tuple[list[str], list[str]]:
    """Extract (zh, vi) lists from VLSP dataset regardless of flat or nested schema."""
    cols = ds.column_names
    if "zh" in cols and "vi" in cols:
        return list(ds["zh"]), list(ds["vi"])
    if "translation" in cols:
        return [r["zh"] for r in ds["translation"]], [r["vi"] for r in ds["translation"]]
    if "src" in cols and "tgt" in cols:
        return list(ds["src"]), list(ds["tgt"])
    raise ValueError(f"Unexpected VLSP columns: {cols}")


def load_zh_vi(
    dataset_name: str = "auto",
    split: str = "dev",
    n: int = 100,
    hf_token: str | None = None,
) -> tuple[list[str], list[str], str]:
    """Return (srcs, refs, used_dataset). Tries VLSP 2022 first when dataset_name='auto'."""
    token = hf_token or os.environ.get("HF_TOKEN")
    if dataset_name in ("auto", "vlsp"):
        try:
            vlsp_split = "validation" if split == "dev" else split
            ds = load_dataset(
                "VLSP2023-MT/ViBidirectionMT-Eval",
                split=f"{vlsp_split}[:{n}]",
                token=token,
            )
            srcs, refs = _extract_vlsp_pairs(ds)
            return srcs, refs, "vlsp"
        except Exception as e:
            if dataset_name == "vlsp":
                raise
            print(f"[WARN] VLSP 2022 unavailable ({e}); falling back to FLORES-200.")

    ds = load_dataset("facebook/flores", "zho_Hans-vie_Latn", split=f"{split}[:{n}]")
    return list(ds["sentence_zho_Hans"]), list(ds["sentence_vie_Latn"]), "flores"
