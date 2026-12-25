"""Save editor (docs/re/flow.md §Save). Start from a save the game wrote; the checksum is fixed on write.

    python -X utf8 tools/debug/save.py BASE.dsv OUT.dsv [--money N] [--name TEXT]"""
import argparse
import struct
from pathlib import Path

SUM_AT = 0x24                 # u32: XOR of the u32 words of the "RCWB" block's data
DATA, SIZE = 0x28, 0x1700
MONEY = 0x1510                # u32, sp
NAME = 0x28                   # first member's name: 8 u16 Shift-JIS codes, padded with 0x0001
NAME_CHARS = 8


def checksum(save):
    total = 0
    for (word,) in struct.iter_unpack("<I", bytes(save[DATA:DATA + SIZE])):
        total ^= word
    return total


def edit(save, money=None, name=None):
    out = bytearray(save)
    if out[:4] != b"DDSH" or out[0x20:0x24] != b"RCWB" or checksum(out) != struct.unpack_from("<I", out, SUM_AT)[0]:
        raise ValueError("not a game-written Dun-Dam save")
    if money is not None:
        struct.pack_into("<I", out, MONEY, money)
    if name is not None:
        codes = [int.from_bytes(c.encode("cp932"), "big") for c in name]
        if not 0 < len(codes) <= NAME_CHARS:
            raise ValueError(f"name: 1 to {NAME_CHARS} characters")
        struct.pack_into(f"<{NAME_CHARS}H", out, NAME, *codes, *[1] * (NAME_CHARS - len(codes)))
    struct.pack_into("<I", out, SUM_AT, checksum(out))
    return bytes(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("base")
    ap.add_argument("out")
    ap.add_argument("--money", type=int)
    ap.add_argument("--name")
    a = ap.parse_args()
    Path(a.out).write_bytes(edit(Path(a.base).read_bytes(), a.money, a.name))


if __name__ == "__main__":
    main()
