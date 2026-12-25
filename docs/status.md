# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon is next (phase 0, setup, done 2026-12-25). Last build: byte-identical to the original.
- **Done:** repo wired (hooks, guard, `rom.sha1`), DeSmuME QA fork and xdelta3 in `tools/`, build/check/setup scripts, boot route from a cold boot to the prologue's first lines, container identity test (`tests/test_build.py`).
- **Next:** phase 1, `docs/re/`. First look at the files (64 in the NitroFS root, no folders; 13 ARM9 overlays; roles are guesses until proven):
  - 46 `.fbe` (magic `FBE\x10`, 39 MB) and 11 `.fbec` (first bytes `30 E0 93 01 08 "FBE"`: looks like a compressed `.fbe`, scheme unknown): probably the graphics and data containers, one per game mode (`WMode.fbe`, `TitleData.fbec`).
  - `FontData.NFTR`: the font. No obvious script file by name, so the text may be in the `.fbe` files, the overlays or arm9 (640376 bytes as stored).
  - `EffectDataList.cbin` (magic `MYU0`), `sound_data.sdat`: sound, 4 `.mods`: Mobiclip movies (the opening has no Japanese in the ten frames seen; check all four).
  - Japanese seen so far: title logo, main menu buttons (drawn, green/grey plates), prologue text on the top screen (font text over a picture). The prompts "PUSH START" and "NEXT" are already English.
  - Not looked up yet: earlier fan patches and official English names. Nintendo's page: https://www.nintendo.co.jp/ds/software/cddj/ ; a review: https://rpgamer.com/game/dungeons-and-dam/
- **Open bugs:** none.
- **Waiting on the user:** (not blocking) keyboard input in the DeSmuME window was not tried by hand; scripted input works (`emu.py --selfcheck`). To test: open `tools/desmume/`'s exe, load the ROM and press the Start key.
