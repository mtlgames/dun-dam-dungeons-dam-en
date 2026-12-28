"""docs/boxes.tsv and docs/box_limits.tsv cover script/ (the shots are checked by tools/box_check.py)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import batches  # noqa: E402
import insert  # noqa: E402

ENTRIES = {e["id"]: e for d in insert.docs() for e in d["entries"]}


def test_rows_are_whole():
    assert all(len(r) == 6 and r[1] == "px" for r in batches.tsv(batches.BOXES))
    assert all(len(r) == 3 and r[0] in ENTRIES for r in batches.tsv(batches.LIMITS))


def test_every_string_has_a_box():
    shown = [e for e in ENTRIES.values() if e["status"] in ("todo", "done")]
    assert len(shown) > 17000
    assert all(min(batches.limit(e)) > 0 for e in shown)


def test_a_choice_fits_its_record():
    entry = ENTRIES["EventScriptPack.fbe/001/150~11/001:55"]
    assert any("record" in p for p in batches.width_problems(entry, "A. Let's think about it together"))
    choices = [e for e in ENTRIES.values() if e["box"].endswith("_choice") and e["en"]]
    assert len(choices) > 50
    assert not [e["id"] for e in choices if batches.width_problems(e, e["en"])]


def test_groups_with_their_own_limits_have_one_per_string():
    limited = {r[0] for r in batches.tsv(batches.LIMITS)}
    own = {r[0] for r in batches.tsv(batches.BOXES) if r[4].startswith("own limits")}
    assert not [e["id"] for e in ENTRIES.values() if e["box"] in own and e["status"] in ("todo", "done")
                and e["id"] not in limited]
