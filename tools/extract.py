"""Phase 4 extractor: dump all text sources of Dun-Dam: Dungeons & Dam to script/*.json.

    python -X utf8 tools/extract.py [--rom ROM] [--out script] [--lang en] [--force]

Sources (docs/re/text.md):
- YMDH string tables: 771 tables, 24,471 strings.
- MYU0 offset string pools: 45 tables with JP (including NameEntryData keyboards and ResultPhase UI tables).
- MYU0 fixed-width name tables: 14 DataBase.fbe tables (widths verified from record layouts).
- Code C strings: pointed non-ASCII strings in arm9 and overlays 5, 6, 10, 12 (including kanji-only labels and
  duplicate save/backup-memory messages), plus the 9-entry 20-byte-stride struct title table in overlay05.

Dump never clobbers existing files unless --force is passed. Every entry's `jp` roundtrips byte-identically
back to the original ROM bytes via `tools/textcodec.py`.
"""
import argparse
import collections
import json
import re
import struct
import sys
from pathlib import Path

import ndspy.rom

import ai33
import check_rom
import fbe
import textcodec

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ROM = ROOT / "rom" / "Dun-Dam - Dungeons & Dam.nds"
DEFAULT_OUT = ROOT / "script"

JP = re.compile(r"[ぁ-ゖァ-ヺ一-鿿々]")
FW_PUNCT = re.compile(r"[！-／：-＠［-｀｛-～、-。・「」『』【】〈〉《》〔〕…―→←↑↓]")
OBJ_META = re.compile(r"^(?:\d+:)?\d+(?:,\d+)*,OBJ$")
ENDING_CMD = re.compile(r"^%DEFAULT ")

# Fixed-width MYU0 name tables in DataBase.fbe: leaf path -> (offset, max_bytes_excl_nul).
# Verified by scanning every record in DataBase.fbe for NUL-terminated names and the first subsequent data byte.
# Note: 002 and 033 have data starting at offset 21 with byte 20 always 0x00, so max_bytes is conservatively 20.
FIXED_NAME_TABLES = {
    "DataBase.fbe/000": (0, 31),   # rec=48, first data at 32
    "DataBase.fbe/002": (0, 20),   # rec=28, first data at 21 (byte 20 always 0)
    "DataBase.fbe/003": (0, 31),   # rec=48, first data at 32
    "DataBase.fbe/008": (0, 15),   # rec=44, first data at 16
    "DataBase.fbe/010": (0, 31),   # rec=48, first data at 32
    "DataBase.fbe/011": (0, 31),   # rec=48, first data at 32
    "DataBase.fbe/012": (0, 23),   # rec=36, first data at 24
    "DataBase.fbe/013": (0, 31),   # rec=52, first data at 32
    "DataBase.fbe/017": (0, 15),   # rec=28, first data at 16
    "DataBase.fbe/029": (0, 31),   # rec=48, first data at 32
    "DataBase.fbe/030": (0, 31),   # rec=44, first data at 32
    "DataBase.fbe/031": (0, 31),   # rec=32, entire record is name
    "DataBase.fbe/032": (0, 31),   # rec=60, first data at 32
    "DataBase.fbe/033": (0, 20),   # rec=28, first data at 21 (byte 20 always 0)
}

# Verified rodata string ranges inside ARM9 and overlays (excluding the NitroSDK SJIS/Unicode table at arm9 0x8df80..0x99800
# and code/pointer tables that can accidentally match cp932).
CODE_RANGES = {
    "arm9": [(0x99E00, 0x9C250)],
    "overlay05": [(0x0F090, 0x0F340)],
    "overlay06": [(0x3FB00, 0x42E80)],
    "overlay10": [(0x30900, 0x30E00)],
    "overlay12": [(0x0E100, 0x0EFC0)],
}

# Bytes that decode as text by accident, by entry id: never written. Reason beside each.
NOT_TEXT = {
    # an animation object the loop at 0x0206de88 reads fields from; replacing it removed every sprite and box frame
    "arm9@0x0209c02c": "data object, not text",
}

# Files no code loads, so the game never shows their text (docs/re/text.md, Unused text): status "data", never written.
UNUSED = {
    **{f"DataBase.fbe/{n:03}": "earlier draft of the ExplanationData texts, no loader" for n in (34, *range(39, 44), 48, 49, 50)},
    **{f"TuriTest.fbe/{n:03}": "fishing test archive, its name is in no code" for n in (37, 38, 39)},
}

