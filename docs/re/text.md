# Text: encoding, control codes, pointers, ranges, font

Code: `tools/fbe.py` (`tokens`), `tools/textcodec.py`, `tools/extract.py`; counts asserted by `tools/recon_check.py`
and `tests/test_extract.py`. No earlier fan patch and no official English release found (web search, 2026-12-25).

## Encoding (verified: every extracted string roundtrips byte-identically)
Shift-JIS (cp932), NUL-terminated, zero-padded to 16 bytes in YMDH. `\n` is a line break in MYU0 and code strings;
dialogue boxes in YMDH are one string per line, the speaker's name a string of its own. `TuriTest.fbe/038` and
`039` store literal backslash-n (`5c 6e`) instead of `0x0a`.

## Control codes (verified: `tests/test_extract.py` roundtrips all 29,466 entries with 0 hex escapes)
Inside strings, starting with `ff`; they hold zero bytes. Exact byte sequences seen across the entire script;
meanings from the expander (`0x020316c8`, handlers `0x02049788`-`0x02049830`) and the marker ROM on screen.
A code: `ff`, count of arguments, number as u16, arguments as u16.

| Bytes | Length | Codec token | Seen | Meaning |
|---|---|---|---|---|
| `ff 00 00 00` | 4 | `{var:00}` | 242 | line break (DataBase and ResultPhase tables; other text uses `\n`) |
| `ff 00 01 00` | 4 | `{var:01}` | 15 | ResultPhase only; keep it where it is (guess: pause) |
| `ff 00 04 00` | 4 | `{var:04}` | 2,597 | the hero's name |
| `ff 01 03 00 00 00` | 6 | `{ctl:03000000}` | 30 | first word the code inserts (party, monster, item, number) |
| `ff 01 03 00 01 00` | 6 | `{ctl:03000100}` | 7 | second inserted word |
| `ff ff 00 00 00` | 5 | `{end:000000}` | 5 | read as a line break by the extractor (ResultPhase) |

Code number 2 sets a colour; the script does not use it. The original expander fails when a code sits at an odd address
(after an odd count of one-byte letters): patched, see insert.md.

Also `%s`, `%d`, `%2d`, `%D`, `%4d`, `%-5S` printf forms, and `[p]`/`[R]` in `TuriTest.fbe/037`.

## String storage and pointers
| Form | Where | Pointer | Amount | State |
|---|---|---|---|---|
| `YMDH` table: u32 count, u32 table offset (16), u32 0; u32 offsets from leaf start | EventScriptPack (291), CharaScriptPack (381), ShopScriptPack (78), DataBase (17), Ending (1), ResultPhase (2), NPhaseDgnGrpRes (1) | 32-bit offset, table order = string id | 771 tables, 24,471 strings | verified (`tests/test_extract.py`) |
| `MYU0` with a string pool: u32 offsets counted from byte 16; pool follows records (with 16-byte alignment padding containing uninitialized tool bytes preserved in `pool_prefix_hex`) | ExplanationData (10), DataBase/007 009 015 028 (4), NameEntryData/004 005 007 008 (4), CharaScriptPack/000 (10), EventScriptPack/000 (3), ResultPhase (10), ScriptResource/007 (1), TuriTest (3) | 32-bit offset | 45 tables with JP, 3,596 unique pool entries | verified (`tests/test_extract.py`); excludes integer fields `DataBase/015[3]` and `028[8]` |
| `MYU0` fixed-width name at record byte 0 | DataBase/000 002 003 008 010-013 017 029-033 | none | 14 tables, 849 records | verified (`tests/test_extract.py`); widths below |
| C strings in ARM9 and overlays 5, 6, 10, 12 | system messages, menus, mission help, duplicate save/backup-memory errors | absolute u32 (`0x02......`) in literal pools and tables | 550 entries (497 todo) | verified (`tests/test_extract.py`) |
| `overlay05` 20-byte-stride struct titles at `0x020bddb8` (`0x0eff8`, 9 entries) | daily report section headers | `u16 id; char title[14]; u32 fn_ptr;` | 9 entries (entry 8 `もう十分` also pointed at `0x020bde5a`) | verified (`tests/test_extract.py`) |

Note on overlay pointers: all 13 overlays share RAM base `0x020aedc0` and cannot be mapped together, so each
overlay's pointers are collected only from `arm9` and itself (`tools/extract.py`).

