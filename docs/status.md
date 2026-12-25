# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check is next (phases 0-6 done, 2026-12-26). Last build: `build/dun-dam_en.nds`, smoke ok.
- **Done:** repo wired; recon in `docs/re/`; debug tool `tools/debug/` (warps to every scene, string viewer `view.py`,
  save editor `save.py`, `explore.py` for keys and touches from a state); identity build; extraction to `script/`;
  insertion, engine patches, English font, all text boxes measured (`docs/re/insert.md`); the whole script translated
  (20,850 entries), batch-reviewed, story-reviewed in 18 chapters; 120 sprites redrawn (`gfx/`, `docs/re/graphics.md`) and
  built in.
- **How phase 6 was proven:** `python -X utf8 tools/translate_check.py` (lint, a full review report per batch with every
  serious finding dealt with, every story chapter passed by the review agent as its text stands now, every survey row
  redrawn). The reports and verdicts are in `work/` (gitignored), so the check runs only on this machine.
- **After the failed review of phase 6 (2026-12-26):** Japanese pixels left in the title buttons removed and tested for;
  story verdicts now come only from `tools/review.py verdict`, which refuses a report about older text, so **any script edit
  needs** `batches.py chapters`, `qa_gate.py init`, `review.py story` and `review.py verdict` again for the chapters it
  changed; lint checks closing quotes and honorifics after the hero's name. The reviewer always finds more Minor wording:
  apply what is wrong, give the rest a reason in `docs/polish.md`, and it won't come back (the prompt lists those).
- **Phase checks run by the harness** may start with an invalid stdin handle: every `subprocess` call in one needs
  `stdin=subprocess.DEVNULL`, or it fails with WinError 6 there and passes in a terminal.
- **Tools of phase 6:** `tools/review.py` (reviews through the review agent, `fixes` takes a report over; my own wording
  for lines that didn't fit: `work/tl/own.tsv`), `tools/consist.py` (same Japanese, different English),
  `tools/debug/lines.py` (JP | EN in context), `tools/debug/measure.py --limits` (`KIN` holds the limits set by hand).
- **Next, phase 7:** layout bugs seen in cold-boot shots of the English build (compare `work/qa/ph6shots/` with
  `work/states/`, both have a PNG per scene):
  1. Blank padding of names shows as stray characters: `=@` after "Warrior" and unaligned prices (facility_3, Hire), `-`
     after "Macsa" and "Meralda" (menu_members), "Longsword" (facility_5), "Life Potion S" (facility_7). Two-byte blanks are
     probably cut in half when a one-byte English name has an odd length.
  2. menu_members: the squad name column starts under the portrait and the level; move it right or shorten the row.
  3. Mission list: the squad column at x=78 must move right, mission names need up to 92 px (`KIN[93]` counts on it).
  4. Name entry: keyboard page 3 (Latin) in place of page 1, art behind the 8 name cells is for 5; the four voicing-mark
     keys are listed in `script/keep_jp.txt` until then.
  5. Daily report: either move the digit offsets in overlay 5 or keep the blanks; confirm the `KIN` boxes of
     `tools/debug/measure.py` on screen (`ResultPhase.fbe/035`:43, 44, 62 and all of 036).
  6. Squad names up to 8 letters + "'s Squad" in the 80x80 party panel.
- **For phase 8:** Japanese drawn as pictures can still turn up where the survey didn't look (end of
  `docs/re/graphics.md`); the bar on the Bestiary was found that way. Stress the longest prefix + item + `＋N` (the
  prefixes now end in a blank, "Sharp Longsword+1": not seen on screen yet) and full parties of 8-letter names. `code_overlay12` (wireless exchange) needs a second console; `myu0_expl_008_detail` was never
  seen on screen.
- **Open bugs:** the layout list above.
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
