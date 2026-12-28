"""Put English text from script/*.json into the ROM's files, ARM9 and overlays (docs/re/insert.md).

`apply(rom, texts)` takes {entry id: text} and rewrites
- YMDH string tables and MYU0 string pools whole (tables and files may grow);
- fixed-width name fields and struct titles in place (their byte limit is an error);
- code strings in place when they fit their slot, else in a resident ARM9 autoload block at the old arena start, with
  every pointer slot rewritten."""
import json
import struct
from pathlib import Path

import fbe
import textcodec

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"

ARENA_LO_AT = 0x02006FBC        # literal: end of the largest overlay, where the main heap starts
ARENA_LO = 0x020F1CA0
MODULE_PARAMS = 0x02000BA0      # autoload list start, end, data start, ...
BLOCK_ALIGN = 32
BREAK_CODE = ("ymdh_db_", "ymdh_result_")  # boxes whose strings break lines with the code {var:00}, not a line each

# Names the name-entry screen puts in its letter cells: two bytes a letter, so the build writes them as full-width
# letters, which the English font draws with the ASCII shapes and widths. The finished name is stored as ASCII
# (tools/engine.py), so the names it is checked against (myu0_name_entry_008) stay ASCII.
NAME_BOXES = {"myu0_name_entry_007"}
# the hero's default name (three copies; the name screen looks its letters up on the keyboard pages, so any other form
# leaves the field blank and the screen can't be left) and the records of the eleven party members with their own names
NAME_IDS = {"arm9@0x0209a4b8", "overlay06@0x020f0540", "overlay06@0x020f1608"} | {f"DataBase.fbe/013:{i}" for i in range(83, 94)}
NAME_LENGTH = 8
# A choice is copied (overlay 6, 0x020cb530) to +0x14 of a 0x34-byte record. A longer one runs over the pointer at the start
# of the next record: DeSmuME plays on, a console stops (event 150 in v1.0). tools/batches.py checks it.
CHOICE_BYTES = 0x34 - 0x14 - 1
# The daily report's building rows: the game writes a label ("Damage" or "Repair", ResultPhase 036) over the start of this
# template, then three digits at byte 6 (tools/engine.py, REPORT_DIGITS): two more blanks keep the "%" behind them.
REPORT_TEMPLATE = "ResultPhase.fbe/021@0x4d7"
# "100%" would touch the label, so each label ends in a 2 px blank and saves its byte with a two-letter glyph.
REPORT_LABELS = {"ResultPhase.fbe/036:1": ("Damage", "Damﾃeｲ"), "ResultPhase.fbe/036:2": ("Repair", "Repaﾂｲ"),
                 "ResultPhase.fbe/021@0x4e1": ("Intact", "Intaﾁｲ")}
# "%s's Squad" goes into 16-byte buffers, with a name of up to 10 bytes (tools/engine.py, NAME_BYTES): the suffix is
# written with the ligatures of tools/font_en.py, 4 bytes. Their 3 px blank also keeps "Meralda's Squad" in the 80 px
# party panel; names of 8 wide letters still run over.
SQUAD_NAME = "arm9@0x0209a4c0"
SQUAD_SUFFIX = ("'s Squad", "ｽｾｿd")
# Several panels draw a string as a printf format: "10% of" came out as "100f" ("% o"). The Japanese has a full-width
# sign there, so a "%" the original does not have as a code is stored as the look-alike glyph of tools/font_en.py.
PERCENT = "ﾀ"
# The daily report copies this spacer (a full-width space) in front of a number and writes the digits behind its two
# bytes, so its English space takes a 0 px blank along (tools/font_en.py, BLANKS).
SPACER = "ResultPhase.fbe/036:31"
FULL_WIDTH = {c: c + 0xFEE0 for c in range(0x21, 0x7F)} | {0x20: 0x3000}


class InsertError(Exception):
    pass


def is_name(entry):
    return entry["box"] in NAME_BOXES or entry["id"] in NAME_IDS


def stored(entry, text):
    """The text as the game stores it."""
    if entry["id"] == REPORT_TEMPLATE:
        text = text.replace("%", "  %")
    if entry["id"] == SQUAD_NAME:
        text = text.replace(*SQUAD_SUFFIX)
    if entry["id"] in REPORT_LABELS:
        text = text.replace(*REPORT_LABELS[entry["id"]])
    if entry["id"] == SPACER:
        text += "ｰ"
    if "%" not in entry["jp"]:
        text = text.replace("%", PERCENT)
    if entry["box"].startswith(BREAK_CODE):
        text = text.replace("\n", "{var:00}")
    if not is_name(entry):
        return text
    if len(text) > NAME_LENGTH:
        raise InsertError(f"{entry['id']}: a name holds {NAME_LENGTH} letters: {text!r}")
    return text.translate(FULL_WIDTH)


