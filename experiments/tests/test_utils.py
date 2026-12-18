"""Minimal unit tests for non-trivial parsing and leakage checks."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import torch
from metrics import has_han_leakage
from run_contrastive import contrastive_next_token
from run_experiments import parse_branch_d


def test_parse_branch_d():
    # Standard uppercase FINAL:
    assert parse_branch_d("Missing word.\nFINAL: Xin chào", "draft") == ("Missing word.", "Xin chào")
    # Case-insensitive Final: with newline after colon
    assert parse_branch_d("Leak fixed.\nFinal:\nCô Dung đã viết", "draft") == ("Leak fixed.", "Cô Dung đã viết")
    # Empty after FINAL: falls back to draft
    assert parse_branch_d("Looks fine.\nFINAL:   ", "draft_ok") == ("Looks fine.", "draft_ok")
    # No FINAL: marker, two lines
    assert parse_branch_d("Fixed leakage\nBản dịch sạch", "draft") == ("Fixed leakage", "Bản dịch sạch")
    # Completely empty output falls back to draft
    assert parse_branch_d("   ", "draft_ok") == ("", "draft_ok")


def test_has_han_leakage():
    assert has_han_leakage("Người朝鲜 gọi ông") is True
    assert has_han_leakage("Người Triều Tiên gọi ông") is False


def test_comet_tuple_shim():
    # Verify 2-tuple (transformers 5.x) -> 3-tuple (comet 2.2.x) behavior
    def _wrap(fn):
        def _compat(*args, **kwargs):
            out = fn(*args, **kwargs)
            return (out[0], None, out[1]) if isinstance(out, tuple) and len(out) == 2 else out
        return _compat

    assert _wrap(lambda: ("h", ["l1"]))() == ("h", None, ["l1"])
    assert _wrap(lambda: ("h", "p", ["l1"]))() == ("h", "p", ["l1"])


def test_contrastive_next_token():
    # Token 0 has slightly higher true prob, but is also very high under wrong lang -> token 1 should win
    lt = torch.tensor([2.0, 1.9, -5.0])
    ls = torch.tensor([0.0, 0.0, 0.0])
    ll = torch.tensor([5.0, -5.0, -5.0])
    assert contrastive_next_token(lt, ls, ll, lambda_src=0.7, lambda_lang=0.5) == 1


if __name__ == "__main__":
    test_parse_branch_d()
    test_has_han_leakage()
    test_comet_tuple_shim()
    test_contrastive_next_token()
    print("All unit tests passed.")
