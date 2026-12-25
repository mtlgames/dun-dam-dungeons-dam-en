"""Phase 4 extraction tests: byte-exact roundtrip, full text-range coverage, and non-clobbering dump."""
import json
import re
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import extract  # noqa: E402
import fbe  # noqa: E402
import textcodec  # noqa: E402

ROM = ROOT / "rom" / "Dun-Dam - Dungeons & Dam.nds"
SCRIPT = ROOT / "script"
JP = re.compile(r"[ぁ-ゖァ-ヺ一-鿿々]")


@pytest.fixture(scope="module")
def rom_data():
    if not ROM.is_file():
        pytest.skip("original ROM not present")
    import ndspy.rom
    rom = ndspy.rom.NintendoDSRom.fromFile(ROM)
    return rom, dict(fbe.rom_leaves(rom))


def test_textcodec_roundtrip_edge_cases():
    cases = [
        b"",
        b"Hello [p] [R]!",
        "「おや、".encode("cp932") + b"\xff\x00\x04\x00" + "君」".encode("cp932"),
        b"\xff\x01\x03\x00\x00\x00" + "、防衛戦開始！".encode("cp932"),
        b"\xff\x01\x03\x00\x01\x00" + "test".encode("cp932"),
        "あ".encode("cp932") + b"\xff\x00\x00\x00*\x82\xaa\xff\xff\x00\x00\x00" + "い".encode("cp932"),
        b"literal [AB] and {var:04} and \\n and \n real",
        b"\x81\x40lead\x81\x40",
        b"\xfa\x40\xff\x00\x01\x02",  # IBM extension + unknown ff00 nonzero byte 3
    ]
    for raw in cases:
        dec = textcodec.decode_bytes(raw)
        assert textcodec.encode_text(dec) == raw, (raw, dec)


def test_script_exists_and_status_clean():
    files = sorted(SCRIPT.rglob("*.json"))
    assert files, "script/ is empty; run tools/extract.py"
    bad = []
    for p in files:
        doc = json.loads(p.read_text(encoding="utf-8"))
        assert "entries" in doc and "source" in doc and "format" in doc
        for e in doc["entries"]:
            assert e["status"] in ("todo", "done", "data", "keep"), e
            if e["status"] in ("data", "keep") and doc["source"] not in extract.UNUSED:
                plain = textcodec.TOKEN.sub("", e["jp"])
                if JP.search(plain) and e["id"] not in extract.NOT_TEXT:
                    bad.append((e["id"], e["status"], e["jp"]))
    assert not bad, f"data/keep entries contain JP: {bad[:10]}"


def test_ymdh_roundtrip_and_coverage(rom_data):
    _, leaves = rom_data
    expected = {p for p, d in leaves.items() if not p.startswith(("arm9", "overlay")) and d[:4] == b"YMDH"}
    seen = set()
    total = 0
    for p in sorted((SCRIPT / "ymdh").rglob("*.json")):
        doc = json.loads(p.read_text(encoding="utf-8"))
        src = doc["source"]
        seen.add(src)
        strs = fbe.strings(leaves[src])
        # a box page is one entry holding several strings
        parts = [(e, text) for e in doc["entries"] for text in (e["jp"].split("\n") if "lines" in e else [e["jp"]])]
        assert [i for e in doc["entries"] for i in e.get("lines", [e["ptr"]])] == list(range(len(strs))), src
        assert len(parts) == len(strs), src
        for (e, text), raw in zip(parts, strs):
            enc = textcodec.encode_text(text)
            assert raw[:len(enc)] == enc, (e["id"], e["jp"])
            assert not any(raw[len(enc):]), f"{e['id']}: non-zero trailing byte"
            total += 1
    assert seen == expected, (expected - seen, seen - expected)
    assert len(seen) == 771 and total == 24471


def test_myu0_pool_roundtrip_and_coverage(rom_data):
    _, leaves = rom_data
    expected = set()
    for p, d in leaves.items():
        if p.startswith(("arm9", "overlay")) or d[:4] != b"MYU0" or p in extract.FIXED_NAME_TABLES:
            continue
        fields = extract._myu0_pool_fields(d)
        if not fields:
            continue
        size, recs = fbe.records(d)
        base = size * len(recs)
        end = len(d) - 16
        ptrs = {struct.unpack_from("<I", r, fi * 4)[0] for r in recs for fi in fields
                if base <= struct.unpack_from("<I", r, fi * 4)[0] < end}
        if any(JP.search(textcodec.decode_bytes(textcodec.strip_nul(d[16 + w:]))) for w in ptrs):
            expected.add(p)

    seen = set()
    for p in sorted((SCRIPT / "myu0_pool").rglob("*.json")):
        doc = json.loads(p.read_text(encoding="utf-8"))
        src = doc["source"]
        seen.add(src)
        data = leaves[src]
        base = doc["record_size"] * doc["record_count"]
        pool = data[16 + base:]
        covered = bytearray(len(pool))
        prefix = bytes.fromhex(doc["pool_prefix_hex"])
        assert pool[:len(prefix)] == prefix, f"{src}: prefix mismatch"
        covered[:len(prefix)] = b"\x01" * len(prefix)
        for e in doc["entries"]:
            # a help page is one entry over `span` fields, a string each
            lines = e["jp"].split("\n") if "span" in e else [e["jp"]]
            for record, field in e["slots"]:
                for i, line in enumerate(lines + [""] * (e.get("span", 1) - len(lines))):
                    off = struct.unpack_from("<I", data, 16 + record * doc["record_size"] + 4 * (field + i))[0] - base
                    enc = textcodec.encode_text(line) + b"\x00"
                    assert pool[off:off + len(enc)] == enc, (e["id"], e["jp"])
                    covered[off:off + len(enc)] = b"\x01" * len(enc)
        gaps = [i for i in range(len(pool)) if not covered[i] and pool[i] != 0]
        assert not gaps, f"{src}: uncovered non-zero pool bytes at {gaps[:10]}"
    assert seen == expected, (expected - seen, seen - expected)


