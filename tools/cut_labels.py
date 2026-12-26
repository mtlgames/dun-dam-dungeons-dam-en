"""Labels cut by a redraw: a screen wipes a rectangle to write new numbers, and the rectangle covers the end of a label.

    python -X utf8 tools/cut_labels.py [RUNS ...] [--rom build/dun-dam_en.nds]

RUNS (default: work/qa/menus) hold run folders whose log.txt has the DRAW and CLEAR lines of tools/debug/drawlog.lua. Prints
each text that a wipe cut in two on the left or right and that was not drawn again right after it, or whose rest shows
beside the next text at its place, with the rectangle. Exit 1 when there is one."""
import argparse
import re
import sys
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import engine  # noqa: E402
import nftr  # noqa: E402

LINE = re.compile(r"(DRAW|CLEAR) (\d+) (\S+) (.*)")
ROW = 16          # height of a line
SOON = 8          # frames within which a redraw belongs to the wipe
CELL = 12         # height of a line without its leading
CENTRE, RIGHT = 0x10, 0x20     # flags: x is the middle or the right edge of the text


def files(folder, path=""):
    for i, name in enumerate(folder.files):
        yield path + name, folder.firstID + i
    for name, sub in folder.folders:
        yield from files(sub, path + name + "/")


def font_of(rom):
    return next(nftr.Font(rom.files[i]) for name, i in files(rom.filenames) if name.upper().endswith("NFTR"))


def width(font, data, spacing):
    """(advance, first inked column, last inked column + 1) of a line."""
    px, at, first, ink = 0, 0, 0, 0
    spacing -= data[:1] == bytes([engine.TIGHT])
    while at < len(data):
        two = 0x81 <= data[at] < 0xA0 or data[at] >= 0xE0
        code = int.from_bytes(data[at:at + 2], "big") if two else data[at]
        glyph = font.cmap.get(code)
        if glyph is not None:
            bearing, inked, advance = font.widths(glyph)
            if data[at:at + 1] != b" " and code != 0x8140 and inked:
                first = first if ink else px + bearing
                ink = px + bearing + inked
            px += advance
        px += spacing
        at += 2 if two else 1
    return px, first, ink


def cuts(log, font):
    """{(text, x, y, rectangle)} of one run."""
    # (layer, x, y) -> (text, first column, columns); its columns still on screen; wipes waiting for a redraw
    alive, left, pending, out = {}, {}, [], set()
    for kind, frame, layer, rest in LINE.findall(log):
        frame, parts = int(frame), rest.split()
        for key, _, data, rect in [p for p in pending if frame - p[1] > SOON]:
            out.add((data, key[1], key[2], rect))
        pending = [p for p in pending if frame - p[1] <= SOON]
        if kind == "DRAW":
            _, _, x, y, flags, spacing, leading, text = parts
            x, flags = int(x), int(flags, 16)
            for n, data in enumerate(bytes.fromhex(text).split(b"\n")):
                if b"\xff" in data:
                    continue
                advance, first, ink = width(font, data, int(spacing))
                start = x - (advance if flags & RIGHT else advance // 2 if flags & CENTRE else 0)
                key = layer, x, int(y) + n * (CELL + int(leading))
                old, wiped = alive.pop(key, None), left.pop(key, None)
                # what an earlier wipe left of the old text, past the end of the new one
                if wiped and not wiped <= set(range(start, start + advance)):
                    rect = next((p[3] for p in pending if p[0] == key), "")
                    out.add((old[0], x, key[2], rect))
                pending = [p for p in pending if p[0] != key]
                if ink:
                    alive[key] = data, start + first, ink - first
        else:
            rx, ry, rw, rh = map(int, parts)
            for key, (data, start, ink) in list(alive.items()):
                if key[0] != layer or key[2] + ROW - 4 <= ry or key[2] + 4 >= ry + rh:
                    continue
                rest_of = left.setdefault(key, set(range(start, start + ink)))
                before = len(rest_of)
                rest_of -= set(range(rx, rx + rw))
                if not rest_of:                                    # one wipe or several took all of it: a new page
                    del alive[key], left[key]
                    pending = [p for p in pending if p[0] != key]
                elif len(rest_of) < before:
                    pending.append((key, frame, data, (rx, ry, rw, rh)))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="*", type=Path, default=[Path("work/qa/menus")])
    ap.add_argument("--rom", type=Path, default=Path("build/dun-dam_en.nds"))
    a = ap.parse_args()
    font = font_of(ndspy.rom.NintendoDSRom.fromFile(a.rom))
    found, logs = {}, [p for run in a.runs for p in sorted(run.glob("*/log.txt")) if p.parent.name[0] != "_"]
    for path in logs:
        for cut in cuts(path.read_text(encoding="utf-8", errors="replace"), font):
            found.setdefault(cut, []).append(path.parent.name)
    for (data, x, y, rect), names in sorted(found.items(), key=str):
        print(data.decode("cp932", "replace"), f"{x},{y}", "wiped " + ",".join(map(str, rect)), " ".join(names[:4]), sep="\t")
    print(f"cut_labels.py: {len(found)} cut labels in {len(logs)} runs")
    return 1 if found or not logs else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
