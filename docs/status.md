# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate is next (phases 0-5 done, 2026-12-26). Last build: marker ROM `build/marker.nds`, smoke ok.
- **Done:** repo wired; recon in `docs/re/`; debug tool `tools/debug/` (warps to every scene, string viewer `view.py`,
  save editor `save.py`, `explore.py` for keys and touches from a state); identity build; extraction to `script/`
  (835 files, 17,053 strings to translate); insertion, engine patches, English font, marker ROM and all text boxes
  measured (`docs/re/insert.md`).
- **How phase 5 was proven:** `python -X utf8 tools/box_check.py` (marker ROM builds and boots, 82 groups with box and
  shot). Torture line with all printable ASCII: `work/qa/shots/torture.png`. The marker ROM drew no Japanese but the
  name keyboards in about 440 tours.
- **Not seen in their own box:** `code_overlay12` (wireless exchange, 72 strings: needs a second console; limits come
  from the same labels elsewhere or the Japanese width) and `myu0_expl_008_detail` (12 potion details no screen showed).
  Five groups are never drawn at all; their rows in `docs/boxes.tsv` say so and borrow a shot.
- **Next:** phase 6. Read `docs/re/insert.md`, "For the translation", first: digits written over blanks at fixed byte
  offsets, prefix + item name + `＋N` in one row, names of 8 letters. Limits per string: `tools/batches.py` reads
  `docs/boxes.tsv` and `docs/box_limits.tsv`. Seed `glossary.md` with cast, places, items and skills before the batches.
  Redraw the graphics text of `docs/re/graphics.md` beside them.
- **For phase 7:** keyboard page 3 (Latin) in place of page 1 on the name screen; the art behind the 8 name cells is for
  5 cells; either move the digit offsets of the daily report in overlay 5 or keep the blanks.
- **Later, noted now:** stress the longest prefix + item + `＋N` and full parties of 8-letter names in phase 8.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking) keyboard input in the DeSmuME window was not tried by hand; scripted input
  works (`emu.py --selfcheck`). To test: open `tools/desmume/`'s exe, load the ROM and press the Start key.
  (not blocking) D8: the title logo stays Japanese because it already carries "DUNGEONS & DAM"; say if you want it
  redrawn.
  (not blocking) D9, D10: typed names are 8 letters long (5 in the original), and the English font is the game's own made
  proportional; say if you want either changed.
  (not blocking) `Ending.fbe/003` spells カーマット as `Carmctt` (almost certainly a typo for `Carmatt`) and
  "Executive Producer" as `Exective Producer`; `glossary.md` records `Carmctt` literally pending confirmation.
