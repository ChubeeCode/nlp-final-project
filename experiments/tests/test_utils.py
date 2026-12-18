"""Minimal unit tests for non-trivial parsing and leakage checks."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metrics import has_han_leakage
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


if __name__ == "__main__":
    test_parse_branch_d()
    test_has_han_leakage()
    print("All unit tests passed.")
