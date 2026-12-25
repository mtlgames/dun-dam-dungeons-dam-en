# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract is next (phases 0-3 done 2026-12-25). Last build: byte-identical to the original.
- **Done:** repo wired; recon in `docs/re/` (containers, text, graphics, flow); readers `tools/fbe.py` and
  `tools/gfx.py sweep`; the debug tool `tools/debug/` (warps to every scene with Japanese, menus, facility screens,
  town tutorials, ending, credits; string viewer `view.py`; save editor `save.py`), proven by
  `python -X utf8 tools/debug/regen.py` (about 12 minutes; states and proof shots in `work/states/`); phase 3
  identity build (`tools/fbe.py` writers for FBE alignment 4/16, VRAM-safe oldest-greedy LZ11 `0x11`, 4-bit Huffman
  `0x24`, and RLE `0x30`, plus recursive `unpack`/`pack`; `tests/test_build.py` unpacks and repacks all 6,455 FBE
  archives, all 850 compressed streams, and NitroFS byte-identically in ~3.5 s).
- **Next:** phase 4, extract to `script/`: YMDH tables (771 tables, 24,471 strings), MYU0 offset string pools (39
  tables, ~3,470 strings), MYU0 fixed-width name tables, and ARM9/overlay strings (including kanji-only labels such
  as the "backup memory corrupted" screen), with a `encode(decode())` roundtrip test and full text-range coverage.
  Measure the DataBase name field width and take romaji staff-roll spellings from `Ending.fbe/003` for `glossary.md`.
- **Later, noted now:** phase 4 must also extract kanji-only strings from ARM9/overlays (including the "backup
  memory corrupted" screen) and measure the DataBase name field width; the staff roll (`Ending.fbe/003`) is already
  romaji, so take name spellings for `glossary.md` from it. Phase 5: does the font renderer use glyph widths
  (a full-width `Ｗ` name looked clipped), and where does the longer ARM9 text go. No warp yet for the wireless
  exchange (black without a second console): check its strings with the viewer (`overlay12@ADDR`).
- **Open bugs:** none.
- **Waiting on the user:** (not blocking) keyboard input in the DeSmuME window was not tried by hand; scripted input
  works (`emu.py --selfcheck`). To test: open `tools/desmume/`'s exe, load the ROM and press the Start key.
  (not blocking) D8: the title logo stays Japanese because it already carries "DUNGEONS & DAM"; say if you want it
  redrawn.
