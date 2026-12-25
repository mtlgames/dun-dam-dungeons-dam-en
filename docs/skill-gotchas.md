# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- emulator-qa.md §Debug tool: `scene_states.py` can't pass `--debugger` to `emu.py`, which DeSmuME exec hooks need (the JIT misses calls); a repo wrapper that patches `scene_states.emu_run` works. The warp template's `warped` must start true for an empty SCENE or `--sav-flag` checks never pass.
- emulator-qa.md §DeSmuME: a `--var` named `KEYS` collides with the Lua driver's local `KEYS` table (the user script is appended to the driver).
- graphics.md §Survey: ffmpeg decodes Mobiclip `.mods` but its filters reject the ycgco colour space; prefix `setparams=colorspace=bt709` (and `-reinit_filter 0`) to make contact sheets of movies.
- SKILL.md §Step 0: `doctor.py` fails while the instructions file has no `- Release:` line and while `tools/hooks/pre-commit` is not committed, so the first setup commit comes before the check can pass; write the Release line at setup, marked as not written yet.