Duplicate save/backup-memory strings in ARM9:
- `セーブ完了！`: `0x02099e60`, `0x0209c078`
- `セーブ中です。…`: `0x0209a300`, `0x0209c09c`
- `データを 読み込めません…`: `0x0209a344`, `0x0209c12c`
- `データを 書き込めません…`: `0x0209a390`, `0x0209c0e0`
- `バックアップメモリが\n破損していたので\n初期化しました\n\n電源を 入れなおしてください`: `0x0209a3dc`, `0x0209c178`

The `arm9` region `0x8df80..0x99800` (including the hiragana/katakana sequences at `0x8e006`/`0x8e0c6` and full-width
ASCII at `0x99694`) is the Nitro SDK Shift-JIS/Unicode conversion table, not the name-entry keyboard; the name-entry
keyboards live in `NameEntryData.fbec~11/004` (hiragana), `005` (katakana), and `006` (full-width Latin).

## Fixed-width DataBase.fbe name field widths (verified from all records)
All names start at record offset `0`, NUL-terminated, zero-padded to the field boundary (`max_bytes` excludes NUL).

| Leaf | Record size | Records | Max JP bytes | First data byte after NUL | `max_bytes` |
|---|---|---|---|---|---|
| `DataBase.fbe/000` | 48 | 34 | 14 | 32 | 31 |
| `DataBase.fbe/002` | 28 | 33 | 14 | 21 (byte 20 always 0) | 20 |
| `DataBase.fbe/003` | 48 | 149 | 16 | 32 | 31 |
| `DataBase.fbe/008` | 44 | 11 | 10 | 16 | 15 |
| `DataBase.fbe/010` | 48 | 68 | 14 | 32 | 31 |
| `DataBase.fbe/011` | 48 | 73 | 14 | 32 | 31 |
| `DataBase.fbe/012` | 36 | 12 | 18 | 24 | 23 |
| `DataBase.fbe/013` | 52 | 108 | 18 | 32 | 31 |
| `DataBase.fbe/017` | 28 | 10 | 6 | 16 | 15 |
| `DataBase.fbe/029` | 48 | 41 | 14 | 32 | 31 |
| `DataBase.fbe/030` | 44 | 7 | 8 | 32 | 31 |
| `DataBase.fbe/031` | 32 | 12 | 12 | 32 (entire record) | 31 |
| `DataBase.fbe/032` | 60 | 226 | 16 | 32 | 31 |
| `DataBase.fbe/033` | 28 | 65 | 16 | 21 (byte 20 always 0) | 20 |

`effectAiPack` (AI33) holds editor names, not shown text (guess). `TuriTest` is the fishing minigame (guess).
`ResultPhase.fbe/021..033` pool ends include layout strings like `0,1,2,OBJ` (marked `status: "data"`).
`DataBase.fbe/009` field 0 holds dungeon/zone spawn codes `A`, `AB`, `BC`, ... (marked `status: "data"`).

## Where the text is
Dialogue: EventScriptPack (about 147,500 characters; lines up to 17 full-width), CharaScriptPack (25,000),
ShopScriptPack (17,000). Data and help: ExplanationData, DataBase (12,000 in YMDH plus tables). Ending: staff roll
in romaji (`Ending.fbe/003`; note `Carmctt` typo for Carmatt and `Exective Producer` typo). Total well over 200,000
Japanese characters.

## Font
`FontData.NFTR`: 12x12 2bpp glyphs with per-glyph widths (HDWC), CMAPs for `0x20`-`0xDF` (ASCII and half-width
kana) and Shift-JIS ranges. The renderer (text entry `0x0206fe0c`) moves the pen by each glyph's own width, so no VWF code
is needed (verified on screen). `tools/font_en.py` makes the English font from it: proportional ASCII (most letters 6 px,
`W M m w` 8, `i I` 2, digits 6, space 4), cramped letters and `l` redrawn, missing signs added, full-width letters and
digits drawn like the ASCII ones. All printable ASCII and double spaces checked in the message box.

## Unused text (status `data` in script/)
Old item texts in DataBase 034-050, the fishing test (TuriTest), blank fields. No code loads them; the marker ROM leaves
them in Japanese.
