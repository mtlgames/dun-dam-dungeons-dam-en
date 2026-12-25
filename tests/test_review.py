"""Reading reviewer reports (tools/review.py) and the text checks added after the phase 6 review (tools/batches.py)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import batches  # noqa: E402
import review  # noqa: E402


@pytest.mark.parametrize("cell, want", [
    (" -san, ", "-san, "),        # between names: the blank is text
    (" , ", ", "),
    (" `, `", ", "),
    (" Use", "Use"),
    (" about to leave--  ", "about to leave--"),  # two blanks: a Markdown line break
    (" **`Use`**", "Use"),
    (" ", ""),
])
def test_english_keeps_a_meant_blank(cell, want):
    assert review.english(cell) == want


def problems(jp, en):
    entry = {"id": "x", "box": "x_line", "jp": jp, "en": en}
    return [p for p in batches.problems(entry, en, [(["マクサ"], ["Macsa"], [])]) if "honorific" in p or "quote" in p]


def test_quotes_and_honorifics(monkeypatch):
    monkeypatch.setattr(batches, "width_problems", lambda entry, en: [])
    assert problems("「はい」", '"Yes.') and not problems("「はい」", '"Yes."')
    assert not problems("「はい", '"Yes.')
    assert problems("{var:04}さん", "{var:04}") and not problems("{var:04}さん", "{var:04}-san")
    assert not problems("{var:04}くーん", "{var:04}-kuuun~")
    assert not problems("{var:04}くん", "{var:04}-kuuun~")
    assert problems("マクサ殿", "Macsa") and not problems("マクサ殿", "Sir Macsa") and not problems("マクサ殿", "Macsa-dono")
