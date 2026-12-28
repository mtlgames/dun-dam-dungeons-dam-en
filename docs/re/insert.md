# Insertion, engine patches, boxes

Code: `tools/build.py` → `tools/insert.py` (text), `tools/engine.py` (code patches), `tools/font_en.py` (font),
`tools/marker.py` (marker texts). Tests: `tests/test_insert.py`. State: verified in game on the marker ROM (phase 5).

## Where the English goes
- **YMDH tables and MYU0 pools** are written anew; leaf, archive and file may grow.
- **Fixed-width names** (DataBase) and the struct titles of overlay 5 stay in place: the byte limit is an error.
- **Code strings** stay in place when they fit their slot, else they go to a resident block: an extra ARM9 autoload
  block at the old main arena start (`ARENA_LO`), the arena-lo literal moved behind it. All pointer slots are
  rewritten; the old Japanese is zeroed unless another string shares its tail (one dead tail stays: overlay06
  `0x020ef010`).
- The heap moves by the size of that block, so heap addresses from the original ROM are off in an English build.
  `warp.lua` takes the event number's address from the load hook for that reason.
- **One entry, several pool fields** (`span` in script/*.json): an item description is one entry with line breaks,
  stored as one field per line. More lines than `span` is an error.

## Engine patches (`tools/engine.py`: each row is address, old word, new word)
| Set | Why |
|---|---|
| `UNALIGNED_CODES` (arm9) | A control code after an odd number of one-byte letters sits at an odd address; the expander (`0x020316c8`) read halfwords there, got a wrong number and called a garbage address (freeze). It reads bytes now. |
| `EMPTY_LINE` (ov6) | A page with fewer English lines than Japanese ones leaves its last strings empty (1,691 pages). The getter `0x020496fc` returns 0 for an empty string, and the line command (`0x020cc170`) gave that to strcat, which read address 0: a data abort on a console (issue #1, "What the!? What's going on?"), nothing in DeSmuME. `add_line` adds nothing. Verified in melonDS, which froze at the same page before. Names and choices use the same getter without a guard: they must not be empty (`tests/test_resident.py`). |
| `NAME_ENTRY` (ov6) | Name screen: 8 letters instead of 5. |
| `0x020341fc` (arm9) | The hero's record holds 12 bytes. The setter `0x020341f8` branches to `set_name` (resident block): full-width letters and digits are stored as ASCII; kana and symbols stay two bytes. At most 10 bytes, whole characters, so a name fits every 10-byte column and 16-byte squad buffer. |
| `RECRUIT_NAME` (ov6) | A recruit's 16-byte record had no room for the end mark after 8 two-byte letters; the name goes through the same setter. |
| `NAME_IN_USE` (ov6) | The check for a name in use compares with strcmp: it gets the ASCII form too. |

**Choices hold 31 bytes**, the hero's name included: `0x020cb530` copies them to `+0x14` of a `0x34`-byte record with strcpy,
and a longer one runs over the next record's sprite pointer. v1.0 had four (events 93, 150, 153): a wild read in event 150,
which stops a console. `batches.py` lint checks it (`insert.CHOICE_BYTES`).

Verified: typed names, suggested names and the refusal of a used name on screen; names survive save and load.

## Names: 8 letters
A stored name has at most 15 bytes and 8 letters (keys on the name screen). This holds for the story members
(`myu0_fixed_db_030`) and the suggested names (`myu0_name_entry_007`) as well: the same boxes show them. A suggested name
must not equal a name in `myu0_name_entry_008` (names the screen refuses).

## Boxes
- `docs/boxes.tsv`: px per line and lines per text group, with the proof shot. `docs/box_limits.tsv`: the same per
  string, for groups whose strings go to different boxes (menus in the code, result pages, battle hints).
  `tools/batches.py` holds every English line to them; `tools/box_check.py` is the phase 5 gate.
- Measuring: warps and tours of the marker ROM with `--var DRAWLOG=1` log each drawn string with canvas and position;
  `tools/debug/measure.py RUNS --limits docs/box_limits.tsv` turns them into limits, `--missing` lists groups never
  drawn, `--shots DIR` picks a proof shot per group. A build with 44-column rulers (`build.py --marker --columns 44`)
  shows where the art of a panel ends; those edges are the tables `PANELS`, `SMALLER`, `FIELDS` in measure.py.
- Text past the edge of its canvas is cut, except in the daily report: there it leaves dirt at the right edge.
- Never drawn, so the row in boxes.tsv borrows a shot: `myu0_ScriptResource_007` (file never loaded),
  `myu0_fixed_db_031` (default party names, only stored), `myu0_name_entry_008` (only compared),
  `myu0_expl_006_detail` and `_007_detail` (placeholders). Not seen drawn: `myu0_expl_008_detail`, and `code_overlay12`
  (wireless exchange, black without a second console).

## Marker ROM
`python -X utf8 tools/build.py --marker`: every string is its number and a ruler as wide as the Japanese.
`python -X utf8 tools/marker.py find NUMBER` gives the string. No Japanese is drawn in 440 tours except the name
keyboards, whose keys are not numbered.

## For the translation (phases 6-7)
- **Numbers written over blanks.** In ResultPhase 021, 026-029 and 032 the code writes digits at fixed byte offsets of
  the string (`被害   ％`, `耐久値   ％`, `選択数残り  まで`, `Lv 5 → Lv 6`, `     kl`, `     m`). The blanks must stay at
  the same byte offsets (a full-width letter is two bytes), or the offsets in overlay 5 must move with the English.
- **Item names in lists** may be prefix + name + `＋N` (`%s%s＋%D`) in about 130 px: prefixes 48 px, names short. The
  game joins the two without a blank (func `0x02065194`, second format `%s%s` at `0x0209B58C`), so each English prefix
  (`DataBase.fbe/028`, field 0) ends in one: "Sharp ".
- Skill names (`DataBase/015` field 0) share an 80 px panel; the Japanese runs over it in 10 cases.

## Layout changes of phase 7 (verified on screen from cold boots)
| What | Where |
|---|---|
| Lists padded a name to N bytes with two-byte blanks (func `0x02047e34`, and four inline loops at `0x0206c9a0`, `0x0206ca18`, `0x0206ca84`, `0x020b6f04`). An odd-length English name cut one in half (stray signs), and columns moved with the letters. Both now pad by pixels, with blanks of 0-12 px (bytes `B0`-`BC`, glyphs in `font_en.py`). The routine lies at the start of the resident block. | `engine.py` PAD, `tests/test_resident.py` |
| Member list: the squad column is 7 blanks of 12 px instead of 12 spaces. | `engine.py` SQUAD_COLUMN |
| Mission list: mission at x 4; squads at 100 and 184 (rest, town defence); in the other rows columns at 4, 89 and 184. The row sprite's three lines moved. Only 72 px are left for a squad, so this list shows the leader's name without "'s Squad" (`leader_name`). | `engine.py` MISSION_LIST, `gfx_en.py` MISSION_LINES |
| Item lists (`0x0206c988`, `0206ca00`, `0206ca68`, `020b6f04`): prefix + item + `+N` reaches 34 bytes and 174 px. The name field of the 64-byte row record is 36 bytes (count and price moved behind it); a name wider than its column pushes them right. | `engine.py` ITEM_COLUMNS, `call_fix` |
| PAD copies a name whole up to 14 bytes (36 in the item list); the callers that cut it at the old width no longer do ("Laboratory", "Survey Inflow"). The building list's column is 10 bytes. PAD writes up to 15 bytes, so every buffer it gets needs that room: the building list's frame grew by 16 bytes. The equip candidate list (`0x020b6e90`) formats the item name at `sp` (64 bytes), not `sp+0x20` (32). Full-width digits (`+%D`) are measured by their glyph. | `engine.py` PAD_CUTS, EQUIP_NAME, `wide_px` |
| Name screen: Latin keyboard first, symbol keys blank, 8 cells on the wall. | `name_screen.py` |
| Daily report: building rows take 6-letter labels. | `engine.py` REPORT_DIGITS, `insert.py` REPORT_TEMPLATE |
| "Name's Squad" is built in 16-byte buffers (mission list, `0x0207919c`, party panels, two structs of overlay 10): the suffix is stored in 4 bytes with ligature glyphs (`font_en.py` LIGATURES), its gap 3 px for the 80 px party panel. | `insert.py` SQUAD_SUFFIX, `font_en.py` |

## Layout changes of phase 8 (verified on screen from cold boots)
| What | Where |
|---|---|
| Tight text: a string that starts with the byte `0xB0` is drawn with its letters 1 px closer. Used where whole names don't fit: mission rows, worn gear with "+5". | `engine.py` TIGHT |
| Wipe rectangles sized for the Japanese left ends of English lines behind, or cut labels: message box (224 px), bestiary (248 and 64 px), report, status and gear pages. `tools/cut_labels.py` finds labels cut by one. | `engine.py` MESSAGE_WIPE, BESTIARY_WIPES, STATUS_WIPES |
| Mission rows are "dungeon mission" for explorations too; button text starts at 13. The squad's mission box shows the dungeon alone on its first line, since the mission names its own kind. | `engine.py` MISSION_ROWS, MISSION_BOX |
| "Name's Squad" stands without "'s Squad" when the name is wider than 41 px (party panel) or the row (members list). | `engine.py` FIT_SQUAD |
| Gear comparison "110 > 110": the two strings are padded with 4 px spaces; the wide blanks `0xB0`-`0xBC` count as 0 px when the game centres. | `engine.py` COMPARE |
| Worn gear: the six rows of the gear page start at x 84 and go tight when wider than 164 px. | `engine.py` WORN_GEAR, GEAR_NAME |
| The level behind a skill's name (table `0x0209b6c0`) is " 1" to " 5", with the space in the string. | `script/code/arm9.json` |
| Missing-persons line: "Raid 1 defense: went missing", "Mana-Drain Pit: went missing", glued by the code from pieces. | `script/code/overlay06.json` |
| Percent signs: the game's printf takes "%" and the letter behind it as a code. Write a plain "%" in `script/`; where the Japanese has no such code the build stores the glyph `ﾀ`, drawn as "%". | `insert.py` PERCENT, `font_en.py` |
| Name columns of the report (`%-5S`): the game's sprintf pads to 13 px for every two bytes, with pixel blanks. | `engine.py` PAD_FORMAT, `pad_format` |
| Menu buttons: the plate is picked by the label's width in pixels and the label centred on it. | `engine.py` BUTTONS, `button_plate` |
| "Empty" in the party list and the Change Jobs list ("Change", one-line help). | `engine.py` EMPTY_LIST, `overlay06.json` |
| Message boxes: the script's box record holds the window kind at `+8` (2 = spiky shout box), the window the x of its lines at `+0x38` (8). A shout's lines start 3 px further in, its name plate and the plate's wipe stay (`tests/test_shout.py`: the lines must still end inside). The "A" mark is 6 px further right (cell data of CommonInterface 029-036, not the script). | `engine.py` SHOUT_LINE, `gfx_en.py` MOVES |
| Squad panel: traits have short names there only ("ATK↑"); two stand 38 px apart on a line. | `engine.py` SQUAD_TRAITS |
| Item panel (upper screen, x 64): a name wider than 171 px starts further left instead of leaving the frame. | `engine.py` TIGHT (`tight_text`) |
| Bestiary, items owned: the three names lay in stack buffers 16 bytes apart; now 32. `tools/runon.py` finds names that ran into the next text. | `engine.py` BESTIARY_ITEMS |
| Keyboard: the page label's box is two tiles wider ("ABC 123"); its green highlight still covers the old four. | `name_screen.py` TAB_ROWS |
| Injury line of the report: "Hurt 2, Critical 1, / Tired 2, Weak 1, / Missing 1 today!". The code breaks the lines itself and puts the spacer `ResultPhase/036:31` between; digits are written behind the spacer's two bytes, so it stays two bytes long. | `insert.py` SPACER |
