"""Text coverage: which translated strings the tours showed (the skill's textcover.py reads the result).

    python -X utf8 tools/qa_cover.py [RUNS ...] [--out work/qa/cover] [--missing]
    python -X utf8 "$(python tools/skill.py)/scripts/textcover.py" work/qa/cover work/qa/cover/strings.tsv \
        --waive docs/text_unshown.tsv

RUNS (default: work/qa/tour work/qa/menus) hold run folders with log.txt. The dialogue tour logs string numbers (ROW),
every other run the strings the text layer drew (DRAW, tools/debug/drawlog.lua): those are matched by their bytes, with
%s, %d and the inserted words of the control codes standing for anything. Writes OUT/strings.tsv (id, number in hex),
OUT/RUN/log.txt (TEXT lines) and OUT/missing.tsv (group, id, English of each string never shown); --missing counts those
by group."""
import argparse
import collections
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import insert  # noqa: E402

PACKS = {"event": "EventScriptPack.fbe/001/{:03d}~11/001", "chara": "CharaScriptPack.fbe/001/{:03d}~11/001",
         "shop": "ShopScriptPack.fbe/001/{:03d}~11/001"}
DRAW = re.compile(r"DRAW \S+ (\S+) \S+ \S+ (\S+) (\S+) (?:\S+ ){3}([0-9a-f]+)$", re.M)     # layer, x, y, text
LINES = 8
WILD = re.compile(rb"\xff[\x00\x01]\x04\x00|\xff\x01\x03\x00..|\xff\xff\x00\x00\x00|%-?\d*[sSdD]", re.S)
BREAK = b"\xff\x00\x00\x00"
NUMBER = re.compile(rb"[ \xb0-\xbc]*-?\d+$")                 # "Quality 35": the label and its number in one text
COLUMNS = re.compile(rb"[ \xb0-\xbc]{2,}")                  # a row with its columns in one text: name, blanks, "Free"
BLANKS = re.compile(rb"^[ \n\xb0-\xbc]+|[ \n\xb0-\xbc]+$")   # padding (tools/engine.py, PAD), a break added at the end
DIGIT = rb"(?:\d|\x82[\x4f-\x58])"                           # ASCII or full-width, which the font draws alike
# Pieces the game glues into one text without a blank between them: the text that proves each was drawn
BOARD = rb"Raid \d+ defense: went missing"                   # "%s%d%s%s", the missing-persons board
GLUED = {
    "overlay06@0x020ee908": BOARD, "overlay06@0x020eeb18": BOARD, "overlay06@0x020eeca4": BOARD,
    "arm9@0x0209b580": rb"[A-Za-z' ]+\+" + DIGIT + rb"$",    # "%s%s+%D": prefix, item and level
    "ResultPhase.fbe/036:23": rb"Got \w+ x" + DIGIT,         # "%s x%D"
    **{f"arm9@0x0209b0{at:x}": rb"[A-Za-z' ]+\+%d$" % n for n, at in enumerate(range(0x60, 0x81, 8), 1)},  # worn gear
}


def entries():
    """{id: (group, English as stored)} of every translated string the game can draw."""
    out = {}
    for document in insert.docs():
        for e in document["entries"]:
            if e.get("en") and e["status"] == "done":
                out[e["id"]] = e, insert.raw(insert.stored(e, e["en"]), e["id"])
    return out


def pattern(text):
    """The regex of a string with words inserted in it, or None for a plain one."""
    parts = WILD.split(text)
    if len(parts) == 1:
        return None
    if not any(re.search(rb"[A-Za-z\xbd-\xbf]{2}", p) for p in parts):    # 0xBD-0xBF: "'s Squad" in narrow letters
        return False                                       # nothing left to recognise it by
    return re.compile(b".*?".join(re.escape(p) for p in parts) + rb"\Z", re.S)


