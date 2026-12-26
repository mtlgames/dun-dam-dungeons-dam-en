"""The English font: the game's own FontData.NFTR with proportional ASCII.

The game's text layer already moves the pen by each glyph's own advance (docs/re/text.md, Font); the original gives all
ASCII a fixed 7 px. Here every ASCII glyph starts at the pen and advances by its ink plus the 1 px shadow, digits share
one width so columns of numbers line up, the cramped letters are redrawn, and the ASCII the font lacks is added in
glyphs of half-width kana that the English script never uses.

    python -X utf8 tools/font_en.py sheet OUT.png"""
import sys

import nftr

INK, SHADOW = 1, 2
SPACE = 4
DIGIT = 6

# Rows from the top of the cell; # = ink. The shadow is added below and right, like the game's own glyphs.
REDRAWN = {
    "-": ["", "", "", "", "", "###"],
    "M": ["#.....#", "##...##", "##...##", "#.#.#.#", "#.#.#.#", "#..#..#", "#..#..#", "#.....#", "#.....#", "#.....#"],
    "W": ["#.....#", "#.....#", "#.....#", "#..#..#", "#..#..#", "#..#..#", "#.#.#.#", "#.#.#.#", ".#...#.", ".#...#."],
    "N": ["#....#", "##...#", "##...#", "#.#..#", "#.#..#", "#..#.#", "#..#.#", "#...##", "#...##", "#....#"],
    "m": ["", "", "", "", "######.", "#..#..#", "#..#..#", "#..#..#", "#..#..#", "#..#..#"],
    "w": ["", "", "", "", "#..#..#", "#..#..#", "#..#..#", "#..#..#", "#..#..#", ".##.##."],
    "l": ["#.", "#.", "#.", "#.", "#.", "#.", "#.", "#.", "#.", "##"],   # the original one reads as a 1
    "&": [".##...", "#..#..", "#..#..", "#..#..", ".##...", ".##...", "#..#.#", "#...#.", "#...#.", ".###.#"],
    "@": [".#####.", "#.....#", "#..##.#", "#.#.#.#", "#.#.#.#", "#.#.#.#", "#..###.", "#......", ".#####."],
    "%": ["##...#", "##...#", "##..#.", "....#.", "...#..", "..#...", ".#....", ".#..##", "#...##", "#...##"],
    "#": ["", ".#.#.", ".#.#.", "#####", ".#.#.", ".#.#.", ".#.#.", "#####", ".#.#.", ".#.#."],
    "*": ["", "", "..#..", "#.#.#", ".###.", ".###.", "#.#.#", "..#.."],
    "+": ["", "", "", "..#..", "..#..", "#####", "..#..", "..#.."],
    "$": ["..#..", ".####", "#.#..", "#.#..", ".###.", "..#.#", "..#.#", "####.", "..#.."],
    "`": ["#.", ".#", ".#"],
    "~": ["", "", "", "", ".#..#", "#.##."],
    "\"": ["#.#", "#.#", "#.#"],
    "'": ["#", "#", "#"],
}
# The added characters take the glyphs of these half-width kana.
ADDED = dict(zip("$*+`", "ｦｧｨｩ"))
# Blanks of 0..12 px (bytes 0xB0..0xBC), for the column padding of tools/engine.py.
BLANKS = "ｰｱｲｳｴｵｶｷｸｹｺｻｼ"
# Several characters in one glyph, drawn as the characters would be: "'s Squad" is 5 bytes as "ｽｾｿd", so a squad name
# fits the 16-byte buffers made for a Japanese one (tools/insert.py, SQUAD_NAME). "ﾀ" is a "%" that the game's printf
# leaves alone (tools/insert.py, PERCENT). "ﾁﾂﾃ" make room for a blank in the report's labels (REPORT_LABELS there).
LIGATURES = {"ｽ": "'sｳ", "ｾ": "Sq", "ｿ": "ua", "ﾀ": "%", "ﾁ": "ct", "ﾂ": "ir", "ﾃ": "ag"}


def with_shadow(rows, font):
    grid = [[0] * font.cell_w for _ in range(font.cell_h)]
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c == "#":
                for dx, dy in ((1, 0), (0, 1), (1, 1)):
                    if x + dx < font.cell_w and y + dy < font.cell_h and not grid[y + dy][x + dx]:
                        grid[y + dy][x + dx] = SHADOW
                grid[y][x] = INK
    return grid


def build(data):
    """The English FontData.NFTR from the original one."""
    font = nftr.Font(data)
    for ch, donor in ADDED.items():
        font.map_code(font.code(ch), font.cmap[font.code(donor)])
    for ch, rows in REDRAWN.items():
        font.set_pixels(font.glyph(ch), with_shadow(rows, font))
    for code in range(0x21, 0x7F):
        g = font.cmap[code]
        ink = [x for row in font.pixels(g) for x, v in enumerate(row) if v]
        width = max(ink) + 1
        if chr(code).isdigit():
            font.set_widths(g, (DIGIT - width) // 2, width, DIGIT)
        else:
            font.set_widths(g, 0, width, width)
    # a free pixel in front: the original's 2 px hyphen was lost in "Anti-Human" where lists set letters closer
    font.set_widths(font.glyph("-"), 1, 4, 5)
    font.set_widths(font.cmap[0x20], 0, 0, SPACE)
    for px, ch in enumerate(BLANKS):
        font.set_pixels(font.glyph(ch), with_shadow([], font))
        font.set_widths(font.glyph(ch), 0, 0, px)
    for lig, chars in LIGATURES.items():
        grid, pen = [[0] * font.cell_w for _ in range(font.cell_h)], 0
        for c in chars:
            g = font.glyph(c)
            left, _, advance = font.widths(g)
            for y, row in enumerate(font.pixels(g)):
                for x, v in enumerate(row):
                    if v and (v == INK or not grid[y][pen + left + x]):
                        grid[y][pen + left + x] = v
            pen += advance
        if pen > font.cell_w:
            raise ValueError(f"font_en.py: {chars!r} is {pen} px, a glyph holds {font.cell_w}")
        font.set_pixels(font.glyph(lig), grid)
        font.set_widths(font.glyph(lig), 0, pen, pen)
    # Full-width letters, digits and signs (typed names, numbers the code prints in full width) look like the ASCII ones.
    for code in range(0x21, 0x7F):
        wide = chr(code + 0xFEE0)
        if font.has(wide):
            font.set_pixels(font.glyph(wide), font.pixels(font.cmap[code]))
            font.set_widths(font.glyph(wide), *font.widths(font.cmap[code]))
    return bytes(font.data)


def main():
    font = nftr.load()
    nftr.sheet(nftr.Font(build(font.data)), sys.argv[2], "".join(map(chr, range(0x20, 0x7F))))


if __name__ == "__main__":
    main()
