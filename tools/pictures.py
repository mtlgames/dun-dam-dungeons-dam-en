"""The tutorial pictures in English (docs/re/graphics.md, G14): TownBg.fbe 131-223 are screenshots of the Japanese game.

    python -X utf8 tools/pictures.py draw [NUMBER ...] [--sheet OUT.png] [--menus work/qa/menus]
    python -X utf8 tools/pictures.py show OUTDIR [--rom ROM]        every picture of a ROM as OUTDIR/NNN.png

gfx/pictures.tsv lists what changes in each picture (a row a line, applied in order; box = x,y,w,h):
    from NUMBER              the box from another picture (an empty plate, a clean background)
    copy DX,DY               the box from that far away in the picture as drawn so far (an emptied button)
    shot ROUTE/STEP[@DX,DY]the box from the English build's own screen: a shot of tools/menutour.py (DX,DY: that far
                             from the same place)
    dark =ROUTE/STEP[@DX,DY] only the lettering of that shot, in the picture's own tones, for the picture's dark lettering
    dark STRING              the picture's dark lettering in the box replaced by the string in the game's font, from the
                             box's corner; in front of it: "|" centres it, "~" sets it tight, "+" lets it leave the box
    light ...                the same for light lettering (either one without a string only erases)
    outline STRING           white with a black outline, as the battle screens write names
`draw` writes gfx/pictures/NNN.png: the changed pixels, the rest transparent. The build needs those only. Every cell of a
picture has its own tile; a changed cell takes the palette row that fits it best."""
import argparse
import collections
import functools
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import leafcache  # noqa: E402

TABLE, FOLDER = ROOT / "gfx/pictures.tsv", ROOT / "gfx/pictures"
FILE, FIRST, LAST = "TownBg.fbe", 131, 223
W, H = 256, 192
WHITE, BLACK = (255, 255, 255), (0, 0, 0)
UPPER, LOWER = 49152, 24576         # bytes of tiles: 8-bit upper-screen picture, 4-bit lower-screen picture
FAR = 60                            # a changed pixel may be this far (largest channel) from the colour wanted


