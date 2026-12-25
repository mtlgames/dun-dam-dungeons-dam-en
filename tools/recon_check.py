"""Phase 1 check: the claims in docs/re/ hold on this dump.

    python -X utf8 tools/recon_check.py"""
import collections
import re
import struct
import sys

import ndspy.rom

import check_rom
import fbe
import gfx

DOCS = gfx.ROOT / "docs" / "re"
# A code string: cp932 text with at least two kana, NUL-ended, starting on a 4-byte boundary.
CODE_STRING = re.compile(rb"(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]|[\x20-\x7e\n])+(?=\x00)")
KANA = re.compile("[ぁ-ゖァ-ヺ]")
EXPECTED = {
    "ymdh_tables": 771, "ymdh_strings": 24471,
    "offset_tables": 39, "offset_strings": 3470,
    "code_strings": 244, "code_strings_pointed": 240,
}


def code_modules(rom):
    yield "arm9", rom.arm9RamAddress, bytes(rom.arm9)
    for k, o in sorted(rom.loadArm9Overlays().items()):
        yield f"overlay{k:02d}", o.ramAddress, bytes(o.data)


def code_strings(rom):
    """(module, offset, text, [pointer offsets]) for the Japanese strings of arm9 and the overlays."""
    for name, base, data in code_modules(rom):
        words = collections.defaultdict(list)
        for i in range(0, len(data) - 3, 4):
            words[struct.unpack_from("<I", data, i)[0]].append(i)
        for m in CODE_STRING.finditer(data):
            # Binary bytes before a string can look like its first characters: without a pointer to the run's
            # start, take the next 4-byte boundary.
            start = m.start() if base + m.start() in words else m.start() + (-m.start() % 4)
            try:
                text = data[start:m.end()].decode("cp932")
            except UnicodeDecodeError:
                continue
            if len(KANA.findall(text)) >= 2 and len(KANA.findall(text)) * 3 >= len(text):
                yield name, start, text, words.get(base + start, [])


def offset_table(data):
    """Strings of a MYU0 table whose string pool follows the records (offsets count from byte 16), else {}."""
    size, records = fbe.records(data)
    pool = size * len(records)
    if not records or size % 4 or len(data) <= 16 + pool:
        return {}
    words = [w for r in records for w in struct.unpack(f"<{size // 4}I", r)]
    if pool not in words and pool + 8 not in words:
        return {}
    out = {}
    for w in words:
        if pool <= w < len(data) - 16 and w not in out:
            raw = data[16 + w:]
            try:
                out[w] = fbe.tokens(raw[:512])
            except (UnicodeDecodeError, KeyError, IndexError):
                pass
    return out


def measure(rom):
    got = collections.Counter()
    for path, data in fbe.rom_leaves(rom):
        if data[:4] == b"YMDH":
            got["ymdh_tables"] += 1
            for raw in fbe.strings(data):
                fbe.tokens(raw)  # raises on anything that is not cp932 text or a known code
                assert not any(raw[len(fbe.text_of(raw)):]), f"{path}: bytes after the terminator"
                got["ymdh_strings"] += 1
        elif data[:4] == b"MYU0":
            found = offset_table(data)
            if any(isinstance(t, str) and KANA.search(t) for tokens in found.values() for t in tokens):
                got["offset_tables"] += 1
                got["offset_strings"] += len(found)
    for _, _, _, pointers in code_strings(rom):
        got["code_strings"] += 1
        got["code_strings_pointed"] += bool(pointers)
    return got


def main():
    check_rom.check()
    rom = ndspy.rom.NintendoDSRom.fromFile(gfx.ROM)
    got = measure(rom)
    bad = [f"{k}: documented {v}, found {got[k]}" for k, v in EXPECTED.items() if got[k] != v]
    index = (DOCS / "README.md").read_text(encoding="utf-8")
    for name in ("containers.md", "text.md", "graphics.md"):
        if not (DOCS / name).is_file() or name not in index:
            bad.append(f"docs/re/{name} missing or not in the index")
    survey = (DOCS / "graphics.md").read_text(encoding="utf-8") if (DOCS / "graphics.md").is_file() else ""
    rows = re.findall(r"^\| G\d+ \| `([^`:]+)", survey, re.M)
    if not rows:
        bad.append("docs/re/graphics.md has no survey rows")
    for row in rows:
        name, _, leaf = row.partition("/")
        if name.endswith(".mods") or name not in rom.filenames.files:
            bad.append(f"survey row names no such file: {row}")
            continue
        paths = [p.split("~")[0] + p[len(p.split("/")[0]):] if "~" in p.split("/")[0] else p
                 for p, _ in fbe.walk(name, rom.files[rom.filenames.idOf(name)])]
        if leaf and not any(p == row or p.startswith(row + "/") for p in paths):
            bad.append(f"survey row names no such leaf: {row}")
    print(dict(got))
    for line in bad:
        print("FAIL", line)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
