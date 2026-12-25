"""Text insertion: Japanese put back gives the original leaves; English lands where every pointer looks."""
import re
import struct
import sys
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import engine  # noqa: E402
import extract  # noqa: E402
import fbe  # noqa: E402
import insert  # noqa: E402
import textcodec  # noqa: E402


@pytest.fixture(scope="module")
def orig():
    return build.ROM.read_bytes()


@pytest.fixture(scope="module")
def documents():
    return insert.docs()


def test_japanese_put_back_is_identical(orig, documents):
    leaves = dict(fbe.rom_leaves(ndspy.rom.NintendoDSRom(orig)))
    wrong = [d["source"] for d in documents if d["format"] != "code"
             and insert.leaf(leaves[d["source"]], d, {}) != leaves[d["source"]]]
    assert not wrong, wrong[:10]


def test_no_text_is_identical(orig):
    assert build.build(orig) == orig


def test_marker_reads_back(orig, documents):
    """Every marker text is found again through the ROM's own tables and pointers, long enough to force relocation."""
    texts = build.marker_texts(documents, build.nftr.load(), scale=1.6)
    rom = ndspy.rom.NintendoDSRom(orig)
    size = insert.apply(rom, texts, documents)
    assert size > 0
    arm9, base = bytes(rom.arm9), rom.arm9RamAddress
    start, end = struct.unpack_from("<II", arm9, insert.MODULE_PARAMS - base)
    assert end == base + len(arm9) and end - start == 36
    dest, length, bss = struct.unpack_from("<III", arm9, end - 12 - base)
    assert dest == insert.ARENA_LO and length >= size and bss == 0
    assert struct.unpack_from("<I", arm9, insert.ARENA_LO_AT - base)[0] == dest + length
    block = arm9[start - base - length:start - base]

    leaves = dict(fbe.rom_leaves(rom))
    modules = {n: (b, d) for n, b, d in extract.code_modules(rom)}

    def at(address, module):
        if dest <= address < dest + length:
            return textcodec.strip_nul(block[address - dest:])
        b, d = modules[module]
        return textcodec.strip_nul(d[address - b:])

    checked = 0
    for d in documents:
        if d["format"] == "ymdh":
            table = fbe.strings(leaves[d["source"]])
        for e in d["entries"]:
            want = textcodec.encode_text(insert.stored(e, texts[e["id"]]) if e["id"] in texts else e["jp"])
            if d["format"] == "ymdh":
                shown = [textcodec.strip_nul(table[i]) for i in e.get("lines", [e["ptr"]])]
                assert b"\n".join(shown) == want, e["id"]
            elif d["format"] == "myu0_fixed":
                assert textcodec.strip_nul(leaves[d["source"]][16 + e["ptr"] * d["record_size"]:]) == want, e["id"]
            elif d["format"] == "myu0_pool":
                data = leaves[d["source"]]
                for record, field in e["slots"]:
                    lines = []
                    for i in range(e.get("span", 1)):
                        p = struct.unpack_from("<I", data, 16 + record * d["record_size"] + 4 * (field + i))[0]
                        lines.append(textcodec.strip_nul(data[16 + p:]))
                    assert b"\n".join(lines).rstrip(b"\n") == want.rstrip(b"\n"), e["id"]
            else:
                for module, site in e["slots"]:
                    address = struct.unpack_from("<I", modules[module][1], int(site, 16))[0]
                    assert at(address, d["source"]) == want, e["id"]
            checked += len(e.get("lines", "1"))
    assert checked == 24471 + 849 + 550 + sum(len(d["entries"]) for d in documents if d["format"] == "myu0_pool")


def test_control_codes_are_read_at_odd_addresses(orig, documents):
    """The engine reads code numbers and arguments as single bytes, so none may need the high byte."""
    rom = ndspy.rom.NintendoDSRom(orig)
    before = bytes(rom.arm9)
    engine.apply(rom)
    changed = {i & ~3 for i in range(len(before)) if before[i] != rom.arm9[i]}
    assert changed == {address - rom.arm9RamAddress for address, _, _ in engine.PATCHES["arm9"]}
    with pytest.raises(ValueError):
        engine.apply(rom)  # the original instructions are gone
    high = []
    for d in documents:
        for e in d["entries"]:
            for kind, digits in re.findall(r"\{(ctl|end):([0-9A-Fa-f]+)\}", e["jp"]):
                raw = bytes.fromhex(digits)  # ctl: number, argument as halfwords; end: argument count, then the number
                high += [e["id"]] if any(raw[1::2] if kind == "ctl" else raw[2:]) else []
    assert not high, high[:5]


def test_a_page_splits_into_its_lines():
    assert insert.split_page(b"a", None) == [b"a"]
    assert insert.split_page(b"a", [3, 4, 5]) == [b"a", b"", b""]
    assert insert.split_page(b"a\nb\nc", [3, 4]) == [b"a", b"b\nc"]
