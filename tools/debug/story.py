"""Read the script as a play: one `speaker: line` per message, scene by scene (Japanese, or English with --en).

    python -X utf8 tools/debug/story.py EventScriptPack [--en] [--from 0] [--to 290] [--sizes]
"""
import argparse
import json
import re
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "script"


def scenes(pack):
    """[(number, path, entries)] of a ymdh pack, by script number."""
    out = []
    for path in sorted((SCRIPT / "ymdh" / pack).glob("*.json")):
        number = re.findall(r"\d+", path.stem)
        entries = json.loads(path.read_text(encoding="utf-8"))["entries"]
        out.append((int(number[1]), path, entries))
    return sorted(out, key=lambda s: (s[0], s[1].name))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack")
    ap.add_argument("--en", action="store_true")
    ap.add_argument("--from", dest="first", type=int, default=0)
    ap.add_argument("--to", dest="last", type=int, default=9999)
    ap.add_argument("--sizes", action="store_true", help="only: number, file, entries, characters, speakers")
    a = ap.parse_args()
    for number, path, entries in scenes(a.pack):
        if not a.first <= number <= a.last:
            continue
        rows = [e for e in entries if e["status"] != "data" and e["jp"].strip()]
        if not rows:
            continue
        if a.sizes:
            who = dict.fromkeys(e.get("speaker", "") for e in rows if e.get("speaker"))
            print(number, path.stem, len(rows), sum(len(e["jp"]) for e in rows), " ".join(who), sep="\t")
            continue
        print(f"== {number} {path.stem}")
        for e in rows:
            if e["box"].endswith("_name"):
                continue
            text = (e["en"] if a.en else e["jp"]).replace("\n", " " if a.en else "").replace("{var:04}", "<HERO>")
            print(f"{e.get('speaker', '')}: {text}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