def docs(root=SCRIPT):
    """Every script document, in a fixed order."""
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(root.rglob("*.json"))]


def english(documents, lang="en"):
    """{id: text} of every translated entry."""
    return {e["id"]: e[lang] for d in documents for e in d["entries"] if e.get(lang) and e["status"] != "data"}


def raw(text, ident):
    try:
        return textcodec.encode_text(text)
    except (UnicodeEncodeError, ValueError) as e:
        raise InsertError(f"{ident}: {e}") from e


def _pad(buf, n):
    buf.extend(bytes(-len(buf) % n))


# --- data files ---

def ymdh(data, items):
    """A YMDH table from its strings (bytes without terminator); each is zero-padded to 16, like the original."""
    out = bytearray(data[:16])
    out += bytes(4 * len(items))
    _pad(out, 16)
    for i, s in enumerate(items):
        struct.pack_into("<I", out, 16 + 4 * i, len(out))
        out += s + b"\0"
        _pad(out, 16)
    return bytes(out)


def split_page(s, lines):
    """A box page back to its line strings: the script adds each with a line break, so an unused string is empty and
    the last one takes any further lines."""
    if not lines:
        return [s]
    parts = s.split(b"\n", len(lines) - 1)
    return parts + [b""] * (len(lines) - len(parts))


def pool(data, doc, items):
    """A MYU0 table with its string pool from [(entry, bytes)]: record by record, each different string once, like the
    original."""
    base = doc["record_size"] * doc["record_count"]
    out, cells, at = bytearray(data[:16 + base]) + bytes.fromhex(doc["pool_prefix_hex"]), {}, {}
    for e, s in items:
        for record, field in e["slots"]:
            if "span" not in e:
                cells[record, field] = s
                continue
            lines = s.split(b"\n")
            if len(lines) > e["span"]:
                raise InsertError(f"{e['id']}: {len(lines)} lines, the page holds {e['span']}")
            for i, line in enumerate(lines + [b""] * (e["span"] - len(lines))):
                cells[record, field + i] = line
    for (record, field), s in sorted(cells.items()):
        if s not in at:
            at[s] = len(out) - 16
            out += s + b"\0"
        struct.pack_into("<I", out, 16 + record * doc["record_size"] + 4 * field, at[s])
    return bytes(out)


def fixed(data, doc, texts):
    out, size, limit = bytearray(data), doc["record_size"], doc["max_bytes"]
    for e in doc["entries"]:
        if e["id"] in texts:
            s = raw(texts[e["id"]], e["id"])
            if len(s) > limit:
                raise InsertError(f"{e['id']}: {len(s)} bytes, the field holds {limit}: {texts[e['id']]!r}")
            at = 16 + e["ptr"] * size + doc["str_offset"]
            out[at:at + limit + 1] = s.ljust(limit + 1, b"\0")
    return bytes(out)


def leaf(data, doc, texts):
    """The rebuilt leaf of a data document."""
    if doc["format"] == "myu0_fixed":
        return fixed(data, doc, texts)
    strings = [raw(texts.get(e["id"], e["jp"]), e["id"]) for e in doc["entries"]]
    if doc["format"] == "ymdh":
        return ymdh(data, [part for e, s in zip(doc["entries"], strings) for part in split_page(s, e.get("lines"))])
    return pool(data, doc, list(zip(doc["entries"], strings)))


def rebuild(name, data, new):
    """File `name` with the leaves in `new` ({path: function of the old leaf}) replaced; untouched parts keep their bytes."""
    if not any(p == name or p.startswith((name + "/", name + "~")) for p in new):
        return data
    try:
        plain, kind = fbe.decompress(data)
    except ValueError:
        plain, kind = data, None
    if kind is not None:
        name += f"~{kind:02x}"
    if plain[:4] == fbe.FBE_MAGIC:
        align, items = fbe.unpack_fbe(plain)
        plain = fbe.pack_fbe([rebuild(f"{name}/{i:03d}", item, new) for i, item in enumerate(items)], align)
    elif name in new:
        plain = new.pop(name)(plain)
    return plain if kind is None else fbe.compress(plain, kind)


