"""Phase 6 gate: everything is translated, reviewed and redrawn. Exit 1 with a list of what is missing.

    python -X utf8 tools/translate_check.py

- `batches.py lint`: every entry has English (or a reason in script/keep_jp.txt) that passes the text checks;
- every batch in work/tl has a complete review report (work/review), and each Critical or Important finding was dealt with: the
  line has changed since that review, or docs/polish.md names the reason it hasn't;
- every story chapter, as script/ has it now, was read and passed by the reviewer (tools/review.py passed()), has a current
  verdict and no unticked line in docs/polish.md (`qa_gate.py check`);
- every "To redraw" row of docs/re/graphics.md has its cells in gfx/texts.tsv and gfx/en, and tests/test_gfx.py passes.
"""
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import batches
import gfx_en
import pictures
import review
from skill import SKILL

ROOT = review.ROOT


def run(*command):
    """(exit code, output) of a script."""
    # stdin=DEVNULL: a harness may start this with an invalid stdin handle, which Popen fails to duplicate (WinError 6)
    done = subprocess.run([sys.executable, "-X", "utf8", *command], cwd=ROOT, encoding="utf-8", stdin=subprocess.DEVNULL,
                          capture_output=True)
    return done.returncode, (done.stdout + done.stderr).strip()


def reviews():
    """Batches without a full report, and serious findings nobody dealt with."""
    out, now = [], batches.index()
    polish = (ROOT / "docs/polish.md").read_text(encoding="utf-8")
    listed = sorted(p.stem for p in batches.TL.glob("b[0-9]*.tsv") if "." not in p.stem)
    if not listed:
        return ["no batches in work/tl"]
    for name in listed:
        path, hashes = review.REVIEW / f"{name}.md", review.REVIEW / f"{name}.txt.hashes"
        want = len(batches.read_tsv(batches.TL / f"{name}.tsv"))
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        told = re.search(r"READ: (\d+)", text)
        if "ASSESSMENT:" not in text or not told or int(told[1]) < want:
            out.append(f"{name}: review report missing or not over all {want} entries")
            continue
        seen = dict(r[:2] for r in batches.read_tsv(hashes))
        for severity, ident, problem, _ in review.findings(name):
            if severity != "MINOR" and ident in seen and f"- [x] {ident} " not in polish \
                    and batches.digest(now[ident]["en"]) == seen[ident]:
                out.append(f"{name}: {severity} {ident} still open: {problem[:80]}")
    return out


def chapters():
    """Chapters whose text, as script/ has it now, was not passed by the reviewer (a verdict alone could be self-made)."""
    with tempfile.TemporaryDirectory() as tmp:
        code, text = run("tools/batches.py", "chapters", "--out", tmp)
        if code:
            return [f"chapters: {text[-300:]}"]
        out = []
        for fresh in sorted(Path(tmp).glob("*.txt")):
            kept = review.STORY / "chapters" / fresh.name
            if not kept.exists() or kept.read_bytes() != fresh.read_bytes():
                out.append(f"{fresh.stem}: changed since `batches.py chapters`")
            elif why := review.passed(fresh.stem):
                out.append(f"{fresh.stem}: {why}")
    return out if out or list(review.STORY.glob("chapters/*.txt")) else ["no story chapters"]


def graphics():
    """Survey rows whose cells have no English image."""
    survey = (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8").split("## To redraw")[1].split("\n## ")[0]
    have = {(key, int(cell)) for key, cell, *_ in gfx_en.rows()}
    out = []
    rows = re.findall(r"^\| (G\d+) \| `([\w./~]+)`(?: :(\d+)-:(\d+))?", survey, re.M)
    for ident, leaf, first, last in rows:
        if leaf.startswith(pictures.FILE):      # whole pictures, no sprite cells: gfx/pictures.tsv, tests/test_pictures.py
            drawn = {int(r[0]) for r in batches.tsv(ROOT / "gfx/pictures.tsv")}
            out += [f"{ident} {pictures.FILE}/{n} has no image" for n in sorted(drawn ^ set(pictures.patches()))]
            continue
        cells = range(int(first or 0), int(last or 0) + 1)
        done = [c for c in cells if (leaf, c) in have]
        empty = [c for c in cells if c not in done and gfx_en.originals(leaf)[c].getbbox()]
        out += [f"{ident} {leaf}:{c} is not redrawn" for c in empty]
        out += [f"{ident} {leaf}:{c} has no image" for c in done if not gfx_en.png(leaf, c).exists()]
    return out if rows else ["no survey rows in docs/re/graphics.md"]


def main():
    gate = str(SKILL) + "/scripts/qa_gate.py"
    with ThreadPoolExecutor(5) as pool:
        lint = pool.submit(run, "tools/batches.py", "lint")
        story = pool.submit(run, gate, "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts",
                            "--polish", "docs/polish.md")
        tests = pool.submit(run, "-m", "pytest", "-q", "tests/test_gfx.py", "tests/test_pictures.py")
        bad = reviews() + chapters() + graphics()
        for name, job in (("lint", lint), ("story pass", story), ("graphics test", tests)):
            code, text = job.result()
            if code:
                bad.append(f"{name}: {text[-600:]}")
    print("\n".join(bad))
    print(f"translation: {len(bad)} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
