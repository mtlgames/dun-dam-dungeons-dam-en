# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator is next (phases 0-7 done, 2026-12-26). Last build: `build/dun-dam_en.nds`, smoke ok;
  all 329 scenes of `tools/debug/scenes.tsv` loaded from cold boots on it.
- **Done:** repo wired; recon in `docs/re/`; debug tool `tools/debug/` (warps to every scene, string viewer `view.py`,
  save editor `save.py`, `explore.py` for keys and touches from a state); identity build; extraction to `script/`;
  insertion, engine patches, English font, all text boxes measured; the whole script translated (20,850 entries),
  batch-reviewed, story-reviewed in 18 chapters; 120 sprites redrawn and built in; the layout bugs of the first English
  build fixed (`docs/re/insert.md`, Layout changes of phase 7).
- **How phase 6 was proven:** `python -X utf8 tools/translate_check.py`. The reports and verdicts are in `work/`
  (gitignored), so the check runs only on this machine. **Any script edit needs** `batches.py chapters`, `qa_gate.py
  init`, `review.py story` and `review.py verdict` again for the chapters it changed. The reviewer always finds more Minor
  wording: apply what is wrong, give the rest a reason in `docs/polish.md`.
- **How phase 7 was proven:** `python -X utf8 tools/insert_check.py` (build, `tools/romcheck.py`, tests and lint, boot
  smoke, `docs/polish.md` ticked).
- **Phase checks run by the harness** may start with an invalid stdin handle: every `subprocess` call in one needs
  `stdin=subprocess.DEVNULL`.
- **Scene states after an engine patch:** `python -X utf8 tools/debug/regen.py regen tools/debug/scenes.tsv --rom
  build/dun-dam_en.nds --warp tools/debug/warp.lua --out DIR --jobs 10 --frames 1500 --var TOWN_PRESSES=26`; old states
  carry old code.
- **Phase 7 review** (`.harness/reviews/...phase7.md`): every Critical, Important and Minor finding fixed, and two it
  missed (typed kana names were stored as garbage; the dam works menu cut "Survey Inflow"). Seen on screen: mission
  list rows of every kind, forge list with the longest prefix + item + `+9`, building repair list, squad names. The
  mission list and building list rows were forced with exec hooks (locked at that story point).
- **Second phase 7 review** (failed, same file): its two Critical (stack overflows: building repair list, equip
  candidate list) and two Important findings (full-width digit widths, two more cuts of player names) are fixed and the
  gate passes. Repair list seen on screen. Open from its Minor list: `batches.py` counts the hero's name as 56 px
  (8 wide letters are 64 px, 22 lines then run past the box); `romcheck.py` does not check the ARM9 past `list_at` or
  branches into hooks.
- **`explore.py` reads files from `build/marker.nds` unless given `--rom`**; pass the ROM the state was made with.
- **Phase 8 tools** (outputs in `work/qa/`, all resumable): `tools/tour.py` (every message page of all 647 scripts, about
  10 minutes), `tools/menutour.py` (routes of `tools/debug/menus.tsv`; `--rom` the original and `--out work/qa/menus_jp`
  for the twins), `tools/qa_sheets.py` (sheets for the reviewer), `tools/qa_cover.py --missing` (strings never shown).
- **Found on screen, to fix:** status screen cuts labels at 8 letters ("Knowledg", "Toughnes", "Disconte") and shows a
  lowercase "cost"; mission menu: "Exploration" runs past its button; forge: the "Used" and "Owned" heads touch.
- **Next, phase 8**, to look at first:
  - Not seen on screen yet: the equip candidate list with rows in it (empty at the town tutorial), the dam works menu (`0x020b9044`: "Survey Inflow" is 5 px wider than its column), sell and
    refine lists with prefixed items, full parties of 8-letter names, skill lists, the daily report's dam, loot and
    item-choice pages (036:24 `%-6S:` columns), the mission list's Details view, wireless menus (`code_overlay12`).
  - `KIN` boxes of `tools/debug/measure.py` were set by hand: confirm `ResultPhase.fbe/035`:43, 44, 62 and all of 036.
  - Japanese drawn as pictures can still turn up where the survey didn't look (end of `docs/re/graphics.md`).
  - The name screen's kana pages are Japanese on purpose (D14).
  - `myu0_expl_008_detail` was never seen on screen.
- **Open bugs:** none known. Accepted: a typed name of 8 wide letters ("WWWWWWWW's Squad") runs past the 80 px party
  panel; on the mission list it also runs past its column.
- **Waiting on the user:** (not blocking) keyboard input in the DeSmuME window was not tried by hand; scripted input
  works (`emu.py --selfcheck`). To test: open `tools/desmume/`'s exe, load the ROM and press the Start key.
  (not blocking) D8: the title logo stays Japanese because it already carries "DUNGEONS & DAM"; say if you want it
  redrawn.
  (not blocking) D9, D10: typed names are 8 letters long (5 in the original), and the English font is the game's own made
  proportional; say if you want either changed.
  (not blocking) D11, D12: the staff roll's "Carmctt" and "Exective Producer" are corrected to "Carmatt" and "Executive
  Producer"; facility names are short full words (Clinic, Depot, Lab). Say if you want either changed.
  (not blocking) D13: Ela's fake-out line in event 041 is played as startled slapstick, tamer than the Japanese, because
  Ela looks like a child.
  (not blocking) D14: the name screen opens on the Latin keyboard, with the kana pages still behind it.
