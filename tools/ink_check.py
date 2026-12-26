"""Are the labels that belong in the middle of a plate there? The skill's inkbox.py over tools/debug/centred.tsv.

    python -X utf8 tools/ink_check.py [NAME ..]     needs the menu tour's shots (tools/menutour.py)

Dialogue choices are not in the list: the game writes them from a fixed x, in the original too. Exit 1 when a label is
off its middle, or a shot or its text is missing."""
import subprocess
import sys

from skill import SKILL
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIST = ROOT / "tools/debug/centred.tsv"


def main(names):
    bad = 0
    rows = [line.split("\t") for line in LIST.read_text(encoding="utf-8").splitlines() if line and line[0] != "#"]
    for what, shot, rect, ink, tol in rows:
        if names and what not in names:
            continue
        done = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/inkbox.py", str(ROOT / "work/qa" / shot), rect,
                               "--ink", ink, "--diff", "50", "--tol", tol], stdin=subprocess.DEVNULL, capture_output=True,
                              encoding="utf-8")
        if done.returncode:
            bad += 1
        if done.returncode or names:
            print(f"{what} ({shot}): {' '.join((done.stdout + done.stderr).split())[-200:]}")
    print(f"ink_check: {len(rows)} labels, {bad} off their middle")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
