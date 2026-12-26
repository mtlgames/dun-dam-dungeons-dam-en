"""Names cut short or run into the text behind them, in the menu tour's logs (tools/menutour.py).

    python -X utf8 tools/runon.py

The game copies names from its data tables into small buffers. A name longer than the Japanese one can lose its end there
or run into the next string ("Heavy Clod of DiMonster Hide"); tests on the texts alone don't see it. This looks at every
line the game drew: where a table's name (12 letters or more) starts, one whole name must follow. Exit code 1: one didn't."""
import collections
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KEY = 12        # letters that tell a name


def names():
    """(first letters -> the whole names of the data tables that start so, every line of the script)."""
    out, lines = collections.defaultdict(set), set()
    for path in ROOT.glob("script/**/*.json"):
        for entry in json.loads(path.read_text(encoding="utf-8"))["entries"]:
            text = entry["en"] or ""
            lines.update(text.split("\n"))
            if path.parent.name == "DataBase" and len(text) >= KEY and re.fullmatch(r"[A-Za-z' +\-]+", text):
                out[text[:KEY]].add(text)
    return out, lines


def broken(text, whole):
    """The start of a name in `text` that isn't followed by the whole name, or None."""
    for key, full in whole.items():
        at = text.find(key)
        if at >= 0 and not any(text.startswith(name, at) for name in full):
            return key
    return None


def main():
    (whole, lines), found, routes = names(), collections.defaultdict(set), 0
    for log in sorted((ROOT / "work/qa/menus").glob("[!_]*/log.txt")):
        routes += 1
        for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.startswith("DRAW"):
                continue
            try:
                text = bytes.fromhex(line.split(" ")[-1]).decode("cp932", "replace")
            except ValueError:
                continue
            if text not in lines and broken(text, whole):       # a sentence may start like a name
                found[text].add(log.parent.name)
    for text, where in sorted(found.items()):
        print(f"{text!r} in {', '.join(sorted(where)[:3])}")
    print(f"runon: {sum(map(len, whole.values()))} names, {routes} routes, {len(found)} broken")
    return 1 if found or not routes else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
