"""qa_check.py: phase 8's check (QA in the emulator).

    python -X utf8 tools/qa_check.py

- the build boots (emu.py --smoke) and is the build the tours ran on (work/qa/manifest.tsv.build);
- every string was seen in a tour or has a reason in docs/text_unshown.tsv (tools/qa_cover.py, textcover.py);
- no label is cut by a wipe (tools/cut_labels.py) or a small buffer (tools/runon.py), centred labels are centred (tools/ink_check.py);
- every redrawn sprite was seen in English in a cold-boot shot (tools/gfx_seen.py);
- every contact sheet (dialogue, menus, stress menus, graphics) has a passing verdict of the read-only reviewer
  (qa_gate.py check) and docs/polish.md is ticked.
The tours are in work/ (gitignored), so this runs only on the machine that made them; docs/qa.md says how."""
import hashlib
import subprocess
import sys
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "build/dun-dam_en.nds"
PY = [sys.executable, "-X", "utf8"]
STEPS = [
    ("smoke", [f"{SCRIPTS}/emu.py", "build/dun-dam_en.nds", "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt",
               "--smoke"]),
    ("dialogue tour", ["tools/tour.py"]),       # both skip what already ran on this build
    ("menu tour", ["tools/menutour.py"]),
    ("text logs",["tools/qa_cover.py"]),
    ("text coverage", [f"{SCRIPTS}/textcover.py", "work/qa/cover", "work/qa/cover/strings.tsv", "--waive",
                       "docs/text_unshown.tsv"]),
    ("cut labels", ["tools/cut_labels.py"]),
    ("whole names", ["tools/runon.py"]),
    ("centred labels", ["tools/ink_check.py"]),
    ("graphics", ["tools/gfx_seen.py"]),
    ("visual review", [f"{SCRIPTS}/qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts", "--polish",
                       "docs/polish.md"]),
]


def toured():
    """What is wrong with the tours' build stamp, or None."""
    stamp = ROOT / "work/qa/manifest.tsv.build"
    if not ROM.exists() or not stamp.exists():
        return "no build, or no tour of it"
    digest = hashlib.sha1(ROM.read_bytes()).hexdigest()
    return None if digest in stamp.read_text(encoding="utf-8") else "the tours ran on another build"


def main():
    failed = []
    if why := toured():
        failed.append("build")
        print(f"build: FAILED - {why}")
    for name, command in STEPS:
        # stdin: see tools/setup_check.py
        r = subprocess.run(PY + command, cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        lines = (r.stdout + r.stderr).strip().splitlines()
        print(f"{name}: {'ok' if not r.returncode else 'FAILED'} - {lines[-1] if lines else ''}", flush=True)
        if r.returncode:
            failed.append(name)
            print("\n".join(lines[-20:]))
    print(f"qa_check: {len(failed)} steps failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