def colours(data):
    return tuple(tuple((v >> s & 31) * 255 // 31 for s in (0, 5, 10)) for (v,) in struct.iter_unpack("<H", data))


@functools.cache
def files():
    return group(leafcache.leaves(FILE))


def group(leaves):
    """{number: [map, tiles, palette]}"""
    out = {}
    for path, data in leaves:
        number = int(path.split("/")[1].partition("~")[0])
        if FIRST <= number <= LAST:
            out.setdefault(number, []).append(bytes(data))
    return out


def render(screen, tiles, palette):
    """The picture. Upper pictures sit in the middle of a larger map, one tile after the other; lower ones have a map."""
    pal, img = colours(palette), Image.new("RGB", (W, H))
    px = img.load()
    for n in range(W * H // 64):
        bank = 0 if len(tiles) == UPPER else (struct.unpack_from("<H", screen, 2 * n)[0] >> 12) * 16
        for k in range(64):
            v = tiles[64 * n + k] if len(tiles) == UPPER else tiles[32 * n + k // 2] >> 4 * (k & 1) & 15
            px[n % 32 * 8 + k % 8, n // 32 * 8 + k // 8] = pal[bank + v]
    return img


@functools.cache
def original(number):
    return render(*files()[number][:3])


def distance(a, b):
    return max(abs(p - q) for p, q in zip(a, b))


@functools.cache
def nearest(pal, colour):
    return min(range(len(pal)), key=lambda i: sum((p - q) ** 2 for p, q in zip(pal[i], colour)))


def write(number, patch, screen, tiles, palette):
    """(map, tiles) with the opaque pixels of `patch` in the picture, and the largest colour error."""
    pal, screen, tiles, worst = colours(palette), bytearray(screen), bytearray(tiles), 0
    base = render(bytes(screen), bytes(tiles), palette)
    for n in range(W * H // 64):
        x, y = n % 32 * 8, n // 32 * 8
        cell = patch.crop((x, y, x + 8, y + 8))
        if not cell.getchannel("A").getbbox():
            continue
        want = [c[:3] if c[3] else base.getpixel((x + k % 8, y + k // 8)) for k, c in enumerate(cell.getdata())]
        if len(tiles) == UPPER:
            for k, c in enumerate(want):
                if cell.getpixel((k % 8, k // 8))[3]:
                    tiles[64 * n + k] = v = nearest(pal, c)
                    worst = max(worst, distance(pal[v], c))
            continue
        entry = struct.unpack_from("<H", screen, 2 * n)[0]
        now, best = entry >> 12, None
        for bank in [now] + [b for b in range(len(pal) // 16) if b != now]:
            row = pal[16 * bank:16 * bank + 16]
            pick = [nearest(row, c) for c in want]
            miss = sum(distance(row[v], c) ** 2 for v, c in zip(pick, want))
            if best is None or miss < best[0]:
                best = miss, bank, pick
        _, bank, pick = best
        struct.pack_into("<H", screen, 2 * n, entry & 0xFFF | bank << 12)
        for k in range(0, 64, 2):
            tiles[32 * n + k // 2] = pick[k] | pick[k + 1] << 4
        worst = max([worst] + [distance(pal[16 * bank + v], c) for v, c in zip(pick, want)])
    return bytes(screen), bytes(tiles), worst


def patches():
    return {int(p.stem): p for p in sorted(FOLDER.glob("*.png"))}


def leaves():
    """{leaf path: function(old bytes) -> new bytes} for tools/insert.py rebuild()."""
    old, out = files(), {}
    paths = {}
    for path, _ in leafcache.leaves(FILE):
        number, leaf = (int(part.partition("~")[0]) for part in path.split("/")[1:3])
        paths[number, leaf] = path
    for number, png in patches().items():
        made = write(number, Image.open(png).convert("RGBA"), *old[number][:3])
        for leaf in (0, 1):
            if made[leaf] != old[number][leaf]:
                out[paths[number, leaf]] = lambda _, data=made[leaf]: data
    return out


@functools.cache
def font():
    import font_en
    import nftr
    return nftr.Font(font_en.build(leafcache.rom().getFileByName(nftr.NAME)))


def lettering(text, spacing=0):
    """The pixels of a string in the game's English font: its ink, its shadow, and its width."""
    from font_en import INK, SHADOW
    face, x = font(), 0
    found = {INK: set(), SHADOW: set()}
    for ch in text:
        g = face.glyph(ch)
        left, _, advance = face.widths(g)
        for j, row in enumerate(face.pixels(g)):
            for i, v in enumerate(row):
                if v in found:
                    found[v].add((x + left + i, j))
        x += advance + spacing
    return found[INK], found[SHADOW] - found[INK], x


def luma(c):
    return (3 * c[0] + 6 * c[1] + c[2]) / 10


def tones(img, box, sign):
    """(ink, shadow) pixels {place in the box: colour} of the dark (sign -1) or light (sign 1) lettering in a box. The
    shadow is darker than the plate under both; ({}, {}) for an empty plate."""
    x0, y0, w, h = box
    px = img.load()
    all_ = {(x, y): px[x0 + x, y0 + y] for x in range(w) for y in range(h)}
    plate = sorted(luma(c) for c in all_.values())[w * h // 2]
    far = max(sign * (luma(c) - plate) for c in all_.values())
    if far < 60:
        return {}, {}
    ink = {at: c for at, c in all_.items() if sign * (luma(c) - plate) > .75 * far}
    beside = around(ink) - set(ink)
    return ink, {at: all_[at] for at in beside if at in all_ and plate - luma(all_[at]) > .2 * min(far, 90)}


def around(points):
    return {(x + i, y + j) for x, y in points for i in (-1, 0, 1) for j in (-1, 0, 1)}


def common(points, other):
    return collections.Counter(points.values()).most_common(1)[0][0] if points else other


def rows():
    return [line.split("\t") for line in TABLE.read_text(encoding="utf-8").splitlines() if line and line[0] != "#"]


def fill(img, hole):
    """The pixels in the set `hole` replaced ring by ring from their neighbours."""
    px, hole = img.load(), set(hole)
    while hole:
        ready = {}
        for x, y in hole:
            around = [px[a, b] for a, b in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
                      if 0 <= a < W and 0 <= b < H and (a, b) not in hole]
            if around:
                ready[x, y] = tuple(sum(c) // len(around) for c in zip(*around))
        if not ready:
            raise ValueError("a picture with nothing but lettering")
        for at, colour in ready.items():
            px[at] = colour
        hole -= set(ready)


def smooth(img, hole, box):
    """The pixels in `hole` replaced by the middle one of the nine nearest clean ones of their row in the box at an even
    distance: the plates of the menus are the same all along a row, but for a dither of two pixels."""
    x0, _, w, _ = box
    px, new = img.load(), {}
    for x, y in hole:
        clean = [a for a in range(x0, x0 + w) if (a, y) not in hole]
        clean = [a for a in clean if (a - x) % 2 == 0] or clean
        if clean:
            near = sorted((px[a, y] for a in sorted(clean, key=lambda a: abs(a - x))[:9]), key=luma)
            new[x, y] = near[len(near) // 2]
    for at, colour in new.items():
        px[at] = colour
    fill(img, set(hole) - set(new))


def shot(number, box, source, menus):
    """The box of a tour's shot, on the screen the picture belongs to."""
    name, _, off = source.partition("@")
    dx, dy = map(int, off.split(",")) if off else (0, 0)
    x, y, w, h = box
    x, y = x + dx, y + dy + (0 if len(files()[number][1]) == UPPER else H)
    return Image.open(Path(menus) / f"{name}.png").convert("RGB").crop((x, y, x + w, y + h))


def picture(number, menus):
    """The English picture and what changed in it, as an RGBA patch."""
    img = original(number).copy()
    changed = Image.new("L", (W, H))
    for n, box, what in rows():
        if int(n) != number:
            continue
        box = tuple(map(int, box.split(",")))
        x, y, w, h = box
        verb, _, arg = what.partition(" ")
        if verb == "from":
            img.paste(original(int(arg)).crop((x, y, x + w, y + h)), (x, y))
        elif verb == "copy":
            dx, dy = map(int, arg.split(","))
            img.paste(img.crop((x + dx, y + dy, x + dx + w, y + dy + h)), (x, y))
        elif verb == "shot":
            img.paste(shot(number, box, arg, menus), (x, y))
        elif verb in ("dark", "light"):
            sign = 1 if verb == "light" else -1
            ink, shadow = tones(img, box, sign)
            colour = common(ink, WHITE if sign > 0 else BLACK)
            shade = common(shadow, None)
            smooth(img, {(x + a, y + b) for a, b in around(ink) if 0 <= a < w and 0 <= b < h}, box)
            if arg.startswith("="):
                new = tones(shot(number, box, arg[1:], menus), (0, 0, w, h), sign)
                points = {**{at: shade for at in new[1]}, **{at: colour for at in new[0]}}
            else:
                flags = arg[:len(arg) - len(arg.lstrip("|~+"))]
                new_ink, new_shadow, width = lettering(arg.lstrip("|~+"), -1 if "~" in flags else 0)
                if width > w and "+" not in flags:
                    raise ValueError(f"picture {number}: {arg!r} is {width} px wide, the box {w}")
                left = (w - width) // 2 if "|" in flags else 0
                points = {**{(left + a, b): shade for a, b in new_shadow}, **{(left + a, b): colour for a, b in new_ink}}
            for (a, b), c in points.items():
                if c and 0 <= x + a < W and 0 <= y + b < H:
                    img.putpixel((x + a, y + b), c)
        elif verb == "outline":
            ink, _, width = lettering(arg)
            if width > w:
                raise ValueError(f"picture {number}: {arg!r} is {width} px wide, the box {w}")
            px = img.load()
            old = {(a, b) for a in range(x, x + w) for b in range(y, y + h) if min(px[a, b]) > 150}
            fill(img, {(a + i, b + j) for a, b in old for i in (-1, 0, 1) for j in (-1, 0, 1) if 0 <= a + i < W and b + j >= 0})
            edge = {(a + i, b + j) for a, b in ink for i in (-1, 0, 1) for j in (-1, 0, 1)} - ink
            for points, colour in ((edge, BLACK), (ink, WHITE)):
                for a, b in points:
                    if 0 <= x + a < W and 0 <= y + b < H:
                        img.putpixel((x + a, y + b), colour)
        else:
            raise ValueError(f"picture {number}: {what!r}")
    before, after, mask = original(number).load(), img.load(), changed.load()
    for y in range(H):
        for x in range(W):
            mask[x, y] = 255 * (before[x, y] != after[x, y])
    patch = img.convert("RGBA")
    patch.putalpha(changed)
    return img, Image.composite(patch, Image.new("RGBA", (W, H)), changed)


def draw(numbers, menus, sheet):
    FOLDER.mkdir(exist_ok=True)
    numbers = numbers or sorted({int(r[0]) for r in rows()})
    tiles = []
    for number in numbers:
        _, patch = picture(number, menus)
        patch.save(FOLDER / f"{number}.png")
        screen, data, worst = write(number, patch, *files()[number][:3])
        if worst > FAR:
            print(f"picture {number}: a colour is {worst} off", file=sys.stderr)
        tiles += [(number, original(number)), (number, render(screen, data, files()[number][2]))]
    if sheet:
        columns = 6
        page = Image.new("RGB", (columns * (W + 2), -(-len(tiles) // columns) * (H + 12)), (72, 0, 64))
        for i, (number, img) in enumerate(tiles):
            x, y = i % columns * (W + 2), i // columns * (H + 12)
            ImageDraw.Draw(page).text((x + 1, y), str(number), fill=(255, 255, 0))
            page.paste(img, (x, y + 11))
        page.save(sheet)
    print(f"pictures.py: {len(numbers)} drawn")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("draw", "show"))
    ap.add_argument("args", nargs="*")
    ap.add_argument("--sheet")
    ap.add_argument("--menus", default=ROOT / "work/qa/menus")
    ap.add_argument("--rom")
    a = ap.parse_args()
    if a.command == "draw":
        return draw([int(n) for n in a.args], a.menus, a.sheet)
    import fbe
    import ndspy.rom
    out, found = Path(a.args[0]), files()
    if a.rom:
        found = group(fbe.walk(FILE, ndspy.rom.NintendoDSRom.fromFile(a.rom).getFileByName(FILE)))
    out.mkdir(parents=True, exist_ok=True)
    for number, parts in found.items():
        render(*parts[:3]).save(out / f"{number}.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
