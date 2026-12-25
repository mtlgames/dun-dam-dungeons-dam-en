# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- SKILL.md §Step 0: `doctor.py` fails while the instructions file has no `- Release:` line and while `tools/hooks/pre-commit` is not committed, so the first setup commit comes before the check can pass; write the Release line at setup, marked as not written yet.
