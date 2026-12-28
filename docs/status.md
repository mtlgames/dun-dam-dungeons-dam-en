# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Done: all phases passed. v1.1 (2026-12-28, D22; patched ROM SHA-1
  fa2a88be8a323e9c4f1792c96152da2213199d19) is the latest release:
  https://github.com/mtlgames/dun-dam-dungeons-dam-en/releases/tag/v1.1. The reporter of issue #1 was asked to try it on a
  DSi. v1.0 (2026-12-27, D21; ROM SHA-1 0e0465b37e784701b4cb29ed5dc2f86716a36968) stays up.
- **Cleaned after v1.0** (not yet after v1.1) with `tools/clean.py --yes`: `build/`, `tools/xdelta3/` and most of `work/` are gone;
  states, saves, translator batches and QA records stay. Run `tools/build.py` before anything that needs the ROM,
  `fetch_emu.py xdelta3` before a release, and the tours again (`docs/qa.md`) before the phase 8 and 9 checks.
- **Done:** repo wired; recon in `docs/re/`; debug tool `tools/debug/` (warps to every scene, string viewer `view.py`,
  save editor `save.py`, `explore.py` for keys and touches from a state); identity build; extraction to `script/`;
  insertion, engine patches, English font, all text boxes measured; the whole script translated (20,850 entries),
  batch-reviewed, story-reviewed in 18 chapters; 120 sprites and 63 tutorial pictures redrawn and built in; the whole game
  toured and reviewed on screen, its layout bugs fixed (`docs/re/insert.md`, Layout changes of phases 7 and 8).
- **How phase 9 was proven:** `python -X utf8 tools/release.py --version 1.1` (needs `work/`: verdicts, coverage
  logs). Agent playtests of the candidate and their rulings: `docs/bugs.md`; the wording fixes that came out of them and
  of the last reviews were checked by the tours and reviewers, not replayed by a playtester. No further
  `gh release create` without the owner.
- **Review agent:** `codex` (D19). `work/tl/own.tsv` overrides a reviewer's English by id (last line wins) in
  `review.py fixes`; look there when a fix doesn't take.
- **How phase 6 was proven:** `python -X utf8 tools/translate_check.py`. The reports and verdicts are in `work/`
  (gitignored), so the check runs only on this machine. **Any script edit needs** `batches.py chapters`, `qa_gate.py
  init`, `review.py story` and `review.py verdict` again for the chapters it changed. The reviewer always finds more Minor
  wording: apply what is wrong, give the rest a reason in `docs/polish.md`.
- **How phase 7 was proven:** `python -X utf8 tools/insert_check.py` (build, `tools/romcheck.py`, tests and lint, boot
  smoke, `docs/polish.md` ticked).
- **How phase 8 was proven:** `python -X utf8 tools/qa_check.py`; how to run the QA again after a change, and what was
  forced instead of reached by playing: `docs/qa.md`. The tours, sheets and verdicts are in `work/qa/` (gitignored), so
  the check runs only on this machine, and only for the build the sheets were made from. A full round after a code or font
  change: tours about 35 minutes, review about two hours.
- **Phase checks run by the harness** may start with an invalid stdin handle: every `subprocess` call in one needs
  `stdin=subprocess.DEVNULL`.
- **Scene states after an engine patch:** `python -X utf8 tools/debug/regen.py regen tools/debug/scenes.tsv --rom
  build/dun-dam_en.nds --warp tools/debug/warp.lua --out DIR --jobs 10 --frames 1500 --var TOWN_PRESSES=26`; old states
  carry old code.
- **`explore.py` reads files from `build/marker.nds` unless given `--rom`**; pass the ROM the state was made with.
- **Keystone raises now and then** on code it takes the next time ("invalid operand", "missing CPU feature"; seen twice
  in `tests/test_resident.py`, 60 builds were identical): assemble through `engine.assemble`, which tries three times.
- **Issue #1 (2026-12-28), fix ships in v1.1:** v1.0 freezes on consoles and in melonDS at the prologue's page after "What
  the!? What's going on?", and could at any page with fewer English lines than Japanese ones. Cause and fix:
  `docs/re/insert.md`, EMPTY_LINE. The sweep for the same kind of fault found a second one: four choices too long for
  their record (events 93, 150, 153), reworded. Checked in DeSmuME and melonDS, not confirmed on hardware.
- **Before the next release:** the box gate (`tools/box_check.py`) needs `work/qa/shots/boxes`, which `clean.py` deletes.
  `measure.py --shots` can't remake them now that every string has English (the marker build shows no numbers); for v1.1
  they were picked from the tours of the final build, per group a frame with one of its strings on screen. The check
  stored for phase 9 in `docs/status.json` is for version 1.0 with `--force`: it would overwrite the local v1.0 files.
- **melonDS** (`tools/debug/melon.py`) shows faults DeSmuME hides; it is not in the repo:
  pass its exe with `--exe` (1.1 was used).
- **Open bugs:** issue #1 stays open until the reporter confirms v1.1 on a console. Accepted: a typed name of 8 wide
  letters ("WWWWWWWW's Squad") loses its "'s Squad" in narrow lists; the name screen's green highlight is two tiles narrower than its page label; layout quirks of the original
  itself, listed in `docs/visual-qa-brief.md`.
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
  (not blocking) D15-D17: the mission list shows the leader's name alone; "Missing 1 today!" ends the injury line; the
  squad panel and one 19 px column use short forms ("ATK↑", "Qty").
  (not blocking) D18: the last screen says "2009 ACQUIRE"; the original misspells it "AQUIRE".
