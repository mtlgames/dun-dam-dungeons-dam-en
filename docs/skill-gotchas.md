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
- graphics.md §Survey: an NDS sprite set with transfer data (offset at +0x24 of the RECN) shows only cell 0 in a plain sweep; its other cells need the per-cell tile offset.
- graphics.md §Survey: sweep every archive and look at the sheets; a bar in a sub-archive nobody listed stayed Japanese until a cold-boot shot of each menu showed it. Shoot the menus at the end of phase 6, not first in phase 8.
- translation.md §Review: `batches.py fix --since` skips lines whose English only got re-wrapped by a merge; hash the words, not the line breaks.
- translation.md §Glossary: a term inside a longer one (squad in "Formation") fails lint in merged lines; check longer terms first and take their text out before the shorter ones.
- pipeline.md §Marker: marker numbers depend on which entries are translatable, so turning a `keep` entry into `done` shifts every later number and the box limits read from the draw logs go to the wrong strings.
- emulator-qa.md §Debug tool: a warp that presses A a fixed number of times stops short on the translated build, where text takes longer to type out; make the count depend on the ROM.
- graphics.md §Edit and re-import: 4bpp cells can stack objects of two palette rows; compare and test the lettering objects on their own (or index them +16), since a flattened cell hides leftover Japanese pixels that share the plate's index.
- translation.md §Review: a blank at the end of a suggested fix (", " between names) is lost by `.strip()` in a report parser and by the file-write tool at a line's end; check such rows with `cat -A` or repr.
- translation.md §Story pass: a verdict file can be written by hand after the fixes; keep the hash of the text each report was written about and let the phase check compare it with the chapter as it stands.
- pipeline.md §Width gate: lists can pad a name to a byte count with two-byte blanks (strcpy-and-fill, or an inline loop); after a one-byte name of odd length the last blank is cut in half and drawn as stray signs. Search for references to the full-width space and pad by pixels instead.
- emulator-qa.md §Debug tool: a savestate holds the old ARM9 code, so after an engine patch regenerate the state before exploring from it.
- pipeline.md §Checks: a "%" the English adds to a string that goes through the game's printf eats the letter behind it ("50% of" drew garbage); store a look-alike glyph under another code.
- pipeline.md §Width gate: screens wipe a line with a rectangle sized for the original text, so a longer English line leaves its end on the next page, or the wipe cuts the label beside it. Log the fills and compare them with the drawn widths (this repo's `tools/cut_labels.py`).
- graphics.md §Survey: tutorials can show screenshots of the original game stored as whole background pictures; a sprite sweep misses them. Render every background archive too.
- pipeline.md §Extract: short pieces ("Next", "last seen here") are glued by the code around a number or a name; find the format string and translate the pieces as one sentence.
- pipeline.md §Extract: digits marked "keep" (skill levels "１".."５") are glued behind an English name without a space; they need an entry too.
- emulator-qa.md §Stress saves: use the level the list really writes ("+N" only up to +5 there), or the widest case never shows.
- emulator-qa.md §Text coverage: a hook that swaps table rows must start after the screen has filtered its list, or the list comes up empty.
- emulator-qa.md §Debug tool: a dialogue tour that hosts every script in one scene never draws the pictures of the real scene; run tutorials in their own scenes as well.
- platform-nds.md §Engine patching: keystone encodes an out-of-range `adr` silently wrong; use a literal (`ldr r7, widths_at`) once the block grows.
- pipeline.md §Extract: a string of one full-width space can be a two-byte spacer the code writes digits behind; an English " " shorter by a byte swallowed the number. Compare the item list with the original after any change to a blank string.
- graphics.md §Survey: prove sprites no scene shows by hooking the animation setter (hand out sequence after sequence), or by a test ROM with the set in the archive slot of one that is shown.
- platform-nds.md: moving where a window's lines start also moves every wipe computed from the same field (name plate, page); compare the DRAW and CLEAR logs of both ROMs after such a patch, the screenshots of the next frame look fine.
- emulator-qa.md: names copied into small stack buffers lose their end or run into the next string only on the screens that copy them; scan the draw log for "starts like a known name but isn't one" (this repo's `tools/runon.py`).
- emulator-qa.md: a wider hyphen or percent glyph changes line widths everywhere; rerun the text lint right after any font edit.
- platform-nds.md §Real hardware: DeSmuME reads zeros through a null pointer, a console (and melonDS with the JIT off) stops
  with a data abort. Emptied strings are the usual source: a string getter that returns the length or 0 gives 0 for "".
  Hook ARM9 accesses to 0-0xffffff during the tours (this repo's `tools/debug/nullread.lua`), skipping 0x18-0x37 (ARM7
  BIOS), and play the opening in melonDS before a release (`tools/debug/melon.py`).
- pipeline.md §Width gate: a line that fits in pixels can still be too long in bytes for the record the game copies it to
  (choices: 32 bytes); narrow English letters pass the width gate at 33. Find the strcpy target's size per text group.
- assets/release.py: a harness that re-runs the phase check needs `--force` (the version's files exist after the first
  run) and `stdin=subprocess.DEVNULL` in every subprocess call, hooks/guard_bash.py's page_shots included.
- references/translation.md §Review: a different review agent on an already passed game reopens many findings; budget
  several rounds, and after the chapter passes, rule the rest as waived so its text stops changing.
