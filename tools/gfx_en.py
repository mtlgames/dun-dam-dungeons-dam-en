"""English versions of the Japanese drawn as sprites (docs/graphics-brief.md). Rows: gfx/texts.tsv.

    python -X utf8 tools/gfx_en.py draw [--sheet DIR]   gfx/en/*.png from the original art, and JP/EN sheets in DIR

leaves() turns gfx/en/ back into tile leaves for tools/insert.py rebuild(); draw() is the only thing that letters."""
import csv
import struct
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw

import gfx
import leafcache
from gfx_font import BIG, SMALL

ROOT = Path(__file__).resolve().parents[1]
TEXTS = ROOT / "gfx" / "texts.tsv"
EN = ROOT / "gfx" / "en"
BARS = {"CommonInterface.fbe/019": 1, "DayPhaseData.fbe/004~11/000": 2}  # lettering objects before the bar's own
LAYERED = "WMode.fbe/012"  # 4bpp: four lettering objects in one palette row over a plate in the row before it


# --- the original art ---

@lru_cache(None)
def files(name):
    return dict(leafcache.leaves(name))


def split(key):
    """"File.fbe/043/000" -> ("File.fbe", cell leaf path, tile leaf path)."""
    return key.split("/", 1)[0], key + "/001", key + "/002"


def lettering(key, objs):
    """How many of a cell's objects, from the front, hold only its lettering (all of them where it has no layer)."""
    return min(4, len(objs)) if key == LAYERED else BARS.get(key, len(objs))


def draw_cell(key, objs, shift, tiles):
    """gfx.draw_cell(); in LAYERED the lettering's indices count from 16, as it has the next palette row: the same index in
    both layers is two colours, so a leftover letter pixel must not pass for the plate below it."""
    img = gfx.draw_cell(objs, shift, tiles)
    if key != LAYERED or not objs:
        return img
    front = objs[:lettering(key, objs)]
    ink = gfx.draw_cell(front, shift, tiles).point(lambda v: v + 16 if v else 0)
    at = min(o[0] for o in front) - min(o[0] for o in objs), min(o[1] for o in front) - min(o[1] for o in objs)
    img.paste(ink, at, ink.point(lambda v: 255 if v else 0))
    return img


def cell_images(key, tiles):
    """[image of colour indices or None] of every cell of set `key`, drawn from tile leaf `tiles`."""
    ncer = files(split(key)[0])[split(key)[1]]
    shift, table = gfx.cells(ncer)
    moved = gfx.transfers(ncer) or [(0, len(tiles))] * len(table)
    return [draw_cell(key, objs, shift, tiles[off:off + size]) for objs, (off, size) in zip(table, moved)]


@lru_cache(None)
def originals(key):
    return cell_images(key, files(split(key)[0])[split(key)[2]])


def rows():
    with TEXTS.open(encoding="utf-8", newline="") as f:
        return [(key, int(cell), jp, en, style) for key, cell, jp, en, style in csv.reader(f, delimiter="\t")]


def png(key, cell):
    name, leaf = key.split("/", 1)
    return EN / f"{name.split('.')[0]}_{leaf.replace('/', '-')}_{cell}.png"