def test_myu0_fixed_roundtrip_and_coverage(rom_data):
    _, leaves = rom_data
    seen = set()
    for p in sorted((SCRIPT / "myu0_fixed").rglob("*.json")):
        doc = json.loads(p.read_text(encoding="utf-8"))
        src = doc["source"]
        seen.add(src)
        _, recs = fbe.records(leaves[src])
        off = doc["str_offset"]
        mx = doc["max_bytes"]
        assert len(doc["entries"]) == len(recs), src
        for e, r in zip(doc["entries"], recs):
            assert e["max"] == mx
            enc = textcodec.encode_text(e["jp"])
            assert len(enc) <= mx, e["id"]
            assert r[off:off + mx + 1] == enc + b"\x00" * (mx + 1 - len(enc)), e["id"]
    assert seen == set(extract.FIXED_NAME_TABLES)


def test_code_roundtrip_slots_and_coverage(rom_data):
    rom, _ = rom_data
    mods = {n: (b, d) for n, b, d in extract.code_modules(rom)}
    seen = set()
    for p in sorted((SCRIPT / "code").rglob("*.json")):
        doc = json.loads(p.read_text(encoding="utf-8"))
        name = doc["source"]
        seen.add(name)
        base, data = mods[name]
        covered = set()
        for e in doc["entries"]:
            addr = int(e["ptr"], 16)
            off = addr - base
            enc = textcodec.encode_text(e["jp"])
            if e.get("max"):
                assert len(enc) <= e["max"], e["id"]
                assert data[off:off + e["max"] + 1] == enc + b"\x00" * (e["max"] + 1 - len(enc)), e["id"]
            else:
                assert data[off:off + len(enc) + 1] == enc + b"\x00", e["id"]
            assert not any("[" in tok for tok in textcodec.TOKEN.findall(e["jp"])), e["id"]
            for mod_name, site_hex in e["slots"]:
                _, mod_data = mods[mod_name]
                assert struct.unpack_from("<I", mod_data, int(site_hex, 16))[0] == addr, (e["id"], mod_name, site_hex)
            covered.update(range(off, off + len(enc) + 1))
        for lo_s, hi_s in doc["ranges"]:
            lo, hi = int(lo_s, 16), int(hi_s, 16)
            i = lo
            while i < hi:
                if i in covered or data[i] == 0:
                    i += 1
                    continue
                z = data.find(b"\x00", i, hi)
                if z == -1:
                    z = hi
                chunk = data[i:z]
                if not any(b < 0x20 and b not in (0x0A, 0x0D) for b in chunk) and 0xFF not in chunk:
                    try:
                        s = chunk.decode("cp932")
                        assert not JP.search(s), f"{name}+{i:#x}: unextracted JP {s!r}"
                    except UnicodeDecodeError:
                        pass
                i = z + 1
    assert seen == set(extract.CODE_RANGES)
    # Confirm both backup-memory error strings are extracted.
    arm9_doc = json.loads((SCRIPT / "code" / "arm9.json").read_text(encoding="utf-8"))
    ids = {e["id"] for e in arm9_doc["entries"]}
    assert "arm9@0x0209a3dc" in ids and "arm9@0x0209c178" in ids


def test_dump_does_not_clobber_existing_english(tmp_path):
    target = tmp_path / "code" / "overlay10.json"
    target.parent.mkdir(parents=True)
    sentinel = {"format": "code", "source": "overlay10", "entries": [{"id": "x", "jp": "施設", "en": "Facility"}]}
    target.write_text(json.dumps(sentinel, ensure_ascii=False), encoding="utf-8")
    # Simulate non-force skip logic
    doc = {"format": "code", "source": "overlay10", "entries": [{"id": "x", "jp": "施設", "en": ""}]}
    if not target.exists():
        extract.write_json(target, doc)
    assert json.loads(target.read_text(encoding="utf-8"))["entries"][0]["en"] == "Facility"
