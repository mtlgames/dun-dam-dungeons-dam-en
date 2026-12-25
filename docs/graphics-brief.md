# Graphics brief - Dun-Dam: Dungeons & Dam (Nintendo DS)

You redraw Japanese text drawn as sprites in English: every row of "To redraw" in `docs/re/graphics.md`. All drawing is yours;
no subagents, no emulator, no commits. Read files over ~4 KB in parts.

## Read first
`docs/re/graphics.md`; `tools/gfx.py` (cells, transfers, cell_images); `tools/leafcache.py` (`leaves(name)`: unpacked files, fast);
`glossary.md` (names). `docs/fonts.md` (the game's own font; only fonts with a free licence may be added, with a row there).

## Build
1. `tools/gfx_en.py`:
   - `texts` in `gfx/texts.tsv`: `file/leaf<TAB>cell<TAB>Japanese<TAB>English<TAB>style`.
   - `python -X utf8 tools/gfx_en.py draw [--sheet DIR]`: for each row remove the Japanese lettering (restore the plate, bar or button
     behind it from the art itself: neighbouring clean pixels, other cells of the set, symmetry) and letter the English in the same
     colours, outline, shadow and position; save colour-INDEX images `gfx/en/<file>_<leaf>_<cell>.png` (mode P with the real palette where you
     find it, so they look right), and comparison sheets JP over EN at zoom 3.
   - `leaves()` returning `{leaf path as leafcache names it: function(old tile bytes) -> new tile bytes}` made from `gfx/en/`: it writes
     each object's pixels back into its tiles (mind transfers, bit depth, hflip/vflip, tiles two cells share). The size of the leaf stays
     the same. This is what `tools/insert.py` `rebuild(name, data, new)` takes; don't edit the build, the controller wires it.
2. `tests/test_gfx.py`: writing the ORIGINAL cell images back gives byte-identical tiles; after the English is written back, `gfx.cell_images`
   shows exactly the images of `gfx/en/`; every row of `texts.tsv` has an image; cells without a row are unchanged.
   Fast: a few seconds.

## English
| Set | English (full words; cell order as in graphics.md) |
|---|---|
| WMode/012 | New Game, Continue, Options, Wireless, Host a Session, Find a Session, Back (each three cells, same text) |
| CI/019 | Funds |
| CI/039 | R. Hand, L. Hand, Head, Body, Feet, Accessory: write "Right Hand" / "Left Hand" if a narrow letter fits 60 px |
| CI/041 | Dam Works (two lines or one, the arrow stays) |
| CI/044 | Gun, Cannon, Katana, Chakram, Dagger, Fist, Basket, Book, Bow, Pickaxe, Staff, Hammer, Pot, Spear, Longsword, Mirror, Loupe, Fireworks, Medical Kit, Shield, Head, Body, Feet, Accessory, Material, Processed Material (two short lines or narrow letters), Recovery Item, Dual Shields |
| CI/045 | by the Japanese of each cell: ダム Dam, 研究所 Laboratory, アイテム Items, 鍛冶 Smithing, 養生所 Clinic, 倉庫 Depot, 名前 Name, 成長 Growth, 精錬 Refine, 酒場 Tavern, 装備 Equipment, 報酬 Reward, 合成 Combine, 鍛冶屋 Smithy, 神殿 Temple, 捜索願 Missing Notice, 収穫 Haul, ダム高延長 Raise Dam, 流入路探索 Survey Inflow, 放水口開発 Improve Outlet, 水路整備 Improve Channel, 築ダム Dam Works, ダム内部 Inside the Dam, 雇用 Hire, 購入 Buy, 除籍 Dismiss, 生産 Forge, 隊員一覧 Members, 通信選択 Wireless, 転職 Change Jobs, 投資 Invest, 売却 Sell, 百科事典 Encyclopedia, 品質回復 Restore Quality, 魔物録 Bestiary, 隊員情報 Member Info. The original has a big first letter: keep that look. Two lines are fine (the cell is 64x32). LVUP stays. |
| Result/012 | Hurt, Tired, Critical, Weak, Upset (32x16 cells), Missing |
| Result/014 | Item Name, Type, Amount |
| Result/015 | Keep, Drop |
| Town/043 | the names of `glossary.md`: Vier, Gorch, Elca, Ela, Alisa, Maria, Did, Crove, Carmatt, Macsa, Carzii, Glen, Mohne, Eder, Obre, Trinity, Sayano |

If a word does not fit at a readable size (lower-case letters at least 5 px high), say which and the shortest full wording you'd accept; never
abbreviate silently.

## Check
Read every comparison sheet at zoom 3: each letter readable, same colours, centred or left-aligned as the original, nothing left of the
Japanese, no hole in the plate. Then the tests.

## Report (your final message)
Rows done; rows not done and why; what you were unsure of; files written.
