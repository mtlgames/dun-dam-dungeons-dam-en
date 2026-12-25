# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool is next (phases 0 and 1 done 2026-12-25). Last build: byte-identical to the original.
- **Done:** repo wired; boot route from a cold boot to the prologue; container identity test; recon in `docs/re/`
  (containers, text, graphics survey), check `python -X utf8 tools/recon_check.py`; readers `tools/fbe.py`
  (containers, compression, strings) and `tools/gfx.py sweep` (graphics sheets).
- **Next:** phase 2, the debug tool: reach any scene, menu or ending from a cold boot, plus a string viewer. Leads:
  dialogue lives in `EventScriptPack.fbe` (AI33 script + YMDH strings per scene), shop and unit talk in
  `ShopScriptPack`/`CharaScriptPack`. Find the code that picks an EventScriptPack entry (overlays 6/10/12 hold the
  text-bearing game code); warp with a DeSmuME Lua script. Set the phase-2 `check` in `status.json` when starting.
- **Later, noted now:** phase 3/4 need an FBE writer and compressors for LZ11, 4-bit Huffman and RLE (`.fbec`);
  phase 4 must also extract kanji-only strings from ARM9/overlays and measure the DataBase name field width;
  phase 5: does the font renderer use glyph widths, and where does the longer ARM9 text go.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking) keyboard input in the DeSmuME window was not tried by hand; scripted input
  works (`emu.py --selfcheck`). To test: open `tools/desmume/`'s exe, load the ROM and press the Start key.
  (not blocking) D8: the title logo stays Japanese because it already carries "DUNGEONS & DAM"; say if you want it
  redrawn.