# Fixed-stride (0x14 = 20B) struct table in overlay05: u16 id, char title[14], u32 func_ptr.
# Entry 8 (0x0f098) has title at 0x0f09a, which is also pointed directly as 0x020bde5a.
OV05_STRUCT_TABLE = (0x0EFF8, 0x14, 9, 2, 13)  # (start_off, stride, count, str_off, max_bytes_excl_nul)


def _slug(leaf_path: str) -> str:
    """Convert a leaf path like 'EventScriptPack.fbe/001/002~11/001' to (top_stem, filename_stem)."""
    top, _, rest = leaf_path.partition("/")
    stem = top.split(".")[0]
    if not rest:
        return stem, "root"
    return stem, rest.replace("/", "_")


def _status_for(jp: str, source: str, extra: str = "") -> str:
    plain = textcodec.TOKEN.sub("", jp)
    if source in UNUSED or not plain.strip(" 　\n\r"):
        return "data"
    if source == "Ending.fbe/003":
        if ENDING_CMD.match(plain):
            return "data"
        if not JP.search(plain):
            return "keep"
    if source.startswith("ResultPhase.fbe/") and OBJ_META.match(plain):
        return "data"
    if source == "DataBase.fbe/009" and extra == "f0":
        return "data"
    if plain == "NONE":
        return "data"
    if JP.search(plain) or FW_PUNCT.search(plain):
        return "todo"
    return "keep"


def _ymdh_box(source: str) -> str:
    top = source.split("/")[0]
    if top == "EventScriptPack.fbe":
        return "ymdh_event"
    if top == "CharaScriptPack.fbe":
        return "ymdh_chara"
    if top == "ShopScriptPack.fbe":
        return "ymdh_shop"
    if top == "Ending.fbe":
        return "ymdh_ending"
    if top == "NPhaseDgnGrpRes.fbe":
        return "ymdh_night_dgn"
    if top == "DataBase.fbe":
        return f"ymdh_db_{source.split('/')[-1]}"
    if top == "ResultPhase.fbe":
        return f"ymdh_result_{source.split('/')[-1]}"
    return f"ymdh_{top.split('.')[0]}"