def palette(key, cell):
    """768 RGB values that show the cell's indices as the game does."""
    name = key.split("/", 1)[0]
    if key == LAYERED:  # each button's three states have two rows each: plate, lettering
        raw = files(name)["WMode.fbe/002"][cell % 3 * 64:cell % 3 * 64 + 64]
    elif name == "TownObject.fbe":
        raw = files(name)["TownObject.fbe/043/001"]
    else:  # all 8bpp interface sprites: row 8 of the extended palette
        raw = files("CommonInterface.fbe")["CommonInterface.fbe/047"][4096:4608]
    out = []
    for (c,) in struct.iter_unpack("<H", bytes(raw)):
        out += [(c >> s & 31) * 255 // 31 for s in (0, 5, 10)]
    return out + [0] * (768 - len(out))


# --- lettering: a mask is a set of (x, y) ink pixels, y = 0 at the capitals' top ---

def glyph(font, ch, bold=0, stretch=()):
    """(ink, width); `stretch` repeats those rows, `bold` smears the ink that many pixels to the right."""
    art = font[ch]
    art = [r for i, r in enumerate(art) for _ in range(2 if i in stretch else 1)]
    ink = {(x + d, y) for y, r in enumerate(art) for x, v in enumerate(r) if v == "#" for d in range(bold + 1)}
    return ink, len(art[0]) + bold


def word(text, font, bold=0, gap=1, space=3, stretch=()):
    ink, x = set(), 0
    for ch in text:
        if ch == " ":
            x += space - gap
            continue
        g, w = glyph(font, ch, bold, stretch)
        ink |= {(x + a, b) for a, b in g}
        x += w + gap
    return ink, x - gap


def double(ink):
    """Scale2x: twice the size with the diagonals smoothed."""
    out = set()
    for x, y in {(a + i, b + j) for a, b in ink for i in (-1, 0, 1) for j in (-1, 0, 1)}:
        e = (x, y) in ink
        up, left, right, down = ((x, y - 1) in ink, (x - 1, y) in ink, (x + 1, y) in ink, (x, y + 1) in ink)
        quad = [e] * 4
        if up != down and left != right:
            if left == up:
                quad[0] = left
            if up == right:
                quad[1] = right
            if left == down:
                quad[2] = left
            if down == right:
                quad[3] = right
        out |= {(2 * x + i % 2, 2 * y + i // 2) for i, on in enumerate(quad) if on}
    return out


def around(ink):
    return {(x + i, y + j) for x, y in ink for i in (-1, 0, 1) for j in (-1, 0, 1)} - ink


def put(img, ink, x, y, colour):
    for a, b in ink:
        if not (0 <= a + x < img.width and 0 <= b + y < img.height):
            raise ValueError(f"lettering leaves the cell at {a + x},{b + y}")
        img.putpixel((a + x, b + y), colour)


def fit(text, width, styles):
    """The first of `styles` (keyword sets for word()) in which `text` is at most `width` wide."""
    for style in styles:
        ink, w = word(text, **style)
        if w <= width:
            return ink, w
    raise ValueError(f"{text!r} is {w} px, only {width} fit")


# --- the styles: each restores the art behind the Japanese and letters the English ---

def button(img, en, key, cell):
    """WMode: the lettering is its own layer over a plate that all buttons share."""
    name, ncer, tiles = split(key)
    shift, table = gfx.cells(files(name)[ncer])
    objs = table[cell]
    plate = gfx.draw_cell(objs[4:], shift, files(name)[tiles])
    img.paste(plate)
    ink, w = fit(en, 108, [dict(font=BIG, bold=1, stretch=(2, 6), space=5)])
    x, y = (img.width - w) // 2, 8 + 1
    put(img, around(ink), x, y, 16 + 1)
    put(img, ink, x, y, 16 + 9)  # 1 and 9 are outline and face in every state's palette


def money(img, en, key, cell):
    name, ncer, tiles = split(key)
    shift, table = gfx.cells(files(name)[ncer])
    objs = table[cell][:BARS[key]]
    img.paste(gfx.draw_cell(table[cell][len(objs):], shift, files(name)[tiles]), (0, 0))  # without the lettering
    room = max(o[0] + o[2] for o in objs) - min(o[0] for o in table[cell]) - 8  # from x 7 to the outline's end
    ink, w = fit(en, room, [dict(font=BIG, space=3), dict(font=SMALL)])
    x, y = 6 + 1, 3                                # in the middle of the plate, on the line of the number beside it
    put(img, around(ink), x, y, 1)
    put(img, ink, x, y, 52)
    put(img, {(a, b) for a, b in ink if b >= 6}, x, y, 50)


def clear_plate(img, plate=130):
    """Flat plate with a top and bottom edge and vertical rules: everything else in rows 1-14 goes."""
    rules = [x for x in range(img.width)
             if len({img.getpixel((x, y)) for y in range(1, 15)}) == 1 and img.getpixel((x, 1)) != plate]
    for y in range(1, 15):
        for x in range(img.width):
            if x not in rules:
                img.putpixel((x, y), plate)
    return rules


def cream(img, ink, x, y):
    """The plates' light lettering, with a half tone beside the strokes where it doesn't join two letters."""
    half = {(a + 1, b) for a, b in ink if (a + 1, b) not in ink and (a + 2, b) not in ink}
    put(img, {(a, b) for a, b in half if a + x < img.width}, x, y, 136)
    put(img, ink, x, y, 143)


PLATE = [dict(font=BIG, bold=1), dict(font=BIG), dict(font=SMALL), dict(font=SMALL, space=2)]


def label(img, en, key, cell):
    """Item class and equipment slot names: centred on a 64x16 plate, "|" for two lines."""
    clear_plate(img)
    if "|" in en:
        for line, text in enumerate(en.split("|")):
            ink, w = word(text, SMALL)
            put(img, ink, (img.width - w) // 2, line * 8, 143)  # 15 rows: the first capitals sit on the top edge
        return
    ink, w = fit(en, img.width - 2, PLATE)
    x = (img.width - w + 1) // 2
    # some slot plates start inside their cell: a word that would reach that edge is fitted and centred on the plate
    left = next(i for i in range(img.width) if img.getpixel((i, 8)))
    if left and x <= left:
        ink, w = fit(en, img.width - left - 3, PLATE)  # a plate pixel on each side, and the half tone
        x = left + (img.width - left - w) // 2
    cream(img, ink, x, 3)


def headers(img, en, key, cell):
    rules = clear_plate(img)
    left, kind, amount = en.split(";")
    cols = [x for x in rules if x > 100 and x - 1 in rules]  # each rule is a dark and a light column
    ink, w = fit(left, 90, PLATE)
    cream(img, ink, 4, 3)
    for text, x0, x1 in ((kind, cols[0] + 1, cols[1] - 1), (amount, cols[1] + 1, img.width - 1)):
        ink, w = fit(text, x1 - x0 - 1, PLATE)
        cream(img, ink, x0 + (x1 - x0 - w + 1) // 2, 3)


def marker(img, en, key, cell):
    """"Under construction": the words go on either side of the arrow, which lies on top of them."""
    # the arrow and its soft shadow (20) use colours the lettering (103, with a black 1 shadow) does not
    arrow = {(x, y): img.getpixel((x, y)) for y in range(8, 24) for x in range(24, 41)
             if img.getpixel((x, y)) not in (0, 1, 23, 25, 103)}
    # the Japanese also lies over the arrow's left edge (rows 10-20): that edge runs straight down from row 9
    for y in range(10, 21):
        for x in range(27, 32):
            if img.getpixel((x, y)) in (1, 23, 103):
                arrow[x, y] = img.getpixel((x, 9))
    for y in range(9, 24):
        for x in range(2, 62):
            if img.getpixel((x, y)) in (1, 103):
                img.putpixel((x, y), 23)
    for text, x0, x1 in zip(en.split(), (2, 38), (27, 63)):
        ink, w = fit(text, x1 - x0 - 1, [dict(font=SMALL, stretch=(1, 4)), dict(font=SMALL)])
        x, y = x0 + (x1 - x0 - w) // 2, 11
        put(img, {(a + 1, b + 1) for a, b in ink}, x, y, 1)
        put(img, ink, x, y, 103)
    for at, colour in arrow.items():
        img.putpixel(at, colour)


def badge(img, en, key, cell):
    """Unit states and keep/drop: one colour with a black outline on nothing."""
    colour = max(v for _, v in img.getcolors() if v > 1)
    img.paste(0, (0, 0, *img.size))
    ink, w = fit(en, img.width - 2, [dict(font=BIG, bold=1, space=4), dict(font=SMALL, bold=1, stretch=(1, 4)),
                                     dict(font=SMALL, stretch=(1, 4))])
    x, y = (img.width - w) // 2, 3
    put(img, around(ink), x, y, 1)
    put(img, ink, x, y, colour)


def initial(ch, font):
    """(ink, width) of a title's big first letter: twice the size, one pixel heavier."""
    ink, w = glyph(font, ch)
    ink = double(ink)
    return ink | {(a + 1, b) for a, b in ink}, 2 * w + 1


def title_line(text, rest, head):
    """One line of a screen title: `head` draws the first letter, the others sit on its baseline."""
    big, w = head(text[0])
    ink, tail = word(text[1:], **rest)
    drop = max(b for _, b in big) - (8 if rest["font"] is BIG else 6) - len(rest.get("stretch", ()))
    return big | {(a + w + 1, b + drop) for a, b in ink}, w + 1 + tail


def title(img, en, key, cell):
    """Screen banners: yellow, shaded below, black outline and shadow, big first letter, left-aligned."""
    img.paste(0, (0, 0, *img.size))
    room = 61  # ink from x = 1, then a pixel of outline and one of shadow
    # between words the outlines (and the shadow) of both sides need 3 px, and one of background to tell them apart
    heavy, light, narrow = dict(font=BIG, bold=1, space=5), dict(font=BIG, space=5), dict(font=SMALL, stretch=(4,), space=5)
    wide = lambda c: initial(c, BIG)
    tall = lambda c: glyph(BIG, c, 1, (2, 4, 6))
    # a single word may go narrow on one line; several words get two lines instead
    tries = [(heavy, wide), (light, wide)]
    if " " not in en:
        tries += [(heavy, tall), (light, tall), (narrow, wide), (narrow, tall)]
    lines = []
    for rest, head in tries:
        ink, w = title_line(en, rest, head)
        if w <= room and " the " not in en:
            lines = [(ink, 4)]
            break
    if " " in en and not lines:
        for text, y in zip(en.rsplit(" ", 1), (1, 16)):
            for rest in (heavy, light, narrow, dict(font=SMALL)):
                ink, w = title_line(text, rest, tall)
                if w <= room:
                    break
            else:
                raise ValueError(f"{text!r} does not fit a title line")
            lines.append((ink, y))
    if not lines:
        raise ValueError(f"{en!r} does not fit a title")
    for ink, y in lines:
        edge = around(ink)
        put(img, edge | {(a + 1, b + 1) for a, b in edge | ink}, 1, y, 1)
        low = min(b for _, b in ink) + (max(b for _, b in ink) - min(b for _, b in ink)) * 2 // 3
        put(img, ink, 1, y, 116)
        put(img, {(a, b) for a, b in ink if b >= low}, 1, y, 115)
        put(img, {(a, b) for a, b in ink if b >= low and (a + 1, b) not in ink and (a - 1, b) in ink}, 1, y, 114)


def nameplate(img, en, key, cell):
    for y in range(7, 26):
        for x in range(5, 59):
            img.putpixel((x, y), 1)
    ink, w = fit(en, 50, [dict(font=BIG, bold=1, space=4), dict(font=BIG)])
    put(img, ink, (img.width - w) // 2, 11, 15)


STYLES = {f.__name__: f for f in (button, money, label, headers, marker, badge, title, nameplate)}


def draw(sheet=None):
    EN.mkdir(parents=True, exist_ok=True)
    done, failed = {}, []
    for key, cell, jp, en, style in rows():
        img = originals(key)[cell].copy()
        try:
            STYLES[style](img, en, key, cell)
        except ValueError as e:
            failed.append(f"{key}:{cell} {jp} {en}: {e}")
            continue
        out = Image.frombytes("P", img.size, img.tobytes())
        out.putpalette(palette(key, cell))
        out.save(png(key, cell), transparency=0)
        done.setdefault(key, []).append((cell, out))
    if sheet:
        sheets(done, Path(sheet))
    print(f"{sum(map(len, done.values()))} cells drawn, {len(failed)} failed", *failed, sep="\n")
    return 1 if failed else 0


def sheets(done, out):
    """One PNG per set, Japanese over English for every cell, at zoom 3."""
    out.mkdir(parents=True, exist_ok=True)
    for key, cells in done.items():
        w, h = cells[0][1].width, cells[0][1].height
        w = max(i.width for _, i in cells) + 4
        h = max(i.height for _, i in cells)
        cols = max(1, 400 // w)
        page = Image.new("RGB", (cols * w, ((len(cells) + cols - 1) // cols) * (2 * h + 14)), (110, 40, 110))
        for k, (cell, en) in enumerate(cells):
            x, y = k % cols * w, k // cols * (2 * h + 14)
            jp = Image.frombytes("P", originals(key)[cell].size, originals(key)[cell].tobytes())
            jp.putpalette(palette(key, cell))
            ImageDraw.Draw(page).text((x + 1, y), str(cell), fill=(255, 255, 255))
            for i, img in enumerate((jp, en)):
                mask = Image.frombytes("L", img.size, img.tobytes()).point(lambda v: 255 if v else 0)
                page.paste(img.convert("RGB"), (x, y + 11 + i * (h + 1)), mask)
        name = png(key, 0).stem.rsplit("_", 1)[0]
        page.resize((page.width * 3, page.height * 3), Image.NEAREST).save(out / f"{name}.png")


# --- back into tiles ---

def write(key, images, old):
    """Tile leaf `old` of set `key` with every cell in `images` ({cell: index image}) showing that image.
    Only the pixels that differ are written, so the original images give the original bytes."""
    name, ncer_path, _ = split(key)
    ncer = files(name)[ncer_path]
    shift, table = gfx.cells(ncer)
    moved = gfx.transfers(ncer) or [(0, len(old))] * len(table)
    tiles = bytearray(old)
    for cell, image in images.items():
        objs, (start, size) = table[cell], moved[cell]
        now = draw_cell(key, objs, shift, tiles[start:start + size])
        if image.size != now.size:
            raise ValueError(f"{key}:{cell} is {image.size}, the cell is {now.size}")
        own = lettering(key, objs)  # only these change
        below = gfx.draw_cell(objs[own:], shift, tiles[start:start + size]) if own < len(objs) else None
        x0, y0 = min(o[0] for o in objs), min(o[1] for o in objs)
        if below:
            bx, by = min(o[0] for o in objs[own:]) - x0, min(o[1] for o in objs[own:]) - y0
            full = Image.new("L", now.size, 0)
            full.paste(below, (bx, by))
            below = full
        for py in range(now.height):
            for px in range(now.width):
                want = image.getpixel((px, py))
                if want == now.getpixel((px, py)):
                    continue
                under = below.getpixel((px, py)) if below else 0
                placed = False
                for x, y, w, h, first, bpp, hflip, vflip in objs[:own]:
                    lx, ly = px - (x - x0), py - (y - y0)
                    if not (0 <= lx < w and 0 <= ly < h):
                        continue
                    lx, ly = w - 1 - lx if hflip else lx, h - 1 - ly if vflip else ly
                    at = start + (first << shift) + ((ly // 8) * (w // 8) + lx // 8) * 8 * bpp
                    value = 0 if placed or want == under else want
                    if bpp == 8:
                        tiles[at + ly % 8 * 8 + lx % 8] = value
                    else:
                        i = at + ly % 8 * 4 + lx % 8 // 2
                        s = 4 * (lx % 2)
                        tiles[i] = tiles[i] & ~(15 << s) & 255 | (value & 15) << s
                    placed = True
                if not placed:
                    raise ValueError(f"{key}:{cell}: no object covers {px},{py}")
    result = cell_images(key, bytes(tiles))
    for cell, image in images.items():
        if result[cell].tobytes() != image.tobytes():
            raise ValueError(f"{key}:{cell} can't show its image (tiles shared with a different picture?)")
    return bytes(tiles)


def images(key):
    out = {}
    for k, cell, *_ in rows():
        if k == key:
            img = Image.open(png(k, cell))
            out[cell] = Image.frombytes("L", img.size, img.tobytes())
    return out


MISSION_ROW = "CommonInterface.fbe/037/002"  # tiles of the mission list's rows (8bpp, 64x32 objects, 128 B a step)
# upright lines moved for the English columns (tools/engine.py, MISSION_LIST): (tile number of the object, from x, to x)
MISSION_LINES = [(32, 3, 32), (48, 17, 22), (16, 31, 54)]
ROW_PLATE, ROW_LINE = 31, 28


def move_lines(old):
    data = bytearray(old)
    for tile, from_x, to_x in MISSION_LINES:
        for y in range(15):  # the sixteenth row is the bottom border
            at = [tile * 128 + (y // 8 * 8 + x // 8) * 64 + y % 8 * 8 + x % 8 for x in (from_x, to_x)]
            if (data[at[0]], data[at[1]]) != (ROW_LINE, ROW_PLATE):
                raise ValueError(f"gfx_en.py: no line at x {from_x} of tile {tile}, row {y}")
            data[at[0]], data[at[1]] = ROW_PLATE, ROW_LINE
    return bytes(data)


# Cells of the message box frames (8bpp, then 4bpp; the spiky box needs no move): the "A" at the lower right is drawn as
# three 16x16 frames at x 104, y 80 and covers the end of a full third line.
KEY_CELLS = [f"CommonInterface.fbe/{n:03}/001" for n in (29, 31, 32, 33, 35, 36)]
KEY_RIGHT = 6


def move_key(old):
    data, at = bytearray(old), []
    for i in range(0, len(old) - 6, 2):
        if (old[i], old[i + 2]) == (80, 104) and old[i + 1] >> 6 == 0 and old[i + 3] & 0xC1 == 0x40:  # square, 16x16
            at.append(i)
    if len(at) != 3:
        raise ValueError(f"gfx_en.py: {len(at)} frames of the A sprite, not 3")
    for i in at:
        data[i + 2] += KEY_RIGHT
    return bytes(data)


MOVES = {MISSION_ROW: move_lines} | dict.fromkeys(KEY_CELLS, move_key)  # leaves changed without a drawing in gfx/en


def leaves():
    """{tile leaf path: function(old bytes) -> new bytes} for tools/insert.py rebuild()."""
    return {split(key)[2]: (lambda old, key=key: write(key, images(key), old))
            for key in dict.fromkeys(r[0] for r in rows())}


def main(argv):
    if not argv or argv[0] != "draw":
        print(__doc__)
        return 2
    return draw(argv[argv.index("--sheet") + 1] if "--sheet" in argv else None)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
