"""Lines in a spiky shout box start 3 px further in (tools/engine.py, SHOUT_LINE), so they have 3 px less."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import ai33  # noqa: E402
import batches  # noqa: E402
import engine  # noqa: E402
import insert  # noqa: E402
import leafcache  # noqa: E402

OPEN_WINDOW, CLOSE_WINDOW, SHOUT = 15, 16, 2
WIDTH = 232 - 8 - engine.SHOUT_IN + 1      # the canvas from the first pixel on; a line's last px is letter spacing

FIRST_ROW = 216                            # its right end is beside a notch of the border


def shouted():
    entries = {e["id"]: e for d in insert.docs() for e in d["entries"]}
    for pack in ("EventScriptPack.fbe", "CharaScriptPack.fbe", "ShopScriptPack.fbe"):
        for path, data in leafcache.leaves(pack):
            if data[:4] != b"AI33":
                continue
            kind = 0
            for _, op, args in ai33.instructions(data):
                if op in (OPEN_WINDOW, CLOSE_WINDOW):
                    kind = args[0][1] if op == OPEN_WINDOW else 0
                elif op == ai33.LINE and kind == SHOUT:
                    entry = entries.get(f"{path.rsplit('/', 1)[0]}/001:{args[0][1]}")
                    if entry and entry["en"]:
                        yield entry


def test_shout_lines_fit():
    entries = list(shouted())
    assert len(entries) > 300
    wide = [(e["id"], line) for e in entries for row, line in enumerate(e["en"].split("\n"))
            if batches.width(line, e) > (WIDTH if row else FIRST_ROW)]
    assert not wide
