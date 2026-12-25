# Graphics text survey

From a static sweep (`python -X utf8 tools/gfx.py sweep OUTDIR FILE..`, grey false colour) of sprite cells, raw
tiles, pictures, 3D textures and the four movies, plus the boot route. Path = file/leaf as `tools/fbe.py` numbers
them; `:n` is the cell. Readings are from grey renders: confirm each on screen when redrawing.

## To redraw
| Id | Source | Japanese | Where |
|---|---|---|---|
| G1 | `WMode.fbe/012` | 最初から, 続きから, 設定, 通信, 相手を募集する, 相手を探す, 戻る (each in several button states; loose tiles also in `WMode.fbe/007`) | title menu |
| G2 | `CommonInterface.fbe/019` | 所持金 | money bar |
| G3 | `CommonInterface.fbe/039` | 右手, 左手, 頭, 体, 足, 装飾 | equipment slots (:0-:5) |
| G4 | `CommonInterface.fbe/041` | 築ダム中 | dam-building marker |
| G5 | `CommonInterface.fbe/044` | 銃 | slot or weapon-type label |
| G6 | `CommonInterface.fbe/045` | ダム | banner |
| G7 | `CommonInterface.fbe/046` | unread (a short plate) | zoom in colour before drawing |
| G8 | `ResultPhase.fbe/012` | 負傷, 疲労, 重体, 衰弱, 不満, 行方不明 | unit status badges |
| G9 | `ResultPhase.fbe/013` | two characters, unread (日付?) | report header bar |
| G10 | `ResultPhase.fbe/014` | 獲得アイテム名, 総数, 入手数 | item report column headers |
| G11 | `ResultPhase.fbe/015` | 取得, 破棄 | item keep/discard badges |
| G12 | `TownObject.fbe/043` | name plates: フィア, ゴーチ, エルカ, エルア, アリサ, マリア, ダイド, クロヴェ, カーマット, マクサ, カージィ, グレン, メーネ, エーデル, オブリ, トリニティ, サヤノ (cells :2-:18; check :0, :1) | town name plates |

## Kept as they are
- Title logo ダン←ダム (title screen and opening movie): it carries the official English "DUNGEONS & DAM" (D8).
- Company logo 株式会社アクワイア (`TitleData.fbec`): a trademark.
- Already English: PUSH START, NEXT MESSAGE, LEADER, LevelUP, MAX, CRITICAL, MISS, stat arrows, Close, the
  copyright line, the movies' "Discharge!".

## Not covered by the sweep
`CharaCellData`, `WeaponCellData` (thousands of character and weapon frames), 4x4-compressed textures, and
pictures the sweep drew only as noise. Phase 8's tour and leftover-Japanese pass must look for these.
