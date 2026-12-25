"""Japanese and English of a stretch of one script file, to judge a review finding in context.

    python -X utf8 tools/debug/lines.py 108:44-60 036:14-46        event scripts by number
    python -X utf8 tools/debug/lines.py CharaScriptPack.fbe/001/267~11/001:3-9
"""
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import batches  # noqa: E402


def main(args):
    index = batches.index()
    for arg in args:
        name, first, last = re.fullmatch(r"(.+):(\d+)(?:-(\d+))?", arg).groups()
        name = f"EventScriptPack.fbe/001/{name}~11/001" if re.fullmatch(r"\d{3}", name) else name
        for n in range(int(first), int(last or first) + 1):
            e = index.get(f"{name}:{n}")
            if e:
                print(f"{arg.split(':')[0][-24:]}:{n}", e["jp"].replace("\n", "/"), (e.get("en") or "-").replace("\n", " "), sep=" | ")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
