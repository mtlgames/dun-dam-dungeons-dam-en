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
- AI33 instructions: u16 opcode, u16 argument count, per argument u16 kind (1 = number) and u16 value; engine commands
  in a table at overlay6 `0x020f0848`. `python -X utf8 tools/ai33.py LEAF` disassembles a script with its strings.
- Message commands (verified on screen): 15 open window, 16 close, 19 line, 21 name plate, 60 choice, 91 wait for a key,
  1 conditional jump, 3 jump. A box draws 3 lines; window kind 4 has no frame (narration).
- Shop tutorials ask "seen this already?" with a choice once their flag is set.

## Player data (verified by reading and poking RAM) at `0x020acb78`
Hero's name at `+0` (12 bytes, flags after it); 64 members of `0x34` bytes at `+0x10` (name 16 bytes, u16 character id at
`+0x10`, equipment after it); 12 parties of `0x10` at `+0xd10`; items owned (u16 each) at `+0xe7c`; encyclopedia bits
`+0x185a`; percent known per monster `+0x18c5`; money u32 `+0x1938`. `warp.lua --var RICH=1` fills items, money and both books, so
that no list is empty.

## Progress (verified by poking RAM; accessors at `0x0205e5e4`-`0x0205e72c`)
Story step u16 `0x020ae9a8`; buildings, one signed byte each, `0x020ae9bc`-`0x020ae9c5`; counters, signed bytes, from
`0x020ae9c6`; event flags, bits, from `0x020aea34` and `0x020aea44`. A menu looks at them when it opens, so set them during
the warp: `warp.lua --var PROGRESS=N` (1 story step 200, 2 all flags, 4 all buildings). At step 200 the town has no
tutorial: give a small `TOWN_PRESSES`.

## Script interpreter (verified: `tools/tour.py` plays every script with it)
`0x0203de90` runs a script: state = {code, .., depth u16 `+4`, pc u16 `+6` from the start of the AI33 file, handler table
`+0x28`}. `0x0203dec8` (`blx r1`) calls the handler with r0 = {state, arguments}. It returns bits: 1 go past this
command, 2 run on in this frame, 4 the script is over. `0x0204fbd0` is a handler that does nothing (returns 3).
Events, characters and shops share the table at overlay 6 `0x020f0848`, so any of them runs in the event slot:
`0x0205e5d8` loads a pack entry (r0 = pack name, r1 = number). The message box shows the "A" sprite at 232,176 (upper
screen, further left in a shout box) once a page is typed; lines followed by command 22 close by themselves, and
narration (window kind 4) waits for a key without the sprite.

## Daily report (overlay 5, verified on screen)
Its pages are a queue chosen by the story step (u16 `0x020ae9a8`) against the 9 records at `0x020bddb8`: 0 funds and
investment (from step 2), 1 (4), 2-4 (always), 5 loot (8), 6 level up (2), 7 (18), 8 last. RICH sets step 20, so all of them
play. The night's record behind them is at the report object `+0x1c0`: party count u16 `+0x6fc`, parties of `0x94` bytes
(members, bit 10 of a member = hurt; member count `+0x91`; loot `+0x10`, 4 bytes each: type in the low 4 bits, id above).

## Hooks need the interpreter (verified)
DeSmuME's JIT misses exec hooks: every warp runs with `--debugger` (about 1.5x the run time). `regen.py` adds it to
`scene_states.py`, which has no option for it.

## Save (verified: edited saves load)
8 KB EEPROM. `DDSH` header, then an `RCWB` block: u32 checksum at `0x24` = XOR of the u32 words of its
`0x1700` bytes from `0x28`. A wrong checksum shows "バックアップメモリが破損していたので…" (ARM9 `0x0209a3dc` and `0x0209c178`). The first member's name is 8 u16 Shift-JIS codes at `0x28`, padded with 1; money is a u32 at
`0x1510`. The game writes a save from the temple menu's フィア (record).

## String viewer
`view.py` loads event 150 and, right after the load, points every slot of its string table at the requested strings:
they appear in the game's name plate and dialogue box. Menu and list strings are checked on their own screens.
