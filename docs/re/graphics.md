# Graphics text survey

From a static sweep (`python -X utf8 tools/gfx.py sweep OUTDIR FILE..`, grey false colour) of sprite cells, raw
tiles, pictures, 3D textures and the four movies, plus the boot route. Path = file/leaf as `tools/fbe.py` numbers
them; `:n` is the cell. English and drawing rules: `docs/graphics-brief.md`; images in `gfx/`.

Sprite sets come as three leaves: `RNAN` animations, `RECN` cells, headerless tiles. **Transfer data** (offset at `+0x24` of
the RECN, verified): some sets keep only one cell in VRAM, and every cell's tile numbers count from its own offset in the tile
leaf (`gfx.transfers`). The first sweep missed this and saw cell 0 only; repeated on 2026-12-26 for CommonInterface,
ScriptResource, MiniMapData, ItemIconData, TestData.

## To redraw
| Id | Source | Japanese | Where |
|---|---|---|---|
| G1 | `WMode.fbe/012` :0-:20 | 最初から, 続きから, 設定, 通信, 相手を募集する, 相手を探す, 戻る (three button states each; loose tiles also in `WMode.fbe/007`) | title menu |
| G2 | `CommonInterface.fbe/019` | 所持金 | money bar |
| G3 | `CommonInterface.fbe/039` :0-:5 | 右手, 左手, 頭, 体, 足, 装飾 | equipment slots |
| G4 | `CommonInterface.fbe/041` | 築ダム中 | dam-building marker |
| G5 | `CommonInterface.fbe/044` :0-:27 (transfer) | 銃, 大砲, 刀, チャクラム, 短剣, 格闘, かご, 本, 弓, ツルハシ, 杖, ハンマー, ナベ, 槍, 長剣, 鏡, ルーペ, 花火, 医療キット, 盾, 頭, 体, 足, 装飾, 素材, 加工素材, 回復アイテム, 双盾 | item class label |
| G6 | `CommonInterface.fbe/045` :0-:38 (transfer) | 35 screen titles: ダム, 研究所, アイテム, 鍛冶 ... | banner at the top left of every shop and menu screen |
| G8 | `ResultPhase.fbe/012` :0-:5 | 負傷, 疲労, 重体, 衰弱, 不満, 行方不明 | unit status badges |
| G10 | `ResultPhase.fbe/014` | 取得アイテム名, 種類, 入手数 | item report column headers |
| G11 | `ResultPhase.fbe/015` :0-:1 | 取得, 破棄 | item keep/discard badges |
| G12 | `TownObject.fbe/043/000` :2-:18 | フィア, ゴーチ, エルカ, エルア, アリサ, マリア, ダイド, クロヴェ, カーマット, マクサ, カージィ, グレン, メーネ, エーデル, オブリ, トリニティ, サヤノ | town name plates |
| G13 | `DayPhaseData.fbe/004~11/000` | 達成度 | completion bar of the Bestiary (seen in a cold-boot shot on 2026-12-26; the first survey missed it, the file's other sprites hold no Japanese) |

## Kept as they are
- Title logo ダン←ダム (title screen and opening movie): it carries the official English "DUNGEONS & DAM" (D8).
- Company logo 株式会社アクワイア (`TitleData.fbec`): a trademark.
- Already English: PUSH START, NEXT MESSAGE, LEADER, LevelUP, L VUP, MAX, CRITICAL, MISS, stat arrows, Close, the
  copyright line, the movies' "Discharge!", the report header EXP (`ResultPhase.fbe/013`, G9 in earlier notes).
- `CommonInterface.fbe/046` (G7 in earlier notes) holds portraits, no text.
- Unused copies of redrawn tiles: background tile sets `WMode.fbe/007` (the buttons of G1) and `ResultPhase.fbe/010` (G8, G11).
  The screen maps that draw from them (`WMode.fbe/001`; `ResultPhase.fbe/001`-`007`) use none of those tiles, and with both
  sets overwritten in a test ROM (2026-12-26) the title's sprites didn't change, only its wall did.

## Not covered by the sweep
`CharaCellData`, `WeaponCellData` (thousands of character and weapon frames, most with transfer data), `BustUpCharaList`
(portraits), 4x4-compressed textures, and pictures the sweep drew only as noise. Phase 8's tour and leftover-Japanese pass must
look for these.
