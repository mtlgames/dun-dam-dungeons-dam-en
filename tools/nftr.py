"""FontData.NFTR: read, measure, edit and write the game's font (docs/re/text.md, Font).

    python -X utf8 tools/nftr.py sheet OUT.png [--rom ROM]   every ASCII glyph, zoomed, with its widths
    python -X utf8 tools/nftr.py width "text"  [--rom ROM]   pixel width of a string, as the game advances it

A glyph is drawn `left` pixels right of the pen, `glyph` pixels wide, and moves the pen by `advance`."""
import argparse
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT / "rom" / "Dun-Dam - Dungeons & Dam.nds"
NAME = "FontData.NFTR"


class Font:
    def __init__(self, data):
        self.data = bytearray(data)
        self.cmap = {}          # Shift-JIS code -> glyph index
        self.sections = []
        assert self.data[:4] == b"RTFN", "not an NFTR font"
        p, count = struct.unpack_from("<HH", self.data, 0xC)
        for _ in range(count):
            magic = bytes(self.data[p:p + 4][::-1])
            size = struct.unpack_from("<I", self.data, p + 4)[0]
            self.sections.append((magic, p, size))
            if magic == b"CGLP":
                self.cell_w, self.cell_h, self.cell_size = struct.unpack_from("<BBH", self.data, p + 8)
                self.bpp = self.data[p + 14]
                self.glyphs_at, self.glyph_count = p + 16, (size - 16) // self.cell_size
            elif magic == b"CWDH":
                first, last = struct.unpack_from("<HH", self.data, p + 8)
                assert first == 0, "one width table from glyph 0 expected"
                self.widths_at, self.width_count = p + 16, last + 1
            elif magic == b"CMAP":
                self._read_cmap(p)
            elif magic == b"FINF":
                self.line_feed, self.alternate = struct.unpack_from("<xBH", self.data, p + 8)
            p += size

    def _read_cmap(self, p):
        first, last, kind = struct.unpack_from("<HHI", self.data, p + 8)
        q = p + 20
        if kind == 0:
            start = struct.unpack_from("<H", self.data, q)[0]
            pairs = [(c, start + c - first) for c in range(first, last + 1)]
        elif kind == 1:
            pairs = [(c, struct.unpack_from("<H", self.data, q + 2 * i)[0]) for i, c in enumerate(range(first, last + 1))]
        else:
            n = struct.unpack_from("<H", self.data, q)[0]
            pairs = [struct.unpack_from("<HH", self.data, q + 2 + 4 * i) for i in range(n)]
        for code, glyph in pairs:
            if glyph != 0xFFFF:
                self.cmap.setdefault(code, glyph)

    def map_code(self, code, glyph):
        """Point a code inside a table-type CMAP block at `glyph`."""
        for magic, p, _ in self.sections:
            if magic == b"CMAP":
                first, last, kind = struct.unpack_from("<HHI", self.data, p + 8)
                if kind == 1 and first <= code <= last:
                    struct.pack_into("<H", self.data, p + 20 + 2 * (code - first), glyph)
                    self.cmap[code] = glyph
                    return
        raise ValueError(f"no CMAP table holds {code:#x}")

    def code(self, ch):
        raw = ch.encode("cp932")
        return raw[0] if len(raw) == 1 else raw[0] << 8 | raw[1]

    def has(self, ch):
        try:
            return self.code(ch) in self.cmap
        except UnicodeEncodeError:
            return False

    def glyph(self, ch):
        """Glyph index as the game picks it: the font's alternate glyph when the character is missing."""
        return self.cmap.get(self.code(ch), self.alternate)

    def widths(self, index):
        """(left, glyph, advance)."""
        return struct.unpack_from("<bBb", self.data, self.widths_at + 3 * index)

    def set_widths(self, index, left, glyph, advance):
        struct.pack_into("<bBb", self.data, self.widths_at + 3 * index, left, glyph, advance)

    def pixels(self, index):
        """Rows of palette values."""
        raw = self.data[self.glyphs_at + index * self.cell_size:][:self.cell_size]
        bits = "".join(f"{b:08b}" for b in raw)
        n = self.bpp
        flat = [int(bits[i * n:(i + 1) * n], 2) for i in range(self.cell_w * self.cell_h)]
        return [flat[y * self.cell_w:(y + 1) * self.cell_w] for y in range(self.cell_h)]

    def set_pixels(self, index, rows):
        n = self.bpp
        bits = "".join(f"{v:0{n}b}" for row in rows for v in row).ljust(self.cell_size * 8, "0")
        raw = bytes(int(bits[i:i + 8], 2) for i in range(0, len(bits), 8))
        at = self.glyphs_at + index * self.cell_size
        self.data[at:at + self.cell_size] = raw

    def width(self, text, spacing=0):
        """Pixels the pen moves over one line of text (no control codes)."""
        return sum(self.widths(self.glyph(ch))[2] + spacing for ch in text)


def load(rom_path=ORIGINAL):
    import ndspy.rom
    return Font(ndspy.rom.NintendoDSRom.fromFile(rom_path).getFileByName(NAME))


def sheet(font, out, chars, zoom=6, columns=16):
    from PIL import Image, ImageDraw
    cw, ch = (font.cell_w + 3) * zoom, (font.cell_h + 3) * zoom + 12
    img = Image.new("RGB", (cw * columns, ch * ((len(chars) + columns - 1) // columns)), "white")
    draw = ImageDraw.Draw(img)
    shades = ["#e8e8ff", "#000000", "#999999", "#cc6666"]
    for i, c in enumerate(chars):
        x0, y0 = i % columns * cw, i // columns * ch
        g = font.glyph(c)
        for y, row in enumerate(font.pixels(g)):
            for x, v in enumerate(row):
                box = [x0 + x * zoom, y0 + 12 + y * zoom, x0 + x * zoom + zoom - 2, y0 + 12 + y * zoom + zoom - 2]
                draw.rectangle(box, fill=shades[v])
        draw.text((x0, y0), f"{c if ord(c) < 127 else hex(ord(c))} {font.widths(g)}" + ("" if font.has(c) else " NONE"),
                  fill="red")
    img.save(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["sheet", "width"])
    ap.add_argument("arg")
    ap.add_argument("--rom", default=ORIGINAL)
    ap.add_argument("--chars", default="".join(map(chr, range(0x20, 0x7F))))
    a = ap.parse_args()
    font = load(a.rom)
    if a.cmd == "width":
        print(font.width(a.arg))
    else:
        sheet(font, a.arg, a.chars)


if __name__ == "__main__":
    main()
