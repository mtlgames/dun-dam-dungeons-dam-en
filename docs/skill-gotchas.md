# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- emulator-qa.md §Debug tool: `scene_states.py` can't pass `--debugger` to `emu.py`, which DeSmuME exec hooks need (the JIT misses calls); a repo wrapper that patches `scene_states.emu_run` works. The warp template's `warped` must start true for an empty SCENE or `--sav-flag` checks never pass.
- emulator-qa.md §DeSmuME: a `--var` named `KEYS` collides with the Lua driver's local `KEYS` table (the user script is appended to the driver).
- graphics.md §Survey: ffmpeg decodes Mobiclip `.mods` but its filters reject the ycgco colour space; prefix `setparams=colorspace=bt709` (and `-reinit_filter 0`) to make contact sheets of movies.
- SKILL.md §Step 0: `doctor.py` fails while the instructions file has no `- Release:` line and while `tools/hooks/pre-commit` is not committed, so the first setup commit comes before the check can pass; write the Release line at setup, marked as not written yet.
- platform-nds.md §Text: a control code read with `ldrh` works only while all text is two bytes per character; after an odd count of one-byte letters the read is unaligned and the game jumps to a garbage address. Look at the expander before the first ASCII build.
- platform-nds.md §Names: a name buffer of 8 two-byte letters can lack room for its end mark; store typed full-width letters as ASCII and convert in the "name in use" check too, or that check stops matching.
- pipeline.md §Marker: a marker as wide as the Japanese shows the id, but not where a panel's art ends; a second build with one long ruler per string does. Leave the dialogue scripts out of it: long rulers there slow the warps until they time out.
- pipeline.md §Marker: numbers the game writes over blanks sit at fixed byte offsets of the string, so a shorter English line gets digits inside its words. Grep the blanks before translating.
- pipeline.md §Width gate: one table often feeds two boxes (skill name / effect, button / map label), so a per-group limit is too coarse; keep per-string limits beside `boxes.tsv`.
- emulator-qa.md §DeSmuME: when another job takes all cores, headless tours run into their frame timeouts; raising the priority of this repo's own emulator processes fixed it.
- emulator-qa.md §DeSmuME: savestates carry the old text, so a changed string needs a cold-boot warp, and heap addresses in the scene list move with the size of the English text.
