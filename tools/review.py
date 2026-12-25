"""Independent translation review through the project's review agent (docs/decisions.md D7), several at a time.

    python -X utf8 tools/review.py batch b027 b028 ..      work/review/bNNN.md, from the batches' pairs files
    python -X utf8 tools/review.py story [01_first_nights ..]   work/qa/story/reports/<chapter>.md (default: chapters
                                                           without a current verdict)
    python -X utf8 tools/review.py fixes NAME .. [ID=REASON ..] [--force]   takes over all findings of a report through
                                                           work/tl/fix_NAME.tsv and `batches.py fix`, but notes the
                                                           waived ones in docs/polish.md; --force: also over lines
                                                           edited since the review

The agent can't read files, so brief, voice guide, synopsis, glossary and text all go into the prompt.
"""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
AGENT = "antigravity:gemini-4-neon-high"
REVIEW, STORY = ROOT / "work/review", ROOT / "work/qa/story"
SCRIPTS = Path(SKILL) / "scripts"
WORKERS = 4


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def ask(name, brief, body, out):
    prompt = "\n\n".join(f"<<<<< {title} >>>>>\n{text}" for title, text in (
        ("BRIEF", read(brief)), ("VOICE GUIDE", read("docs/style-reference.md")), ("SYNOPSIS", read("docs/synopsis.md")),
        ("GLOSSARY", read("glossary.md")), ("TEXT TO REVIEW", body),
        ("REMINDER", "Reply only with the report in the format of the brief. Do not use tools.")))
    out.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(2):  # one retry: an empty or cut answer has no ASSESSMENT line
        subprocess.run([sys.executable, "-X", "utf8", str(SCRIPTS / "review_agent.py"), AGENT, "--out", str(out)],
                       input=prompt, encoding="utf-8", cwd=ROOT, capture_output=True, timeout=1500)
        text = out.read_text(encoding="utf-8") if out.exists() else ""
        if "ASSESSMENT:" in text:
            count = {s: len(re.findall(rf"^\W*{s} \|\|", text, re.M)) for s in ("CRITICAL", "IMPORTANT", "MINOR")}
            expected = re.search(r"## END - (\d+) entries", body)[1]
            told = re.search(r"READ: (\d+)", text)
            return f"{name}: {count} read {told[1] if told else '?'} of {expected}: {text[text.index('ASSESSMENT:'):].strip()[:200]}"
    return f"{name}: NO REPORT"


def batch(name):
    pairs = REVIEW / f"{name}.txt"
    subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "pairs", name, "--out", f"work/review/{name}.txt"],
                   cwd=ROOT, check=True, capture_output=True)
    return ask(name, "docs/reviewer-brief.md", pairs.read_text(encoding="utf-8"), REVIEW / f"{name}.md")


def chapter(name):
    body = (STORY / "chapters" / f"{name}.txt").read_text(encoding="utf-8")
    return ask(name, "docs/story-reviewer-brief.md", body, STORY / "reports" / f"{name}.md")


def findings(name):
    """[(severity, id, problem, English)] of a report."""
    path = next(p for p in (REVIEW / f"{name}.md", STORY / "reports" / f"{name}.md") if p.exists())
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        # list markers only in front: a line of English may end in "--"
        cells = [c.strip().strip("`") for c in line.lstrip(" -*`").rstrip(" *`").split("||")]
        if len(cells) == 4 and cells[0] in ("CRITICAL", "IMPORTANT", "MINOR"):
            rows.append(tuple(cells))
    return rows


def fixes(name, waived, more=()):
    rows = findings(name)
    own = ROOT / "work/tl/own.tsv"   # id<TAB>English to take instead of the reviewer's, where that doesn't fit the box
    mine = dict(line.split("\t", 1) for line in own.read_text(encoding="utf-8").splitlines()) if own.exists() else {}
    taken = {r[1]: mine.get(r[1], r[3]) for r in rows if r[1] not in waived}
    (ROOT / f"work/tl/fix_{name}.tsv").write_text("".join(f"{k}\t{en}\n" for k, en in taken.items()), encoding="utf-8", newline="\n")
    polish = ROOT / "docs/polish.md"
    known = polish.read_text(encoding="utf-8") if polish.exists() else "# Review findings not taken over, with the reason\n\n"
    new = [f"- [x] {r[1]} - {r[2]} -> {r[3]} (waived: {waived[r[1]]})\n" for r in rows if r[1] in waived]
    polish.write_text(known + "".join(line for line in new if line not in known), encoding="utf-8", newline="\n")
    done = subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "fix", f"work/tl/fix_{name}.tsv", *more], cwd=ROOT,
                          encoding="utf-8", capture_output=True)
    print(f"{name}: {len(taken)} fixes, {len(new)} waived;", " ".join(done.stdout.split("\n", 1)[1 if not done.returncode else 0:])
          .strip() or done.stderr[-300:])


def main(argv):
    if len(argv) < 2 and argv[:1] != ["story"] or argv[0] not in ("batch", "story", "fixes"):
        sys.exit(__doc__)
    names = argv[1:] or sorted(p.stem for p in (STORY / "chapters").glob("*.txt"))
    if argv[0] == "fixes":
        waived = dict(a.split("=", 1) for a in names if "=" in a)
        more = ("--since", "none") if "--force" in names else ()
        for name in names:
            if "=" not in name and name != "--force":
                fixes(name, waived, more)
        return
    with ThreadPoolExecutor(WORKERS) as pool:
        for line in pool.map(batch if argv[0] == "batch" else chapter, names):
            print(line, flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
