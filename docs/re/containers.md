# Containers, compression, free space

Code: `tools/fbe.py`. Check: `python -X utf8 tools/recon_check.py` (walks every file).

## Files (verified: every file opens)
NitroFS root, no folders: 46 `.fbe`, 11 `.fbec`, `FontData.NFTR`, `EffectDataList.cbin` (a MYU0 table),
`sound_data.sdat`, 4 `.mods` (Mobiclip). 13 ARM9 overlays, all stored uncompressed, all at `0x020AEDC0`
(overlay06 is the largest: 274048 bytes + 96 bss). Only overlays 5, 6, 10 and 12 hold text. ARM9 (640376 bytes,
loads at `0x02000000`, entry `0x02000800`) is not compressed.

## FBE archive (verified)
`"FBE\x10"`, u32 total size, u32 0x10, u32 count, then `count` pairs (u32 offset from the file start, u32 size);
data is 16-byte aligned. Entries nest. No names.

## .fbec (verified: all 11 decompress)
One NDS BIOS stream over an FBE: LZ11 (`0x11`), 4-bit Huffman (`0x24`) or RLE (`0x30`). Re-inserting an edited one
needs a compressor for its type, or proof that the loader takes another type (guess: it goes by the header byte).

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
