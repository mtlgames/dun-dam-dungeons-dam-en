"""Independent translation review through the project's review agent (docs/decisions.md D7), several at a time.

    python -X utf8 tools/review.py batch b027 b028 ..      work/review/bNNN.md, from the batches' pairs files
    python -X utf8 tools/review.py story [01_first_nights ..]   work/qa/story/reports/<chapter>.md (default: chapters
                                                           without a current verdict)
    python -X utf8 tools/review.py verdict [CHAPTER ..]     work/qa/story/verdicts/ from the reports (default: all); a report
                                                           counts only for the text it was written about
    python -X utf8 tools/review.py fixes NAME .. [ID=REASON ..] [--force]   takes over all findings of a report through
                                                           work/tl/fix_NAME.tsv and `batches.py fix`, but notes the
                                                           waived ones in docs/polish.md; --force: also over lines
                                                           edited since the review

The agent can't read files, so brief, voice guide, synopsis, glossary and text all go into the prompt.
"""
import hashlib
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
        if end := re.search(r"^(ASSESSMENT:|### Assessment)", text, re.M):
            count = {s: len(re.findall(rf"^\W*{s} \|\|", text, re.M)) for s in ("CRITICAL", "IMPORTANT", "MINOR")}
            expected = re.search(r"## END - (\d+) entries", body)[1]
            told = re.search(r"READ: (\d+)", text)
            return f"{name}: {count} read {told[1] if told else '?'} of {expected}: {' '.join(text[end.start():].split())[:200]}"
    return f"{name}: NO REPORT"


def ruled(body=None):
    """The lines of docs/polish.md with a reason (about entries of `body`): [(id, line)]."""
    path = ROOT / "docs/polish.md"
    rows = re.findall(r"^- \[x\] ((\S+) .*)$", path.read_text(encoding="utf-8") if path.exists() else "", re.M)
    return [(i, line) for line, i in rows if body is None or f">> {i} " in body]


def batch(name):
    pairs = REVIEW / f"{name}.txt"
    subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "pairs", name, "--out", f"work/review/{name}.txt"],
                   cwd=ROOT, check=True, capture_output=True)
    return ask(name, "docs/reviewer-brief.md", pairs.read_text(encoding="utf-8"), REVIEW / f"{name}.md")


def sha1(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def chapter(name):
    body = (STORY / "chapters" / f"{name}.txt").read_text(encoding="utf-8")
    settled = "\n".join(line for _, line in ruled(body)) or "(none)"
    seen = STORY / "reports" / f"{name}.sha1"  # the text this report is about
    seen.unlink(missing_ok=True)
    said = ask(name, "docs/story-reviewer-brief.md", f"{body}\n\n<<<<< ALREADY RULED ON >>>>>\n{settled}",
               STORY / "reports" / f"{name}.md")
    if "NO REPORT" not in said:
        seen.write_text(sha1(body), encoding="utf-8")
    return said


def passed(name):
    """None when the chapter as it stands has a complete report that passes it, else what is missing."""
    body = (STORY / "chapters" / f"{name}.txt").read_text(encoding="utf-8")
    report, seen = STORY / "reports" / f"{name}.md", STORY / "reports" / f"{name}.sha1"
    if not report.exists() or not seen.exists() or seen.read_text(encoding="utf-8") != sha1(body):
        return "no review of the text as it stands"
    text = report.read_text(encoding="utf-8")
    told, want = re.search(r"READ: (\d+)", text), int(re.search(r"## END - (\d+) entries", body)[1])
    if not told or int(told[1]) < want:
        return f"the reviewer did not read all {want} entries"
    known = {i for i, _ in ruled()}
    if serious := [r[1] for r in findings(name) if r[0] != "MINOR" and r[1] not in known]:
        return f"open findings: {' '.join(serious)}"
    if not re.search(r"^### Assessment\s+[\W_]*ok\b", text, re.M | re.I):
        return "the reviewer did not pass it"
    if minor := [r[1] for r in findings(name) if r[1] not in known]:
        return f"MINOR findings neither applied nor ruled on: {' '.join(minor)}"
    return None


def verdict(name):
    if why := passed(name):
        return f"{name}: no verdict, {why}"
    done = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPTS / "qa_gate.py"), "verdict",
                           str(STORY / "reports" / f"{name}.md"), str(STORY / "verdicts" / f"{name}.tsv")],
                          cwd=ROOT, encoding="utf-8", capture_output=True, stdin=subprocess.DEVNULL)
    if not done.returncode:     # the gate dates a verdict by its content: a second plain "ok" would count as the old one
        with (STORY / "verdicts" / f"{name}.tsv").open("a", encoding="utf-8", newline="\n") as f:
            f.write(f"# text {(STORY / 'reports' / f'{name}.sha1').read_text(encoding='utf-8')}\n")
    return (done.stdout + done.stderr).strip()


def findings(name):
    """[(severity, id, problem, English)] of a report."""
    path = next(p for p in (REVIEW / f"{name}.md", STORY / "reports" / f"{name}.md") if p.exists())
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        # list markers only in front: a line of English may end in "--"
        cells = line.lstrip(" -*`").split("||")
        if len(cells) == 4 and cells[0].strip() in ("CRITICAL", "IMPORTANT", "MINOR"):
            rows.append((*(c.strip().strip("`") for c in cells[:3]), english(cells[3])))
    return rows


def english(cell):
    """The English of a finding without Markdown around it. One blank at its end is text (", " between names); two are a
    Markdown line break."""
    text = cell.removeprefix(" ")
    bare = re.fullmatch(r"\s*(\*{0,2}`)(.*)(`\*{0,2})\s*", text)
    if bare:
        return bare[2]
    text = text.lstrip().rstrip("*`") if text.strip() else ""
    return text if re.search(r"\S $", text) else text.rstrip()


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
    if len(argv) < 2 and argv[:1] not in (["story"], ["verdict"]) or argv[0] not in ("batch", "story", "verdict", "fixes"):
        sys.exit(__doc__)
    names = argv[1:] or sorted(p.stem for p in (STORY / "chapters").glob("*.txt"))
    if argv[0] == "verdict":
        print(*map(verdict, names), sep="\n")
        return
    if argv == ["story"]:
        names = [n for n in names if passed(n)]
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
