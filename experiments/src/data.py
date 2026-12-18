"""Dataset loaders for Zh -> Vi hallucination experiments (VLSP 2022 with FLORES fallback)."""

import os
from datasets import load_dataset
from huggingface_hub import hf_hub_download

VLSP_REPO = "VLSP2023-MT/ViBidirectionMT-Eval"
VLSP_FILES = {
    "dev": ("VLSP2022/Dev/dev2022.zh.txt", "VLSP2022/Dev/dev2022.vi.txt"),
    "test": ("VLSP2022/Test/public test/test.vi-zh.2022.zh", "VLSP2022/Test/public test/test.vi-zh.2022.vi"),
}


def _load_vlsp_files(split: str, n: int, token: str | None) -> tuple[list[str], list[str]]:
    """Download parallel Zh/Vi text files from VLSP2023-MT/ViBidirectionMT-Eval."""
    if split not in VLSP_FILES:
        raise ValueError(f"Unsupported VLSP split '{split}'; choose from {list(VLSP_FILES)}")
    zh_file, vi_file = VLSP_FILES[split]
    p_zh = hf_hub_download(VLSP_REPO, zh_file, repo_type="dataset", token=token)
    p_vi = hf_hub_download(VLSP_REPO, vi_file, repo_type="dataset", token=token)
    with open(p_zh, encoding="utf-8") as fz, open(p_vi, encoding="utf-8") as fv:
        srcs = fz.read().splitlines()[:n]
        refs = fv.read().splitlines()[:n]
    assert len(srcs) == len(refs) and len(srcs) > 0, f"Misaligned or empty VLSP split '{split}': {len(srcs)} vs {len(refs)}"
    return srcs, refs


def load_zh_vi(
    dataset_name: str = "auto",
    split: str = "dev",
    n: int = 100,
    hf_token: str | None = None,
) -> tuple[list[str], list[str], str]:
    """Return (srcs, refs, used_dataset). Uses VLSP 2022 Zh->Vi first, with FLORES fallback."""
    token = (hf_token or os.environ.get("HF_TOKEN") or "").strip() or None
    if dataset_name in ("auto", "vlsp"):
        try:
            srcs, refs = _load_vlsp_files(split, n, token)
            return srcs, refs, "vlsp"
        except Exception as e:
            if dataset_name == "vlsp":
                raise
            print(f"[WARN] VLSP 2022 unavailable ({e}); falling back to FLORES-200.")

    ds = load_dataset("Muennighoff/flores200", "zho_Hans-vie_Latn", split=f"{split}[:{n}]", token=token)
    srcs, refs = list(ds["sentence_zho_Hans"]), list(ds["sentence_vie_Latn"])
    assert len(srcs) == len(refs) and len(srcs) > 0
    return srcs, refs, "flores"
