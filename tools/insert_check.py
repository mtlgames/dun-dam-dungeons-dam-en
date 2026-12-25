"""insert_check.py: phase 7's check (insert, fit, check).

Builds (redrawn graphics go in through the build), then: the build writes nothing outside the allowed places
(tools/romcheck.py), the tests and the text lint pass (tools/check.py), the width gate passes (boxes.py over
docs/boxes.tsv), the build boots (emu.py --smoke), and every line of docs/polish.md is ticked."""
import subprocess
import sys
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
STEPS = [
    ("build", ["tools/build.py"]),
    ("romcheck", ["tools/romcheck.py"]),
    ("check", ["tools/check.py"]),
    ("boxes", ["tools/box_check.py", "--text-only"]),
    ("smoke", [f"{SCRIPTS}/emu.py", "build/dun-dam_en.nds", "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt",
               "--smoke"]),
]


def main():
    failed = []
    for name, command in STEPS:
        # stdin: see tools/setup_check.py
        r = subprocess.run(PY + command, cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        lines = (r.stdout + r.stderr).strip().splitlines()
        print(f"{name}: {'ok' if not r.returncode else 'FAILED'} - {lines[-1] if lines else ''}")
        if r.returncode:
            failed.append(name)
            print("\n".join(lines[-20:]))
            if name == "build":
                break
    polish = (ROOT / "docs/polish.md").read_text(encoding="utf-8")
    if "- [ ]" in polish:
        failed.append("polish")
        print("polish: docs/polish.md has unticked lines")
    print(f"insert_check: {len(failed)} steps failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
