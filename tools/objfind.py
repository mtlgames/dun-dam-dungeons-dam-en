"""Which file the sprites on a screen come from.

    python -X utf8 tools/objfind.py DUMP [--rom build/dun-dam_en.nds] [--box X,Y,W,H]

DUMP is written by tools/debug/objdump.lua. Lists every sprite whose corner lies in the box: place, size, depth, and the
archive leaves that hold its first non-blank tile."""
import argparse
import sys
from pathlib import Path

import ndspy.rom

sys.path.append(str(Path(__file__).resolve().parent))
import fbe  # noqa: E402

SIZES = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64), (1, 0): (16, 8), (1, 1): (32, 8),
         (1, 2): (32, 16), (1, 3): (64, 32), (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}
OAM, MAIN, SUB = 8, 8 + 0x800, 8 + 0x800 + 0x40000


def sprites(dump, engine):
    """[(index, x, y, w, h, bits, bytes of its tiles)] of one engine (0 main, 1 sub)."""
    control = int.from_bytes(dump[4 * engine:4 * engine + 4], "little")
    unit = 32 << (control >> 20 & 3) if control & 0x10 else 32
    tiles = dump[SUB:] if engine else dump[MAIN:SUB]
    out = []
    for n in range(128):
        at = OAM + 0x400 * engine + 8 * n
        a, b, c = (int.from_bytes(dump[at + i:at + i + 2], "little") for i in (0, 2, 4))
        if a & 0x300 == 0x200 or a >> 14 == 3:
            continue
        w, h = SIZES[a >> 14, b >> 14]
        x, y, bits = b & 0x1FF, a & 0xFF, 8 if a & 0x2000 else 4
        start = (c & 0x3FF) * unit
        out.append((n, x - 512 * (x >= 256), y - 256 * (y >= 192), w, h, bits, tiles[start:start + w * h * bits // 8]))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dump", type=Path)
    ap.add_argument("--rom", default="build/dun-dam_en.nds")
    ap.add_argument("--box", default="0,0,256,192")
    a = ap.parse_args()
    x0, y0, w0, h0 = map(int, a.box.split(","))
    dump = a.dump.read_bytes()
    found = [(engine, s) for engine in (0, 1) for s in sprites(dump, engine)
             if x0 <= s[1] < x0 + w0 and y0 <= s[2] < y0 + h0]
    wanted = {}
    for engine, (n, *_, bits, data) in found:
        size = bits * 8
        parts = [data[i:i + size] for i in range(0, len(data), size)]
        full = [p for p in parts if len(set(p)) > 3]
        wanted[engine, n] = full[0] if full else None
    where = {}
    for path, leaf in fbe.rom_leaves(ndspy.rom.NintendoDSRom.fromFile(a.rom)):
        for key, piece in wanted.items():
            if piece and piece in leaf:
                where.setdefault(key, []).append(f"{path}+{leaf.index(piece):#x}")
    for engine, (n, x, y, w, h, bits, _) in found:
        print(("main", "sub")[engine], n, f"{x},{y}", f"{w}x{h}", f"{bits}bpp", " ".join(where.get((engine, n), ["-"])[:4]))


if __name__ == "__main__":
    main()
