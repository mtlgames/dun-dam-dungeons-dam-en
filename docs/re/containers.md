# Containers, compression, free space

Code: `tools/fbe.py`. Check: `python -X utf8 tools/recon_check.py` (walks every file).

## Files (verified: every file opens)
NitroFS root, no folders: 46 `.fbe`, 11 `.fbec`, `FontData.NFTR`, `EffectDataList.cbin` (a MYU0 table),
`sound_data.sdat`, 4 `.mods` (Mobiclip). 13 ARM9 overlays, all stored uncompressed, all at `0x020AEDC0`
(overlay06 is the largest: 274048 bytes + 96 bss). Only overlays 5, 6, 10 and 12 hold text. ARM9 (640376 bytes,
loads at `0x02000000`, entry `0x02000800`) is not compressed.

## FBE archive (verified: all 6,455 archives repack byte-identically)
`"FBE\x10"`, u32 total size, u32 alignment (`0x4` in 6,448 archives, `0x10` in 7: `CharaCellData`,
`CharaCellTblData`, `DataBase`, `NPTutorial`, `StatusDataBase`, `WeaponCellData`, `WeaponCellTblData`), u32 count,
then `count` pairs (u32 offset from the file start, u32 size); header table and each entry are zero-padded to that
alignment. Entries nest. No names.

## .fbec and nested compressed streams (verified: all 850 streams repack byte-identically)
NDS BIOS streams, both as top-level `.fbec` files (11) and nested inside `.fbe` archives (839):
- `0x11` LZ11 (825 streams): VRAM-safe (`disp >= 2`), oldest-first greedy longest match.
- `0x24` 4-bit Huffman (2 streams: `DungeonObj.fbec`, `Effect2D.fbec`): BFS-serialized tree, MSB-first LE u32 words.
- `0x30` RLE (23 streams: `TitleData.fbec`, 22 in `FaceInfoList.fbe`): greedy runs of 3..130 bytes.

Verified in ARM9: `0x02071aa4` (`MI_UncompressAny`) dispatches on `header & 0xF0` (`0x10` LZ10/LZ11 via `0x02008918`,
`0x20` Huffman via `0x02008a18`, `0x30` RLE via `0x02008b10`, `0x80` Diff via `0x02008b7c`). `0x02008918` reads only
the 24-bit size header (`r5 >> 8`). Every stream in the ROM has zero trailing padding bytes.
`tools/fbe.py` implements matching encoders for all three types; `tests/test_build.py` unpacks and repacks every
archive and compressed stream from scratch and asserts the rebuilt NDS image is byte-identical.

## Leaf types
| Magic | What |
|---|---|
| `MYU0` | record table: u32 record size, u32 count, u32 0, records (see text.md) |
| `YMDH` | string table (see text.md) |
| `AI33` | script bytecode beside a YMDH; refers to strings by index (guess; not needed while indices are kept) |
| `RECN`, `RNAN` | Nitro NCER cells and NANR animations; the next leaf holds their headerless 4/8bpp tiles |
| `YPCH` | palettes (guess) |
| `BMD0`, `BTX0`, `BCA0`... | Nitro 3D |
| none | raw tiles, 256x192 8bpp tiled pictures (49152 bytes), 32x24 screen maps (1536), palettes (512) |

## Free space
- Data files: no limit to speak of. FBE offsets and NitroFS are rebuilt, so a file may grow (verified for NitroFS
  by `ndsrom`'s identity test; an FBE writer with growth is phase 3/4).
- ARM9 and overlay strings: they are used in place, so longer English needs new space. Guess: an extra ARM9
  autoload block at the main arena start with a raised arena-lo (skill, platform-nds.md), strings repointed there.
  Prove it in phase 5.
