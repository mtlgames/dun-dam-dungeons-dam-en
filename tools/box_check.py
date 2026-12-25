"""Phase 5 check: the marker ROM builds and boots, and every text group has a measured box with a shot.

    python -X utf8 tools/box_check.py             build the marker ROM, smoke it, then the width gate
    python -X utf8 tools/box_check.py --text-only the width gate alone

The gate is the skill's boxes.py over work/boxes_text.tsv (written here from script/) and docs/boxes.tsv. All groups are
"px" there: `batches.py check` holds each English line to docs/boxes.tsv and docs/box_limits.tsv in pixels. The shots
are made by tools/debug/measure.py --shots and are not in git (work/qa/shots/boxes)."""
import argparse
import subprocess
import sys

import batches
import insert
from skill import SKILL

ROOT = insert.ROOT
MARKER = ROOT / "build/marker.nds"
TEXT = ROOT / "work/boxes_text.tsv"
KINDS = ("todo", "done")


def one_line(s):
    return batches.TOKEN.sub("", batches.BREAKS.sub(r"\\n", s)).replace("\n", "\\n").replace("\t", " ")


def export():
    """Writes TEXT; returns the ids whose limit is missing or not a positive size."""
    rows, bad = [], []
    for d in insert.docs():
        for e in d["entries"]:
            if e["status"] not in KINDS:
                continue
            rows.append("\t".join((e["id"], e["box"], one_line(e["jp"]), one_line(e["en"]))))
            try:
                if min(batches.limit(e)) < 1:
                    bad.append(e["id"])
            except KeyError:
                bad.append(e["id"])
    TEXT.parent.mkdir(exist_ok=True)
    TEXT.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(rows)} strings -> {TEXT.relative_to(ROOT).as_posix()}")
    return bad


def run(*cmd):
    return subprocess.run([sys.executable, "-X", "utf8", *map(str, cmd)], cwd=ROOT,
                          stdin=subprocess.DEVNULL).returncode  # stdin: see tools/setup_check.py


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--text-only", action="store_true")
    a = ap.parse_args()
    if not a.text_only:
        if run("tools/build.py", "--marker", "--out", MARKER):
            return 1
        if run(f"{SKILL}/scripts/emu.py", MARKER, "--out", "work/qa/smoke_marker", "--route", "tools/routes/boot.txt",
               "--smoke"):
            return 1
    bad = export()
    if bad:
        print(f"{len(bad)} strings without a box limit: {' '.join(bad[:10])}")
        return 1
    return run(f"{SKILL}/scripts/boxes.py", TEXT, "docs/boxes.tsv")


if __name__ == "__main__":
    sys.exit(main())
