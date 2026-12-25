# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build is next (phases 0-4 done 2026-12-25). Last build: byte-identical to the original.
- **Done:** repo wired; recon in `docs/re/` (containers, text, graphics, flow); readers `tools/fbe.py` and
  `tools/gfx.py sweep`; the debug tool `tools/debug/` (warps to every scene with Japanese, menus, facility screens,
  town tutorials, ending, credits; string viewer `view.py`; save editor `save.py`), proven by
  `python -X utf8 tools/debug/regen.py` (about 12 minutes; states and proof shots in `work/states/`); phase 3
  identity build (`tools/fbe.py` writers for FBE alignment 4/16, VRAM-safe oldest-greedy LZ11 `0x11`, 4-bit Huffman
  `0x24`, and RLE `0x30`, plus recursive `unpack`/`pack`; `tests/test_build.py` passes in ~3.5 s); phase 4
  extraction (`tools/textcodec.py`, `tools/extract.py` -> 835 JSON files under `script/`, 29,466 entries / 26,274
  todo: 771 YMDH tables / 24,471 strings, 45 MYU0 string-pool tables / 3,596 entries, 14 fixed-width DataBase MYU0
  name tables / 849 records with verified field widths, and 5 code modules / 550 entries including kanji-only labels,
  duplicate ARM9 save/backup-memory messages at `0x0209a3dc` & `0x0209c178`, and the 9-entry 20-byte-stride struct
  title table in `overlay05` at `0x020bddb8`; `tests/test_extract.py` verifies byte-exact roundtrip and coverage in
  ~1.7 s with 0 hex escapes; official romaji cast spellings from `Ending.fbe/003` added to `glossary.md`).
- **Next:** phase 5, engine spike and marker build: confirm whether `FontData.NFTR` renderer uses HDWC glyph widths
  (full-width `Ｗ` name looked clipped), prove free space / extra ARM9 autoload block for longer ARM9/overlay text,
  confirm control-code meanings (`{var:00/01/04}`, `{ctl:03000000/03000100}`, `{end:000000}`) on screen, fit
  `tools/batches.py`'s ADAPTER to `script/*.json`, build a marker ROM (`[id] ...`), run `jp_left.py`, and measure
  every text group's box into `docs/boxes.tsv` so `boxes.py` exits 0.
- **Later, noted now:** no warp yet for the wireless exchange (black without a second console): check its strings
  with the viewer (`overlay12@ADDR`). `arm9+0x8df80..0x99800` is the Nitro SDK SJIS/Unicode table (not name entry);
  name-entry keyboards are `NameEntryData.fbec~11/004`, `005`, `006`.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking) keyboard input in the DeSmuME window was not tried by hand; scripted input
  works (`emu.py --selfcheck`). To test: open `tools/desmume/`'s exe, load the ROM and press the Start key.
  (not blocking) D8: the title logo stays Japanese because it already carries "DUNGEONS & DAM"; say if you want it
  redrawn.
  (not blocking) `Ending.fbe/003` spells カーマット as `Carmctt` (almost certainly a typo for `Carmatt`) and
  "Executive Producer" as `Exective Producer`; `glossary.md` records `Carmctt` literally pending confirmation.
