# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build is next (phases 0-2 done 2026-12-25). Last build: byte-identical to the original.
- **Done:** repo wired; recon in `docs/re/` (containers, text, graphics, flow); readers `tools/fbe.py` and
  `tools/gfx.py sweep`; the debug tool `tools/debug/` (warps to every scene with Japanese, menus, facility screens,
  town tutorials, ending, credits; string viewer `view.py`; save editor `save.py`), proven by
  `python -X utf8 tools/debug/regen.py` (about 12 minutes; states and proof shots in `work/states/`).
- **Next:** phase 3, the identity build: unpack then repack every container (FBE archives, `.fbec` compression)
  with no edits, byte-identical as a test. `tools/build.py` today only proves NitroFS (`ndsrom.py`). The writer needs
  LZ11, 4-bit Huffman and RLE compressors (or proof that the loader takes another type, `docs/re/containers.md`):
  a byte-identical repack of an untouched file can simply keep its original compressed bytes.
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
