# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- graphics.md §Survey: ffmpeg decodes Mobiclip `.mods` but its filters reject the ycgco colour space; prefix `setparams=colorspace=bt709` (and `-reinit_filter 0`) to make contact sheets of movies.
- SKILL.md §Step 0: `doctor.py` fails while the instructions file has no `- Release:` line and while `tools/hooks/pre-commit` is not committed, so the first setup commit comes before the check can pass; write the Release line at setup, marked as not written yet.
