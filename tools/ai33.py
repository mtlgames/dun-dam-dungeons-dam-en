"""AI33 script bytecode (docs/re/flow.md): code from the offset at +4; each instruction is u16 opcode, u16 argument
count, then per argument u16 kind (1 = immediate) and u16 value.

    python -X utf8 tools/ai33.py LEAF [--rom ROM]     disassembly, the strings of the next leaf (YMDH) below it"""
import argparse
import struct
from pathlib import Path

import fbe

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT / "rom" / "Dun-Dam - Dungeons & Dam.nds"


def instructions(data):
    """[(offset, opcode, [(kind, value)])]"""
    assert data[:4] == b"AI33", data[:4]
    at, out = struct.unpack_from("<I", data, 4)[0], []
    while at + 4 <= len(data):
        op, n = struct.unpack_from("<HH", data, at)
        if at + 4 + 4 * n > len(data):
            break
        out.append((at, op, [struct.unpack_from("<HH", data, at + 4 + 4 * i) for i in range(n)]))
        at += 4 + 4 * n
    return out


# Message commands (docs/re/flow.md, Scripts); the string number is the first argument.
WINDOW, CLOSE, LINE, NAME, CHOICE, WAIT = 15, 16, 19, 21, 60, 91
NARRATION = 4   # window kind without a frame or name plate


BOX_LINES = 3   # a message box draws three lines


def roles(data, count):
    """What each of the `count` strings beside a script is: {string: (role, speaker string or None)}, and the pages:
    lists of the strings shown together in one box. role: name, line, narration, choice."""
    out, window, speaker, pages, page = {}, None, None, [], []
    for _, op, args in instructions(data):
        number = args[0][1] if args and args[0][0] == 1 else None
        if op == WINDOW:
            window, speaker = number, None
        elif op == CLOSE:
            window, speaker = None, None
        elif op == WAIT:
            pages.append(page)
            page = []
        elif op in (LINE, NAME, CHOICE) and number is not None and number < count:
            if op == NAME:
                speaker = number
                out[number] = "name", None
            elif op == CHOICE:
                out.setdefault(number, ("choice", None))
            else:
                page.append(number)
                out[number] = ("narration" if window == NARRATION else "line"), speaker
    pages.append(page)
    # More lines than a box holds: scripts that jump between them. Those stay single lines.
    return out, [p for p in pages if 1 < len(p) <= BOX_LINES and p == list(range(p[0], p[0] + len(p)))]


def show(args):
    return ", ".join(str(v) if k == 1 else f"{k}:{v}" for k, v in args)


def main():
    import ndspy.rom
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("leaf")
    ap.add_argument("--rom", default=ORIGINAL)
    a = ap.parse_args()
    leaves = dict(fbe.rom_leaves(ndspy.rom.NintendoDSRom.fromFile(a.rom)))
    for at, op, args in instructions(leaves[a.leaf]):
        print(f"{at:05x} {op:3d}  {show(args)}")


if __name__ == "__main__":
    main()
