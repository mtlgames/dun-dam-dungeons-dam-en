"""build.py: original ROM + the repo's English files -> build/dun-dam_en.nds.

    python -X utf8 tools/build.py
    python -X utf8 tools/build.py --marker [--scale 1.5 | --columns 45] [--group BOX ...]   build/marker.nds: every
                              untranslated string shows its number and a ruler (tools/marker.py)
    python -X utf8 tools/build.py --set ID=TEXT ... --out FILE                             single lines, for box tests

Checks the dump against rom.sha1 first. With no texts and no font the output is byte-identical (tests/test_build.py)."""
import argparse
import sys
from pathlib import Path

import ndspy.rom

import banner
import check_rom
import engine
import font_en
import gfx_en
import insert
import marker
import name_screen
import ndsrom
import nftr
import pictures

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Dun-Dam - Dungeons & Dam.nds"
OUT = ROOT / "build" / "dun-dam_en.nds"


def build(orig, texts=None, documents=None, font=False):
    """The finished image as bytes, from the original image. font: the English font and the engine changes."""
    rom = ndspy.rom.NintendoDSRom(orig)
    english = font_en.build(rom.getFileByName(nftr.NAME)) if font else b""
    if texts or font:
        insert.apply(rom, texts or {}, documents or [], engine.resident(nftr.Font(english)) if font else b"")
    if font:
        rom.setFileByName(nftr.NAME, english)
        engine.apply(rom)
        graphics(rom)
        name_screen.apply(rom)
        banner.apply(rom)
    return ndsrom.save(rom, orig)


def graphics(rom):
    """The redrawn sprites (gfx/en) and tutorial pictures (gfx/pictures) into their files."""
    new = gfx_en.leaves() | pictures.leaves() | gfx_en.MOVES
    for name in dict.fromkeys(path.split("/")[0].split("~")[0] for path in new):
        rom.setFileByName(name, insert.rebuild(name, rom.getFileByName(name), new))
    if new:  # rebuild takes out what it wrote
        raise ValueError(f"sprites without a place in the ROM: {', '.join(new)}")


def marker_texts(documents, orig_font, scale=1.0, columns=0, groups=()):
    numbers = marker.numbers(documents)
    return {e["id"]: marker.text(e, numbers[e["id"]], orig_font, scale, columns)
            for d in documents for e in d["entries"]
            if e["id"] in numbers and (not groups or e["box"] in groups)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--marker", action="store_true")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--columns", type=int, default=0)
    ap.add_argument("--group", nargs="*", default=())
    ap.add_argument("--set", action="append", default=[], metavar="ID=TEXT")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    check_rom.check()
    documents = insert.docs()
    texts = insert.english(documents)
    if a.marker:
        texts = marker_texts(documents, nftr.load(), a.scale, a.columns, a.group) | texts
    for item in a.set:
        ident, _, text = item.partition("=")
        texts[ident] = text.replace("\\n", "\n")
    out = (a.out or (ROOT / "build" / "marker.nds" if a.marker else OUT)).resolve()
    data = build(ROM.read_bytes(), texts, documents, font=True)
    out.parent.mkdir(exist_ok=True, parents=True)
    # Rewriting the same 64 MB makes the next emulator boot much slower (virus scan), so only write a changed image.
    same = out.is_file() and out.read_bytes() == data
    if not same:
        out.write_bytes(data)
    print(f"built {out.name} ({len(data)} bytes, {len(texts)} texts{', unchanged' if same else ''})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
