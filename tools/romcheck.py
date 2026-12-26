"""The build writes nothing outside what it means to (the skill's romdiff.py, for an image ndspy repacks).

    python -X utf8 tools/romcheck.py [ORIGINAL] [BUILT]

Files move when they grow, so the two images are compared part by part:
- ARM7, the file list and the number of overlays are the same;
- a data file may differ only if it holds script text, a redrawn sprite, the font or the name screen, and inside it
  (decoded leaf by leaf) the same leaves exist and only those differ;
- in ARM9 and the overlays a byte may differ only in an engine patch (tools/engine.py), a code string's own room, a
  pointer slot of a code string, the two literals of the resident block, or past the old autoload list (the block)."""
import struct
import sys
from pathlib import Path

import ndspy.rom

import engine
import fbe
import gfx_en
import insert
import name_screen
import nftr
import pictures
import textcodec

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT / "rom" / "Dun-Dam - Dungeons & Dam.nds"
BUILT = ROOT / "build" / "dun-dam_en.nds"


def base_name(path):
    return path.split("/")[0].split("~")[0]


def allowed_leaves(documents):
    paths = {d["source"] for d in documents if d["format"] != "code"}
    return paths | set(gfx_en.leaves()) | set(pictures.leaves()) | {gfx_en.MISSION_ROW, name_screen.KANA, name_screen.LATIN, *name_screen.MAPS}


def allowed_files(documents):
    return {base_name(p) for p in allowed_leaves(documents)} | {nftr.NAME}


def leaf_errors(name, old, new, may):
    """Lines about leaves of the file `name` that appeared, vanished or changed without being meant to."""
    a, b = dict(fbe.walk(name, old)), dict(fbe.walk(name, new))
    if a.keys() != b.keys():
        return [f"{name}: the leaves differ: {sorted(a.keys() ^ b.keys())[:5]}"]
    stray = [path for path in a if a[path] != b[path] and path not in may]
    return [f"{name}: {len(stray)} leaves differ that should not, first {stray[0]}"] if stray else []


def code_ranges(documents, modules):
    """{module: [(start, end)]} of the addresses the build may write."""
    out = {name: [] for name in modules}
    for doc in documents:
        if doc["format"] != "code":
            continue
        for e in doc["entries"]:
            at = int(e["ptr"], 16)
            old = len(textcodec.encode_text(e["jp"]))
            room = e["max"] + 1 if e["max"] else (at + old + 4 & ~3) - at
            out[doc["source"]].append((at, at + room))
            for module, site in e["slots"]:
                out[module].append((modules[module][0] + int(site, 16), modules[module][0] + int(site, 16) + 4))
    for key, words in engine.PATCHES.items():
        name = key if key == "arm9" else f"overlay{key:02d}"
        out[name] += [(at, at + 4) for at, _, _ in words]
    base = modules["overlay06"][0]
    out["overlay06"] += [(base + at, base + at + 4) for pair in name_screen.TAB_POINTERS for at in pair]
    out["arm9"] += [(insert.MODULE_PARAMS, insert.MODULE_PARAMS + 8), (insert.ARENA_LO_AT, insert.ARENA_LO_AT + 4)]
    return out


def modules(rom):
    out = {"arm9": (rom.arm9RamAddress, bytes(rom.arm9))}
    for k, o in rom.loadArm9Overlays().items():
        out[f"overlay{k:02d}"] = (o.ramAddress, bytes(o.data), o.fileID)
    return out


def check(original, built):
    """Lines about what is wrong; empty if nothing is."""
    a, b = ndspy.rom.NintendoDSRom(original), ndspy.rom.NintendoDSRom(built)
    documents, errors = insert.docs(), []
    old, new = modules(a), modules(b)
    if bytes(a.arm7) != bytes(b.arm7):
        errors.append("ARM7 differs")
    if a.filenames.files != b.filenames.files or len(a.files) != len(b.files) or old.keys() != new.keys():
        return errors + ["the file list or the overlays differ"]
    overlay_files = {m[2] for name, m in old.items() if name != "arm9"}
    names = {a.filenames.firstID + i: n for i, n in enumerate(a.filenames.files)}
    may, leaves = allowed_files(documents), allowed_leaves(documents)
    for i, (x, y) in enumerate(zip(a.files, b.files)):
        if x == y or i in overlay_files:
            continue
        name = names.get(i)
        if name not in may:
            errors.append(f"file {i} ({name}) differs")
        elif name != nftr.NAME:
            errors += leaf_errors(name, x, y, leaves)
    ranges = code_ranges(documents, old)
    list_at = struct.unpack_from("<I", a.arm9, insert.MODULE_PARAMS - a.arm9RamAddress)[0] - a.arm9RamAddress
    for name, (base, x, *_) in old.items():
        y = new[name][1]
        end = list_at if name == "arm9" else len(x)
        if name != "arm9" and len(x) != len(y):
            errors.append(f"{name}: size differs")
            continue
        ok = bytearray(end)
        for start, stop in ranges[name]:
            lo, hi = max(start - base, 0), min(stop - base, end)
            if lo < hi:
                ok[lo:hi] = b"\1" * (hi - lo)
        stray = [i for i in range(end) if x[i] != y[i] and not ok[i]]
        if stray:
            errors.append(f"{name}: {len(stray)} bytes differ outside the allowed ranges, first at {base + stray[0]:#x}")
    return errors


def main(argv):
    original = Path(argv[0]) if argv else ORIGINAL
    built = Path(argv[1]) if len(argv) > 1 else BUILT
    errors = check(original.read_bytes(), built.read_bytes())
    print("\n".join(errors) or "romcheck: only the allowed places differ")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