# --- code strings ---

class Block:
    """Strings for the resident block, each once."""

    def __init__(self, base):
        self.base, self.data, self.at = base, bytearray(), {}

    def add(self, s):
        if s not in self.at:
            self.at[s] = self.base + len(self.data)
            self.data += s + b"\0"
            _pad(self.data, 4)
        return self.at[s]


def code(documents, texts, modules, block):
    """Edit `modules` ({name: (ram base, bytearray)}) for the code documents."""
    original = {n: bytes(d) for n, (_, d) in modules.items()}
    for doc in documents:
        name = doc["source"]
        base, data = modules[name]
        starts = sorted(int(e["ptr"], 16) for e in doc["entries"])
        for e in doc["entries"]:
            if e["id"] not in texts:
                continue
            s, at = raw(texts[e["id"]], e["id"]), int(e["ptr"], 16)
            old = len(textcodec.encode_text(e["jp"]))
            room = e["max"] + 1 if e["max"] else (at + old + 4 & ~3) - at
            shared = any(at < other <= at + old for other in starts)
            if len(s) < room and not shared:
                data[at - base:at - base + room] = s.ljust(room, b"\0")
                continue
            if e["max"]:
                raise InsertError(f"{e['id']}: {len(s)} bytes, the field holds {e['max']}")
            new = block.add(s)
            for module, site in e["slots"]:
                site = int(site, 16)
                if struct.unpack_from("<I", original[module], site)[0] != at:
                    raise InsertError(f"{e['id']}: slot {module}+{site:#x} does not point at the string")
                struct.pack_into("<I", modules[module][1], site, new)
            if not shared:
                data[at - base:at - base + old] = bytes(old)


def add_autoload(arm9, base, block):
    """ARM9 with one more autoload block at ARENA_LO, the arena start moved behind it."""
    if not block:
        return arm9
    block = bytes(block) + bytes(-len(block) % BLOCK_ALIGN)
    params = MODULE_PARAMS - base
    start, end = struct.unpack_from("<II", arm9, params)
    if end != base + len(arm9):
        raise InsertError("the autoload list is not at the end of ARM9")
    if struct.unpack_from("<I", arm9, ARENA_LO_AT - base)[0] != ARENA_LO:
        raise InsertError("the arena-lo literal is not where it was")
    listing = arm9[start - base:end - base] + struct.pack("<III", ARENA_LO, len(block), 0)
    out = bytearray(arm9[:start - base] + block)
    at = base + len(out)
    out += listing
    struct.pack_into("<II", out, params, at, at + len(listing))
    struct.pack_into("<I", out, ARENA_LO_AT - base, ARENA_LO + len(block))
    return bytes(out)


def apply(rom, texts, documents, resident=b""):
    """Write `texts` into the ndspy ROM. `resident` (tools/engine.py) lies at the start of the resident block, before
    the strings. Returns the size of that block."""
    known = {e["id"] for d in documents for e in d["entries"]}
    if set(texts) - known:
        raise InsertError(f"unknown ids: {sorted(set(texts) - known)[:5]}")
    texts = texts | {e["id"]: stored(e, texts[e["id"]]) for d in documents for e in d["entries"] if e["id"] in texts}
    touched = [d for d in documents if any(e["id"] in texts for e in d["entries"])]
    new = {d["source"]: (lambda data, d=d: leaf(data, d, texts)) for d in touched if d["format"] != "code"}
    if new:
        for i, name in enumerate(rom.filenames.files):
            if not name.endswith((".mods", ".sdat", ".NFTR")):
                k = rom.filenames.firstID + i
                rom.files[k] = rebuild(name, rom.files[k], new)
        if new:
            raise InsertError(f"no such leaves: {sorted(new)[:5]}")

    overlays = rom.loadArm9Overlays()
    modules = {"arm9": (rom.arm9RamAddress, bytearray(rom.arm9))}
    for k, o in overlays.items():
        modules[f"overlay{k:02d}"] = (o.ramAddress, bytearray(o.data))
    block = Block(ARENA_LO)
    block.data += resident
    _pad(block.data, 4)
    code([d for d in touched if d["format"] == "code"], texts, modules, block)
    for k, o in overlays.items():
        data = bytes(modules[f"overlay{k:02d}"][1])
        if data != bytes(o.data):
            rom.files[o.fileID] = data
    rom.arm9 = add_autoload(bytes(modules["arm9"][1]), rom.arm9RamAddress, block.data)
    return len(block.data)
