# Game flow, warps and saves

Code: `tools/debug/` (`warp.lua`, `regen.py`, `view.py`, `save.py`, `gen_scenes.py`). Disassembly:
`tools/armdis.py`. Proof of all of it: `python -X utf8 tools/debug/regen.py` (328 scenes and 2 edited saves). Of the 291 event entries, 205 have Japanese text and are scenes;
the other 86 are placeholders or engine-only scripts.

## Phases (verified: warps and exec hooks)
The phase table is at ARM9 `0x02099fb8` (pointers to {overlay, init, main, exit, name}). `0x020327f8` changes
phase (r0 = number); the current one is at `0x020ae4f0`, the next one's parameter block at `0x020ae504`.

| # | Name | Overlay | What |
|---|---|---|---|
| 1 | TitlePhase | 6 | title, options |
| 2 | NightPhase | 10 | night battle, dungeon |
| 3 | Day Town | 6 | temple town, facility talk, town tutorials |
| 4 | Day Shop | 6 | formation and facility screens; parameter 1 organize, 2 dam investment, 3/4/10 hire, 5 smithy, 6 refining, 7 potion shop, 8 monster records |
| 5 | ResultPhase | 5 | daily report |
| 6 | (event) | 6 | event scripts |
| 7 | Name Entry | 6 | |
| 8 | Ending | 6 | the walk and "Fin." |
| 9 | WlessMode | 12 | wireless exchange: black without a second console, no scene for it |

## Scripts (verified)
- `0x020ca6c4` loads `EventScriptPack[1][r0]` (291 entries); r10 = the script object, number at `+0x3c`. A new game
  plays script 2, then the name entry, then 216 (night tutorial); 217 is empty.
- `0x020af630` loads `ShopScriptPack[1][r1]` (78 entries): town talk, facility talk and tutorials.
- The town tutorial number is at `[[0x020f1c6c]+0x14]+0x1c` (0-19), read at `0x020b4dc4`. 7 ends on the temple menu.
- The staff roll is event script command 127 (`0x020ea118`); script 210 calls it. Its names are already romaji:
  take name spellings from it for the glossary.
- AI33 instructions: u16 opcode, u16 argument count, u32 arguments; engine commands in a table at overlay6
  `0x020f0848` (read from the code, only the staff roll is verified).

## Hooks need the interpreter (verified)
DeSmuME's JIT misses exec hooks: every warp runs with `--debugger` (about 1.5x the run time). `regen.py` adds it to
`scene_states.py`, which has no option for it.

## Save (verified: edited saves load)
8 KB EEPROM. `DDSH` header, then an `RCWB` block: u32 checksum at `0x24` = XOR of the u32 words of its
`0x1700` bytes from `0x28`. A wrong checksum shows "バックアップメモリが破損していました" (graphics or ARM9 text,
to find in phase 4). The first member's name is 8 u16 Shift-JIS codes at `0x28`, padded with 1; money is a u32 at
`0x1510`. The game writes a save from the temple menu's フィア (record).

## String viewer
`view.py` loads event 150 and, right after the load, points every slot of its string table at the requested strings:
they appear in the game's name plate and dialogue box. Menu and list strings are checked on their own screens.
