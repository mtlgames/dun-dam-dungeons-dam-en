"""Japanese left in the build: run the extractor on the built ROM and list every string still holding kana or kanji.

    python -X utf8 tools/jp_check.py [ROM]

Exempt: entries the script marks as data (never shown), ids of script/keep_jp.txt (reason beside each). Exit 1 when
anything else is found. Sees the extractor's list only; drawn graphics are tools/gfx_seen.py's."""
import sys
from pathlib import Path

import ndspy.rom

import extract
import insert

ROOT = Path(__file__).resolve().parents[1]
# the katakana and hiragana pages of the name keyboard, kept behind the Latin one (D14)
KANA_PAGES = ("NameEntryData.fbec~11/005@", "NameEntryData.fbec~11/006@")


def left(rom):
    documents = insert.docs()
    kept = {line.split()[0] for line in (ROOT / "script" / "keep_jp.txt").read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.startswith("#")}
    kept |= {e["id"] for d in documents for e in d["entries"] if e["status"] == "data"}
    return [(e["id"], e["jp"]) for _, d in extract.extract_all(rom) for e in d["entries"]
            if e["status"] != "data" and e["id"] not in kept
            and not e["id"].startswith(KANA_PAGES) and extract.JP.search(e["jp"])]


def main(argv):
    path = Path(argv[0]) if argv else ROOT / "build" / "dun-dam_en.nds"
    found = left(ndspy.rom.NintendoDSRom.fromFile(path))
    for ident, text in found[:60]:
        print(f"{ident}\t{text!r}")
    print(f"jp_check: {len(found)} strings still Japanese")
    return 1 if found else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
