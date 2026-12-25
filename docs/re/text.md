# Text: encoding, control codes, pointers, ranges, font

Code: `tools/fbe.py` (`tokens`), counts asserted by `tools/recon_check.py`. No earlier fan patch and no official
English release found (web search, 2026-12-25).

## Encoding (verified: every YMDH string decodes)
Shift-JIS (cp932), NUL-terminated, zero-padded to 16 bytes in YMDH. `\n` is a line break in MYU0 and code strings;
dialogue boxes in YMDH are one string per line, the speaker's name a string of its own.

## Control codes
Inside strings, starting with `ff`; they hold zero bytes. Lengths verified by decoding all strings; meanings are
guesses until seen on screen.

| Bytes | Length | Seen | Guess |
|---|---|---|---|
| `ff 00 XX 00` | 4 | 2,800+ | insert a variable; `XX`=04 is a name ("おや、{04}君"), 00/01 other values |
| `ff 01 XX 00 00 00` | 6 | 37 | a timed or styled prefix (`ff 01 03` opens battle barks) |
| `ff ff 00 00 00` | 5 | 5 | end of a `ff 00` styled span (ResultPhase) |

Also `%s`, `%d`, `%2d`, `%D` printf forms, and `[p]` (page break) in TuriTest.

## String storage and pointers
| Form | Where | Pointer | Amount | State |
|---|---|---|---|---|
| `YMDH` table: u32 count, u32 table offset (16), u32 0; u32 offsets from the leaf start | EventScriptPack, CharaScriptPack, ShopScriptPack, DataBase, Ending, ResultPhase, NPhaseDgnGrpRes | 32-bit offset, table order = string id | 771 tables, 24,471 strings | verified |
| `MYU0` with a string pool: fields are u32 offsets counted from byte 16; pool follows the records | ExplanationData (help, 6 fields a record), DataBase/007 009 015 028, NameEntryData, CharaScriptPack/000, EventScriptPack/000, ResultPhase, ScriptResource/007, TuriTest | 32-bit offset | 39 tables with Japanese, about 3,470 strings | verified layout; which fields are shown is a guess |
| `MYU0` fixed-width name at record byte 0 | DataBase/000 002 003 008 010-013 017 029-033 | none | names of up to 18 bytes; field width to be measured (phase 4) | layout verified |
| C strings in ARM9 and overlays 5, 6, 10, 12 | system messages, menus, mission help | absolute u32 (`0x02......`) in literal pools and tables | 244 strings with kana, 240 with a direct pointer | verified |

The four without a direct pointer: the hiragana and katakana sets at ARM9 `0x8e006`/`0x8e0c6` (guess: the name
entry keyboard) and two strings in overlay05 near `0xf060`. The code scan needs two kana, so kanji-only labels in
ARM9/overlays (築ダム, 神殿) are not counted: phase 4 must walk pointers for them.

`effectAiPack` (AI33) holds editor names, not shown text (guess). `TuriTest` is the fishing minigame (guess).

## Where the text is
Dialogue: EventScriptPack (about 147,500 characters; lines up to 17 full-width), CharaScriptPack (25,000),
ShopScriptPack (17,000). Data and help: ExplanationData, DataBase (12,000 in YMDH plus tables). Ending: credits and
ending lines. Total well over 200,000 Japanese characters.

## Font
`FontData.NFTR`: 12x12 2bpp glyphs with per-glyph widths (HDWC), CMAPs for `0x20`-`0xDF` (ASCII and half-width
kana) and Shift-JIS ranges. Verified from the file; whether the renderer uses the widths is phase 5's question.
