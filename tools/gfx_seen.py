"""Is every redrawn sprite on screen, in English, in a cold-boot shot? Looks for the shape of each image of gfx/en.

    python -X utf8 tools/gfx_seen.py [--menus work/qa/menus] [--out work/qa/graphics]

Every shot of the menu tour (tools/menutour.py) is searched for every image; the first place found goes, at three times its
size, on a sheet per row of docs/re/graphics.md: OUT/graphics_ROW_sheet_K.png. Images that nothing shows need a line in
docs/gfx_unshown.tsv (row:cell<TAB>reason). Any palette counts, so a darkened menu does too. Exit 1 when an image is neither
found nor listed."""
import argparse
import hashlib
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import gfx_en

ROOT = Path(__file__).resolve().parents[1]
WAIVED = ROOT / "docs/gfx_unshown.tsv"
ZOOM, AROUND, PER_SHEET = 3, 20, 24
WORKERS, BLOCK = 6, 25


def five(rgb):
    """RGB as one 15-bit number."""
    c = (np.asarray(rgb.convert("RGB")).astype(np.uint32) * 31 + 127) // 255
    return (c[..., 0] | c[..., 1] << 5 | c[..., 2] << 10).astype(np.uint16)


def template(key, cell):
    """(points, tests) of the lettering: the indices that stand mostly where the English and the Japanese image differ. A
    test is (a, b, same): pixels a and b have one colour, or two. The game draws a sprite with other palettes than the PNG
    has and writes numbers on the plate, so only the shape of the letters counts: pixels of one index look the same, fill and
    outline (or, where there is only a fill, letter and plate) look different."""
    index, old = np.asarray(Image.open(gfx_en.png(key, cell))), np.asarray(gfx_en.originals(key)[cell])
    new = index != old
    ink = [int(v) for v in np.unique(index[new]) if v and new[index == v].mean() >= 0.5]
    ys, xs = np.nonzero(np.isin(index, ink) | (index > 0 if len(ink) == 1 else False))
    number = {(int(y), int(x)): n for n, (y, x) in enumerate(zip(ys, xs))}
    edges = [(n, number[y + dy, x + dx], False) for (y, x), n in number.items() for dy, dx in ((0, 1), (1, 0))
             if (y + dy, x + dx) in number and index[y, x] != index[y + dy, x + dx]
             and (index[y, x] in ink) + (index[y + dy, x + dx] in ink) == min(2, len(ink))]
    # shades of one fill may be one colour in some palette: only the two most frequent pairs of indices must differ
    pairs = Counter(frozenset((int(index[ys[a], xs[a]]), int(index[ys[b], xs[b]]))) for a, b, _ in edges)
    sure = {p for p, _ in pairs.most_common(1)}
    edges = [e for e in edges if frozenset((int(index[ys[e[0]], xs[e[0]]]), int(index[ys[e[1]], xs[e[1]]]))) in sure]
    first, same = {}, []
    for n, value in enumerate(index[ys, xs]):
        if value in ink and first.setdefault(int(value), n) != n:
            same.append((first[int(value)], n, True))
    step = max(1, len(edges) // 40)
    start = edges[::step][:8]
    return ys, xs, start + same[::max(1, len(same) // 40)] + edges[::step] + same


def find(frame, shape):
    """(x, y) of the image in the frame, or None. Images may hang over the edge only where they are empty."""
    ys, xs, tests = shape
    top, left = ys.min(), xs.min()
    h, w = frame.shape[0] - (ys.max() - top), frame.shape[1] - (xs.max() - left)
    if h <= 0 or w <= 0:
        return None
    ys, xs, at = ys - top, xs - left, None
    for a, b, same in tests:
        if at is None:
            at = np.nonzero(frame[ys[a]:ys[a] + h, xs[a]:xs[a] + w] != frame[ys[b]:ys[b] + h, xs[b]:xs[b] + w])
            continue
        if not len(at[0]):
            return None
        keep = (frame[at[0] + ys[a], at[1] + xs[a]] == frame[at[0] + ys[b], at[1] + xs[b]]) == same
        at = at[0][keep], at[1][keep]
    return (int(at[1][0]), int(at[0][0])) if len(at[0]) else None


def look(paths, shapes):
    """{ident: (path, (x, y))} of the shapes found in some shots."""
    out = {}
    for path in paths:
        frame = five(Image.open(path))
        for ident, shape in shapes.items():
            if ident not in out and (place := find(frame, shape)):
                out[ident] = path, place
    return out


def main():
    ap =argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--menus", type=Path, default=ROOT / "work/qa/menus")
    ap.add_argument("--out", type=Path, default=ROOT / "work/qa/graphics")
    opt = ap.parse_args()
    want = {(key, cell): (en, template(key, cell)) for key, cell, _, en, _ in gfx_en.rows()}
    lines = WAIVED.read_text(encoding="utf-8").splitlines() if WAIVED.exists() else []
    waived = {(name.rsplit(":", 1)[0], int(name.rsplit(":", 1)[1])) for name in (line.split("\t")[0] for line in lines)}
    total, found = len(want), {}
    shots, old, known = sorted(p for p in opt.menus.glob("[!_]*/s[0-9]*.png")), set(), opt.out / "found.txt"
    if known.exists():      # the shots of the last run first: a sprite is usually still there
        first = [opt.menus / line for line in known.read_text(encoding="utf-8").splitlines()]
        shots = [p for p in first if p.exists()] + shots
    fresh = [p for p in shots if (data := hashlib.sha1(p.read_bytes()).digest()) not in old and not old.add(data)]
    with ProcessPoolExecutor(WORKERS) as pool:
        for at in range(0, len(fresh), WORKERS * BLOCK):    # wave by wave, each without what the last one found
            if not want.keys() - waived:
                break
            wave = fresh[at:at + WORKERS * BLOCK]
            left = {i: shape for i, (_, shape) in want.items()}
            jobs = [pool.submit(look, wave[k:k + BLOCK], left) for k in range(0, len(wave), BLOCK)]
            for job in jobs:
                for ident, (path, place) in job.result().items():
                    if ident in want:
                        found[ident] = (path, place, *want.pop(ident))
    opt.out.mkdir(parents=True, exist_ok=True)
    for old in opt.out.glob("graphics_*.png"):
        old.unlink()
    by_leaf = {}
    for (key, cell), (path, (x, y), en, shape) in sorted(found.items()):
        w, h = int(np.ptp(shape[1])) + 1, int(np.ptp(shape[0])) + 1
        box = max(0, x - AROUND), max(0, y - AROUND), min(256, x + w + AROUND), min(384, y + h + AROUND)
        crop = Image.open(path).convert("RGB").crop(box)
        crop = crop.resize((crop.width * ZOOM, crop.height * ZOOM), Image.NEAREST)
        by_leaf.setdefault(key, []).append((f"{cell} {en} ({path.parent.name} {path.stem})", crop))
    for key, tiles in by_leaf.items():
        for k in range(0, len(tiles), PER_SHEET):
            some = tiles[k:k + PER_SHEET]
            w, h = max(300, *(t.width for _, t in some)) + 8, max(t.height for _, t in some) + 20
            sheet = Image.new("RGB", (w * 4, h * -(-len(some) // 4)), (48, 0, 48))
            for i, (name, tile) in enumerate(some):
                at = i % 4 * w, i // 4 * h
                ImageDraw.Draw(sheet).text((at[0] + 2, at[1] + 2), name, fill=(255, 255, 0))
                sheet.paste(tile, (at[0], at[1] + 16))
            name = key.replace(".fbe", "").replace("/", "-").replace("~", "-")
            sheet.save(opt.out / f"graphics_{name}_sheet_{k // PER_SHEET + 1}.png")
    known.write_text("".join(f"{p}\n" for p in sorted({f[0].relative_to(opt.menus).as_posix() for f in found.values()})),
                     encoding="utf-8", newline="\n")
    bad = [(i, en) for i, (en, _) in want.items() if i not in waived]
    for (key, cell), en in bad:
        print(f"NOT SEEN  {key}:{cell}  {en}")
    print(f"gfx_seen: {len(found)} of {total} redrawn sprites seen in {len(shots)} shots, {len(want) - len(bad)} waived, "
          f"{len(bad)} missing")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
