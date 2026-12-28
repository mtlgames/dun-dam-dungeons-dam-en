# QA in the emulator: how to run it again

Everything goes to `work/qa/` (gitignored). `python -X utf8 tools/qa_check.py` proves the result (phase 8's check).

`S` is the skill's `scripts` folder (`"$(python tools/skill.py)/scripts"`). After a build:

1. `python -X utf8 tools/tour.py` plays all 647 scripts and shoots every message page and choice (`work/qa/tour`).
2. `python -X utf8 tools/menutour.py --jobs 6` runs every route of `tools/debug/menus.tsv` from cold-boot states
   (`work/qa/menus`). Routes on the original, for comparison: `--rom "rom/Dun-Dam - Dungeons & Dam.nds" --out
   work/qa/menus_jp`.
   Both tours load `tools/debug/nullread.lua` and fail on an access through a null pointer: a console stops there, DeSmuME
   does not (issue #1). `python -X utf8 tools/debug/melon.py ROM --exe melonDS.exe --out DIR --keys ...` plays a route in
   melonDS, which stops like the console; play the opening there before a release.
3. `tools/qa_cover.py --missing`, `tools/cut_labels.py`, `tools/runon.py`, `tools/ink_check.py`, `tools/gfx_seen.py`: text
   coverage, labels cut by a wipe, names cut or run together by a small buffer, centred labels, redrawn sprites.
4. `python -X utf8 tools/qa_sheets.py`, then the reviewer:
   - `qa_gate.py init work/qa/manifest.tsv work/qa/sheets work/qa/graphics --glob "*sheet*.png" --build build/dun-dam_en.nds`
   - `qa_gate.py todo work/qa/manifest.tsv work/qa/verdicts --out-dir work/qa/chunks --size 40`
   - `vqa.py codex work/qa/chunks/chunk_*.txt --verdicts work/qa/verdicts --brief
     docs/visual-qa-brief.md --glossary glossary.md --batch 8 --jobs 8` (about two hours for all sheets; not with
     `--jp`: pairs shrink the sheets and the reviewer calls the menus unreadable)
   - Compare a flagged sheet with the same one in `work/qa/sheets_jp` before changing anything: most reports were the
     original's own behaviour (listed in the brief). A false alarm gets an `ok` line with its reason in a verdict file that
     sorts after the reviewer's.

## What was forced, not reached by playing
A real string in a real box, but at a moment or in a place the game would not show it:

| Routes | How |
|---|---|
| `full_*`, `jobs`, `dismiss` (`full:`) | RAM filled by `warp.lua` STRESS: widest names, level 28, all gear at "+9", all jobs |
| `plus5_*` | the same with gear at "+1" to "+5" |
| `late_*` (`late:`) | story step, buildings and dungeons poked (PROGRESS) |
| `sweep_*`, `all_*` | a table getter hands the screen other rows than it asked for |
| `show_*` | strings drawn in the dialogue box: wireless menus (need a second console) and texts whose moment no route reaches |
| `poke:` | the save-error screens, the mission kinds of a squad, missing members |
| `shopmenu:` | menus of facilities that are greyed out in the poked town |
| `cell_*` | redrawn sprites: the animation setter hands out the next label of a set (`cells:`, `plates`), or the report's record of hurt members is filled (`hurt`) |

Strings nothing ever reads have a reason in `docs/text_unshown.tsv`, redrawn sprites that no route shows in
`docs/gfx_unshown.tsv`.
