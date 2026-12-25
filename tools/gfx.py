"""Static sweep of the game's graphics (docs/re/graphics.md), for finding and checking drawn Japanese.

    python -X utf8 tools/gfx.py sweep OUTDIR NAME..   sheets of every sprite cell / screen / tile block of NitroFS files

Palettes are not applied: every colour index gets its own grey (0 = white), so lettering stays readable."""
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import leafcache

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Dun-Dam - Dungeons & Dam.nds"
SIZES = (((8, 8), (16, 16), (32, 32), (64, 64)),
         ((16, 8), (32, 8), (32, 16), (64, 32)),
         ((8, 16), (8, 32), (16, 32), (32, 64)))
# Index -> grey. Neighbouring indices are far apart, so ink, shadow and plate stay distinct.
GREY = [255] + [(i * 97) % 230 for i in range(1, 256)]


def tile(data, off, bpp):
    """8x8 image of colour indices at byte offset `off`."""
    n = 8 * bpp
    raw = bytes(data[off:off + n]).ljust(n, b"\0")
    if bpp == 4:
        raw = bytes(v for b in raw for v in (b & 15, b >> 4))
    return Image.frombytes("L", (8, 8), raw)


def cells(ncer):
    """(tile shift, [[(x, y, w, h, tile, bpp, hflip, vflip)]]) of an NCER file."""
    count, extended = struct.unpack_from("<HH", ncer, 0x18)
    table = 0x18 + struct.unpack_from("<I", ncer, 0x1C)[0]
    mapping = struct.unpack_from("<I", ncer, 0x20)[0]
    step = 16 if extended & 1 else 8
    oam = table + count * step
    out = []
    for i in range(count):
        n, _, off = struct.unpack_from("<HHI", ncer, table + i * step)
        objs = []
        for j in range(n):
            a0, a1, a2 = struct.unpack_from("<HHH", ncer, oam + off + j * 6)
            w, h = SIZES[a0 >> 14][a1 >> 14]
            y = a0 & 0xFF
            x = a1 & 0x1FF
            affine = a0 & 0x100
            objs.append((x - 512 if x >= 256 else x, y - 256 if y >= 128 else y, w, h, a2 & 0x3FF,
                         8 if a0 & 0x2000 else 4, not affine and a1 & 0x1000, not affine and a1 & 0x2000))
        out.append(objs)
    return 5 + mapping, out


def transfers(ncer):
    """[(byte offset, size) in the tile leaf] per cell when the cells take turns in one piece of VRAM (each cell's tile
    numbers then count from its own offset), else None."""
    at = struct.unpack_from("<I", ncer, 0x24)[0]
    if not at:
        return None
    count, at = struct.unpack_from("<H", ncer, 0x18)[0], at + 0x18
    at += struct.unpack_from("<I", ncer, at + 4)[0]
    return [struct.unpack_from("<II", ncer, at + 8 * i) for i in range(count)]


def cell_images(ncer, tiles):
    """[image of colour indices or None] of every cell."""
    shift, table = cells(ncer)
    moved = transfers(ncer) or [(0, len(tiles))] * len(table)
    return [draw_cell(objs, shift, tiles[off:off + size]) for objs, (off, size) in zip(table, moved)]