def _myu0_pool_fields(data: bytes):
    """Return sorted list of u32 field indices in a MYU0 table that point into its string pool."""
    size, recs = fbe.records(data)
    if not recs or size % 4:
        return []
    base = size * len(recs)
    pool_len = len(data) - 16 - base
    if pool_len <= 0:
        return []
    end = len(data) - 16
    fields = []
    for fi in range(size // 4):
        vals = [struct.unpack_from("<I", r, fi * 4)[0] for r in recs]
        in_range = [v for v in vals if base <= v < end]
        if not in_range:
            continue
        # Require majority of records to point into the pool and >=90% to land on a string start
        # (either start of pool or immediately after a NUL byte). This excludes accidental numeric hits
        # like DataBase.fbe/015 field 3 and DataBase.fbe/028 field 8.
        at_start = sum(1 for v in in_range if v == base or data[16 + v - 1] == 0)
        if len(in_range) >= max(1, len(recs) // 2) and at_start >= len(in_range) * 0.9:
            fields.append(fi)
    return fields


def _myu0_pool_box(source: str, field_indices) -> str:
    top, _, rest = source.partition("/")
    stem = top.split(".")[0]
    if source == "DataBase.fbe/009":
        if field_indices == [0]:
            return "myu0_db_009_code"
        return "myu0_db_009_desc"
    if top == "ExplanationData.fbe":
        return f"myu0_expl_{rest}"
    if top == "NameEntryData.fbec~11":
        return f"myu0_name_entry_{rest}"
    if top == "ResultPhase.fbe":
        return f"myu0_result_{rest}"
    if top == "CharaScriptPack.fbe":
        return "myu0_chara_000"
    if top == "EventScriptPack.fbe":
        return "myu0_event_000"
    if top == "TuriTest.fbe":
        return f"myu0_turitest_{rest}"
    return f"myu0_{stem}_{rest.replace('/', '_')}"


def code_modules(rom):
    yield "arm9", rom.arm9RamAddress, bytes(rom.arm9)
    for k, o in sorted(rom.loadArm9Overlays().items()):
        yield f"overlay{k:02d}", o.ramAddress, bytes(o.data)


def extract_ymdh(path: str, data: bytes, lang: str, script: bytes | None = None) -> dict:
    """`script`: the AI33 leaf that shows these strings; it tells names, lines, narration and choices apart, and gives
    a line its speaker. The strings one box shows together are one entry, joined with a line break: `lines` lists them."""
    entries = []
    box = _ymdh_box(path)
    texts = [textcodec.decode_bytes(textcodec.strip_nul(raw)) for raw in fbe.strings(data)]
    roles, pages = ai33.roles(script, len(texts)) if script else ({}, [])
    first = {p[0]: p for p in pages if "\n" not in "".join(texts[i] for i in p)}
    rest = {i for p in first.values() for i in p[1:]}
    for idx, jp in enumerate(texts):
        if idx in rest:
            continue
        role, speaker = roles.get(idx, (None, None))
        if idx in first:
            jp = "\n".join(texts[i] for i in first[idx])
        entry = {
            "id": f"{path}:{idx}",
            "ptr": idx,
            "jp": jp,
            lang: "",
            "max": 0,
            "box": f"{box}_{role}" if role else box,
            "status": _status_for(jp, path),
        }
        if speaker is not None:
            entry["speaker"] = texts[speaker]
        if idx in first:
            entry["lines"] = first[idx]
        entries.append(entry)
    return {
        "format": "ymdh",
        "source": path,
        "entries": entries,
    }


# Help texts stored one line per record field: (first field, lines) of each page.
def line_fields(path: str):
    if path.startswith("ExplanationData.fbe/"):
        return ((0, 2), (2, 4))     # the short help, then the detail page
    if path == "DataBase.fbe/009":
        return ((9, 5),)            # the monster record
    return ()


def pages_of(path: str, fields: list, count: int):
    """[(record, first field, lines)] of every multi-line page in a table."""
    groups = line_fields(path)
    assert all(f + i in fields for f, span in groups for i in range(span)), path
    return [(r, f, span) for r in range(count) for f, span in groups]


def _page_entries(path, paged, cells, lang):
    """One entry per different page: its lines joined, `span` fields from each slot on."""
    by_text = {}
    for r, f, span in paged:
        by_text.setdefault((tuple(cells[r, f + i] for i in range(span)), f, span), []).append([r, f])
    out = []
    for (lines, f, span), slots in by_text.items():
        jp = "\n".join(lines).rstrip("\n")
        out.append({
            "id": f"{path}:{slots[0][0]}.{f}",
            "ptr": slots[0][0],
            "slots": slots,
            "span": span,
            "jp": jp,
            lang: "",
            "max": 0,
            "box": _myu0_pool_box(path, [f]) + ("_detail" if f == 2 else ""),
            "status": _status_for(jp, path),
        })
    return out


def extract_myu0_pool(path: str, data: bytes, fields: list, lang: str) -> dict | None:
    size, recs = fbe.records(data)
    base = size * len(recs)
    end = len(data) - 16
    refs = collections.defaultdict(list)
    for ri, r in enumerate(recs):
        for fi in fields:
            w = struct.unpack_from("<I", r, fi * 4)[0]
            if base <= w < end:
                refs[w].append([ri, fi])
    entries = []
    has_jp = any(JP.search(textcodec.decode_bytes(textcodec.strip_nul(data[16 + w:]))) for w in refs)
    paged = pages_of(path, fields, len(recs))
    if paged:
        cells = {tuple(c): textcodec.decode_bytes(textcodec.strip_nul(data[16 + w:])) for w, cs in refs.items()
                 for c in cs}
        entries += _page_entries(path, paged, cells, lang)
        in_page = {(r, f + i) for r, f, span in paged for i in range(span)}
        refs = {w: [c for c in cs if tuple(c) not in in_page] for w, cs in refs.items()}
    for w in sorted(refs):
        if not refs[w]:
            continue
        raw = textcodec.strip_nul(data[16 + w:])
        jp = textcodec.decode_bytes(raw)
        slot_fields = sorted({fi for _, fi in refs[w]})
        extra = "f0" if (path == "DataBase.fbe/009" and slot_fields == [0]) else ""
        entries.append({
            "id": f"{path}@0x{w:x}",
            "ptr": f"0x{w:x}",
            "slots": refs[w],
            "jp": jp,
            lang: "",
            "max": 0,
            "box": _myu0_pool_box(path, slot_fields),
            "status": _status_for(jp, path, extra),
        })
    if not has_jp:
        return None
    # Before the first string: alignment padding with uninitialised bytes of the original tool.
    first_w = min(w for r in recs for fi in fields if base <= (w := struct.unpack_from("<I", r, fi * 4)[0]) < end)
    return {
        "format": "myu0_pool",
        "source": path,
        "record_size": size,
        "record_count": len(recs),
        "fields": fields,
        "pool_prefix_hex": data[16 + base:16 + first_w].hex(),
        "entries": entries,
    }


def extract_myu0_fixed(path: str, data: bytes, str_off: int, max_bytes: int, lang: str) -> dict:
    size, recs = fbe.records(data)
    box = f"myu0_fixed_db_{path.split('/')[-1]}"
    entries = []
    for ri, r in enumerate(recs):
        field = r[str_off:str_off + max_bytes + 1]
        z = field.find(b"\x00")
        assert z != -1 and z <= max_bytes, f"{path}[{ri}]: unterminated name in {max_bytes + 1} bytes"
        assert not any(field[z:]), f"{path}[{ri}]: non-zero byte after NUL inside name field"
        raw = bytes(field[:z])
        jp = textcodec.decode_bytes(raw)
        entries.append({
            "id": f"{path}:{ri}",
            "ptr": ri,
            "jp": jp,
            lang: "",
            "max": max_bytes,
            "box": box,
            "status": _status_for(jp, path),
        })
    return {
        "format": "myu0_fixed",
        "source": path,
        "record_size": size,
        "record_count": len(recs),
        "str_offset": str_off,
        "max_bytes": max_bytes,
        "entries": entries,
    }


def collect_code_pointers(rom, target_name: str):
    """Map RAM address -> sorted list of [module, '0xoff'] pointer sites that can legally target `target_name`.

    Overlays 0..12 all share RAM base 0x020aedc0 and cannot be mapped simultaneously, so an overlay's strings
    can only be pointed from arm9 or itself (and arm9's strings from arm9 or any overlay).
    """
    ptrs = collections.defaultdict(list)
    for name, base, data in code_modules(rom):
        if target_name != "arm9" and name not in ("arm9", target_name):
            continue
        for i in range(0, len(data) - 3, 4):
            w = struct.unpack_from("<I", data, i)[0]
            if 0x02000000 <= w < 0x02100000:
                ptrs[w].append([name, f"0x{i:x}"])
    return ptrs


def extract_code_module(name: str, base: int, data: bytes, all_ptrs: dict, lang: str) -> dict:
    entries = []
    seen_jp = {}
    ranges = CODE_RANGES[name]
    box = f"code_{name}"
    if name == "overlay05":
        start, stride, count, str_off, max_bytes = OV05_STRUCT_TABLE
        for idx in range(count):
            off = start + idx * stride + str_off
            field = data[off:off + max_bytes + 1]
            z = field.find(b"\x00")
            assert z != -1 and z <= max_bytes, f"overlay05 struct[{idx}] unterminated"
            assert not any(field[z:]), f"overlay05 struct[{idx}] trailing non-zero"
            jp = textcodec.decode_bytes(bytes(field[:z]))
            addr = base + off
            entry = {
                "id": f"{name}@0x{addr:08x}",
                "ptr": f"0x{addr:08x}",
                "slots": all_ptrs.get(addr, []),
                "jp": jp,
                lang: "",
                "max": max_bytes,
                "box": "code_overlay05_struct",
                "status": _status_for(jp, name),
                "notes": f"struct {idx} of overlay05 table at 0x{base + start:08x} (stride 0x{stride:x}, +{str_off})",
            }
            entries.append(entry)
            seen_jp.setdefault(jp, entry["id"])

    seen_addrs = {e["ptr"] for e in entries}
    for lo, hi in ranges:
        for addr in sorted(all_ptrs):
            if not (base + lo <= addr < base + hi):
                continue
            ptr_hex = f"0x{addr:08x}"
            if ptr_hex in seen_addrs:
                continue
            off = addr - base
            z = data.find(b"\x00", off, min(len(data), off + 512))
            if z == -1 or z == off:
                continue
            raw = data[off:z]
            if any(b < 0x20 and b not in (0x0A, 0x0D) for b in raw):
                continue
            if 0xFF in raw:
                # 0xFF is mapped to PUA by Python cp932; reject binary sentinels like 0xFFFFFFFF.
                continue
            if len(raw) == 1 and 0xA1 <= raw[0] <= 0xDF:
                # Single byte in 0xA1..0xDF is almost always an integer constant (e.g. 0xa7, 0xb4).
                continue
            try:
                raw.decode("cp932")
            except UnicodeDecodeError:
                continue
            if not any(b >= 0x80 for b in raw):
                continue
            jp = textcodec.decode_bytes(raw)
            entry = {
                "id": f"{name}@{ptr_hex}",
                "ptr": ptr_hex,
                "slots": all_ptrs[addr],
                "jp": jp,
                lang: "",
                "max": 0,
                "box": box,
                "status": _status_for(jp, name),
            }
            if entry["id"] in NOT_TEXT:
                entry["status"], entry["notes"] = "data", NOT_TEXT[entry["id"]]
            elif jp in seen_jp and JP.search(jp):
                entry["notes"] = f"same JP as {seen_jp[jp]}"
            else:
                seen_jp.setdefault(jp, entry["id"])
            entries.append(entry)
            seen_addrs.add(ptr_hex)
    return {
        "format": "code",
        "source": name,
        "ram_base": f"0x{base:08x}",
        "ranges": [[f"0x{lo:x}", f"0x{hi:x}"] for lo, hi in ranges],
        "entries": entries,
    }


def extract_all(rom, lang: str = "en") -> list[tuple[Path, dict]]:
    """Return [(relative_path_under_out, doc_dict)] for every text source in `rom`."""
    outputs = []
    script = None   # an AI33 script stands right before its string table
    for path, data in fbe.rom_leaves(rom):
        if path == "arm9" or path.startswith("overlay"):
            continue
        before, script = script, data if data[:4] == b"AI33" else None
        if data[:4] == b"YMDH":
            stem, name = _slug(path)
            outputs.append((Path("ymdh") / stem / f"{name}.json", extract_ymdh(path, data, lang, before)))
        elif data[:4] == b"MYU0":
            if path in FIXED_NAME_TABLES:
                str_off, max_bytes = FIXED_NAME_TABLES[path]
                stem, name = _slug(path)
                outputs.append((Path("myu0_fixed") / stem / f"{name}.json",
                                extract_myu0_fixed(path, data, str_off, max_bytes, lang)))
            else:
                fields = _myu0_pool_fields(data)
                if fields:
                    doc = extract_myu0_pool(path, data, fields, lang)
                    if doc is not None:
                        stem, name = _slug(path)
                        outputs.append((Path("myu0_pool") / stem / f"{name}.json", doc))

    for name, base, data in code_modules(rom):
        if name in CODE_RANGES:
            all_ptrs = collect_code_pointers(rom, name)
            outputs.append((Path("code") / f"{name}.json", extract_code_module(name, base, data, all_ptrs, lang)))
    return outputs


def write_json(path: Path, doc: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", type=Path, default=DEFAULT_ROM)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--lang", default="en")
    ap.add_argument("--force", action="store_true", help="overwrite existing script JSON files")
    a = ap.parse_args()

    if a.rom.resolve() == DEFAULT_ROM.resolve():
        check_rom.check()

    rom = ndspy.rom.NintendoDSRom.fromFile(a.rom)
    outputs = extract_all(rom, lang=a.lang)
    written = skipped = 0
    counts = collections.Counter()
    todo = collections.Counter()
    for rel, doc in outputs:
        target = a.out / rel
        fmt = doc["format"]
        counts[f"{fmt}_files"] += 1
        counts[f"{fmt}_entries"] += len(doc["entries"])
        todo[fmt] += sum(1 for e in doc["entries"] if e["status"] == "todo")
        if target.exists() and not a.force:
            skipped += 1
            continue
        write_json(target, doc)
        written += 1

    keep_file = a.out / "keep_jp.txt"
    if not keep_file.exists():
        keep_file.parent.mkdir(parents=True, exist_ok=True)
        keep_file.write_text("# id reason\n", encoding="utf-8", newline="\n")

    print(f"extracted {len(outputs)} files ({written} written, {skipped} skipped existing)")
    for fmt in ("ymdh", "myu0_pool", "myu0_fixed", "code"):
        print(f"  {fmt:11s}: {counts[fmt + '_files']:3d} files, {counts[fmt + '_entries']:5d} entries ({todo[fmt]} todo)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