def spoken(folder, known, rows):
    """Ids shown by one run of the dialogue tour. An entry stands for all lines of its page."""
    pack, number = folder.name.rsplit("_", 1)
    leaf = PACKS[pack].format(int(number))
    return {rows[leaf, n] for n in map(int, re.findall(r"^ROW \S+ (\d+)", known, re.M)) if (leaf, n) in rows}


def blocks(log):
    """Every text drawn, and every run of up to LINES texts drawn one after the other in one column, joined: the item
    pages draw a description line by line."""
    drawn = [(layer, x, int(y), bytes.fromhex(t).replace(BREAK, b"\n")) for layer, x, y, t in DRAW.findall(log)]
    out = set()
    for i, (layer, x, y, text) in enumerate(drawn):
        out.add(text)
        for layer2, x2, y2, more in drawn[i + 1:i + LINES]:
            if (layer2, x2) != (layer, x) or not 8 <= y2 - y <= 20:
                break
            text, y = text + b"\n" + more, y2
            out.add(text)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="*", type=Path, default=[Path("work/qa/tour"), Path("work/qa/menus")])
    ap.add_argument("--out", type=Path, default=Path("work/qa/cover"))
    ap.add_argument("--missing", action="store_true")
    a = ap.parse_args()
    known = entries()
    rows, plain = {}, collections.defaultdict(set)
    wild = [(ident, re.compile(rule)) for ident, rule in GLUED.items()]
    for ident, (e, text) in known.items():
        leaf, _, n = ident.rpartition(":")
        for line in e.get("lines") or ([int(n)] if n.isdigit() else []):
            rows[leaf, line] = ident
        rule = pattern(text.replace(BREAK, b"\n"))
        if rule:
            wild.append((ident, rule))
        elif rule is None:
            plain[BLANKS.sub(b"", text.replace(BREAK, b"\n"))].add(ident)
    shown, drawn_by = {}, {}
    for run in a.runs:
        for log in sorted(run.glob("*/log.txt")):
            text, folder = log.read_text(encoding="utf-8", errors="replace"), log.parent
            if folder.name[0] == "_":
                continue
            got = spoken(folder, text, rows) if re.fullmatch(r"(event|chara|shop)_\d+", folder.name) else set()
            for line in blocks(text):
                if line not in drawn_by:
                    pieces = {line} | set(line.split(b"\n"))
                    pieces |= {c for p in pieces for c in COLUMNS.split(p) if c}
                    pieces |= {NUMBER.sub(b"", p) for p in pieces}
                    hits = set().union(*(plain.get(BLANKS.sub(b"", p), set()) for p in pieces))
                    drawn_by[line] = hits | {i for i, rule in wild if any(rule.match(p) for p in pieces)}
                got |= drawn_by[line]
            shown[f"{run.name}_{folder.name}"] = got
    numbers = {ident: i + 1 for i, ident in enumerate(known)}
    shutil.rmtree(a.out, ignore_errors=True)
    a.out.mkdir(parents=True)
    (a.out / "strings.tsv").write_text("".join(f"{i}\t{n:x}\n" for i, n in numbers.items()), encoding="utf-8",
                                       newline="\n")
    for name, got in shown.items():
        (a.out / name).mkdir()
        (a.out / name / "log.txt").write_text("".join(f"TEXT {n:x}\n" for n in sorted(numbers[i] for i in got)),
                                              encoding="ascii", newline="\n")
    seen = set().union(*shown.values()) if shown else set()
    missing = [i for i in known if i not in seen]
    (a.out / "missing.tsv").write_text("".join(
        f"{known[i][0]['box']}\t{i}\t{known[i][0]['en']}".replace("\n", " / ") + "\n" for i in missing),
        encoding="utf-8", newline="\n")
    if a.missing:
        total = collections.Counter(e["box"] for e, _ in known.values())
        for group, n in sorted(collections.Counter(known[i][0]["box"] for i in missing).items()):
            print(group, f"{n} of {total[group]}", sep="\t")
    print(f"qa_cover.py: {len(seen)} of {len(known)} strings shown in {len(shown)} runs")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