def draw_cell(objs, shift, tiles):
    if not objs:
        return None
    x0 = min(o[0] for o in objs)
    y0 = min(o[1] for o in objs)
    x1 = max(o[0] + o[2] for o in objs)
    y1 = max(o[1] + o[3] for o in objs)
    img = Image.new("L", (x1 - x0, y1 - y0), 0)
    for x, y, w, h, first, bpp, hflip, vflip in reversed(objs):
        sprite = Image.new("L", (w, h))
        off = first << shift
        for ty in range(h // 8):
            for tx in range(w // 8):
                sprite.paste(tile(tiles, off, bpp), (tx * 8, ty * 8))
                off += 8 * bpp
        if hflip:
            sprite = sprite.transpose(Image.FLIP_LEFT_RIGHT)
        if vflip:
            sprite = sprite.transpose(Image.FLIP_TOP_BOTTOM)
        img.paste(sprite, (x - x0, y - y0), sprite.point(lambda v: 255 if v else 0))
    return img


def draw_screen(screen, tiles, bpp):
    """A 32-wide text-BG map over `tiles`."""
    n = len(screen) // 2
    img = Image.new("L", (256, (n + 31) // 32 * 8), 0)
    for i, (e,) in enumerate(struct.iter_unpack("<H", bytes(screen[:n * 2]))):
        t = tile(tiles, (e & 0x3FF) * 8 * bpp, bpp)
        if e & 0x400:
            t = t.transpose(Image.FLIP_LEFT_RIGHT)
        if e & 0x800:
            t = t.transpose(Image.FLIP_TOP_BOTTOM)
        img.paste(t, (i % 32 * 8, i // 32 * 8))
    return img


def draw_tiles(data, bpp, width=32):
    n = len(data) // (8 * bpp)
    img = Image.new("L", (width * 8, max(1, (n + width - 1) // width) * 8), 0)
    for i in range(n):
        img.paste(tile(data, i * 8 * bpp, bpp), (i % width * 8, i // width * 8))
    return img


def depth(data):
    """4 or 8: in 4bpp art both nibbles of a byte are used; 8bpp art uses byte values past 15 or long runs."""
    return 8 if sum(1 for b in data[::7] if b > 0x0F and (b >> 4) != (b & 15)) > len(data) / 7 * 0.55 else 4


def textures(data):
    """(name, image of colour indices) of every TEX0 texture in a BMD0/BTX0 file. 4x4-compressed ones are skipped."""
    base = data.find(b"TEX0")
    if base < 0:
        return
    info = base + struct.unpack_from("<H", data, base + 0x0E)[0]
    pixels = base + struct.unpack_from("<I", data, base + 0x14)[0]
    count = data[info + 1]
    params = info + struct.unpack_from("<H", data, info + 6)[0]
    names = params + 4 + 8 * count
    for i in range(count):
        p = struct.unpack_from("<I", data, params + 4 + 8 * i)[0]
        w, h, fmt = 8 << (p >> 20 & 7), 8 << (p >> 23 & 7), p >> 26 & 7
        bits = {1: 8, 2: 2, 3: 4, 4: 8, 6: 8, 7: 16}.get(fmt)
        if not bits:
            continue
        off = pixels + ((p & 0xFFFF) << 3)
        raw = bytes(data[off:off + w * h * bits // 8])
        if bits == 2:
            raw = bytes(b >> s & 3 for b in raw for s in (0, 2, 4, 6))
        elif bits == 4:
            raw = bytes(b >> s & 15 for b in raw for s in (0, 4))
        elif bits == 16:
            raw = raw[1::2]
        elif fmt == 1:
            raw = bytes((b & 31) if b >> 5 else 0 for b in raw)
        elif fmt == 6:
            raw = bytes(b >> 3 for b in raw)  # alpha carries the shape
        name = bytes(data[names + 16 * i:names + 16 * i + 16]).rstrip(b"\0").decode("ascii", "replace")
        yield name, Image.frombytes("L", (w, h), raw)


def images(leaves):
    """(label, image) of everything drawable among the leaves of one NitroFS file."""
    for path, d in leaves:
        if d[:4] in (b"BMD0", b"BTX0"):
            for tex, img in textures(d):
                yield f"{path.split('/', 1)[-1]} {tex}", img
    used = set()
    for i, (path, d) in enumerate(leaves):
        if d[:4] != b"RECN" or i + 1 >= len(leaves):
            continue
        used.add(i + 1)
        for c, img in enumerate(cell_images(d, leaves[i + 1][1])):
            if img:
                yield f"{path.split('/', 1)[-1]}:{c}", img
    for i, (path, d) in enumerate(leaves):
        if i in used or d[:4] in (b"RECN", b"RNAN", b"MYU0", b"YMDH", b"AI33", b"YPCH", b"BMD0", b"BTX0", b"BCA0",
                                  b"BMA0", b"BTA0", b"BVA0", b"DCDH") or len(d) < 1024:
            continue
        label = path.split("/", 1)[-1]
        if len(d) == 49152:  # a 256x192 8bpp picture, linear or tiled: show both
            yield label + " linear", Image.frombytes("L", (256, 192), bytes(d))
            yield label + " tiled", draw_tiles(d, 8)
        elif len(d) in (1536, 2048, 4096) and all(e[0] & 0x3FF < 1024 for e in struct.iter_unpack("<H", bytes(d[:64]))) \
                and i and len(leaves[i - 1][1]) >= 1024 and len(set(bytes(d[1::2]))) < 40:
            continue  # a screen map: drawn with its tiles below
        else:
            yield label, draw_tiles(d, depth(d))


def sheets(items, out, stem, width=1024, height=1400):
    """Pack labelled images (index -> grey) into PNG sheets; identical images appear once."""
    seen, page, pages = set(), None, []
    x = y = row = 0
    for label, img in items:
        key = (img.size, img.tobytes())
        if key in seen or img.getextrema()[0] == img.getextrema()[1]:
            continue
        seen.add(key)
        w, h = max(img.width, 6 * len(label)) + 6, img.height + 14
        if x + w > width:
            x, y, row = 0, y + row, 0
        if page is None or y + h > height:
            page = Image.new("L", (width, max(height, h)), 200)
            pages.append(page)
            x = y = row = 0
        ImageDraw.Draw(page).text((x + 2, y), label, fill=0)
        page.paste(img.point(GREY), (x + 2, y + 12))
        x, row = x + w, max(row, h)
    for i, p in enumerate(pages):
        p.save(out / f"{stem}_{i:02d}.png")
    return len(pages), len(seen)


def main(argv):
    if len(argv) < 3 or argv[0] != "sweep":
        print(__doc__)
        return 2
    out = Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name in argv[2:]:
        n, total = sheets(images(leafcache.leaves(name)), out, name.split(".")[0])
        print(f"{name}: {total} images, {n} sheets")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
