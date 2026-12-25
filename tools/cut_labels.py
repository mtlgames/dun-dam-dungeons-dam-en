"""Labels cut by a redraw: a screen wipes a rectangle to write new numbers, and the rectangle covers the end of a label.

    python -X utf8 tools/cut_labels.py [RUNS ...] [--rom build/dun-dam_en.nds]

RUNS (default: work/qa/menus) hold run folders whose log.txt has the DRAW and CLEAR lines of tools/debug/drawlog.lua. Prints
each text that a wipe cut in two on the left or right and that was not drawn again right after it, with the
rectangle. Exit 1 when there is one."""
import argparse
import re
import sys
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import nftr  # noqa: E402

LINE = re.compile(r"(DRAW|CLEAR) (\d+) (\S+) (.*)")
ROW = 16          # height of a line
SOON = 8          # frames within which a redraw belongs to the wipe


def files(folder, path=""):
    for i, name in enumerate(folder.files):
        yield path + name, folder.firstID + i
    for name, sub in folder.folders:
        yield from files(sub, path + name + "/")


def font_of(rom):
    return next(nftr.Font(rom.files[i]) for name, i in files(rom.filenames) if name.upper().endswith("NFTR"))


def width(font, data, spacing):
    px, at = 0, 0
    while at < len(data):
        two = 0x81 <= data[at] < 0xA0 or data[at] >= 0xE0
        code = int.from_bytes(data[at:at + 2], "big") if two else data[at]
        glyph = font.cmap.get(code)
        px += (font.widths(glyph)[2] if glyph is not None else 0) + spacing
        at += 2 if two else 1
    return px


def cuts(log, font):
    """{(text, x, y, rectangle)} of one run."""
    # (layer, x, y) -> (text, width); its columns still on screen; wipes waiting for a redraw
    alive, left, pending, out = {}, {}, [], set()
    for kind, frame, layer, rest in LINE.findall(log):
        frame, parts = int(frame), rest.split()
        if kind == "DRAW":
            _, _, x, y, _, spacing, _, text = parts
            data = bytes.fromhex(text)
            x, y = int(x), int(y)
            if b"\n" in data or b"\xff" in data:
                continue
            for key in [k for k in alive if k[0] == layer and k[2] == y and k[1] == x]:
                del alive[key]
                left.pop(key, None)
            alive[layer, x, y] = data, width(font, data, int(spacing))
            pending = [p for p in pending if p[0] != (layer, x, y)]
        else:
            rx, ry, rw, rh = map(int, parts)
            for key, (data, w) in list(alive.items()):
                if key[0] != layer or key[2] + ROW - 4 <= ry or key[2] + 4 >= ry + rh:
                    continue
                rest_of = left.setdefault(key, set(range(key[1], key[1] + w - 1)))      # its last column is blank
                before = len(rest_of)
                rest_of -= set(range(rx, rx + rw))
                if not rest_of:                                    # one wipe or several took all of it: a new page
                    del alive[key], left[key]
                    pending = [p for p in pending if p[0] != key]
                elif len(rest_of) < before:
                    pending.append((key, frame, data, (rx, ry, rw, rh)))
        for key, since, data, rect in [p for p in pending if frame - p[1] > SOON]:
            out.add((data, key[1], key[2], rect))
        pending = [p for p in pending if frame - p[1] <= SOON]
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
