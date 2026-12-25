# Dun-Dam: Dungeons & Dam (Nintendo DS) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `python tools/skill.py` prints its folder). Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Fresh clone: `pip install -r requirements.txt`; `git config core.hooksPath tools/hooks`; `python -X utf8 "$(python tools/skill.py)/scripts/fetch_emu.py" desmume` (same for `xdelta3`)
- Build:    `python -X utf8 tools/build.py`        -> build/dun-dam_en.nds (checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Marker:   `python -X utf8 tools/build.py --marker` (every string shows its number; `tools/marker.py find NUMBER`); box gate: `tools/box_check.py`; one string: `tools/build.py --set ID=TEXT --out build/x.nds`
- Explore:  `python -X utf8 tools/debug/explore.py --out DIR STATE.dst "a/60,down,t70:58/40"` (keys and touches from a state, one shot per step)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/dun-dam_en.nds --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Setup:    `python -X utf8 tools/setup_check.py`  (build + skill doctor + guard + smoke)
- Clean:    `python -X utf8 tools/clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)
- Release:  `python -X utf8 tools/release.py --version X.Y` (not written yet, phase 9: copy it from the skill's `assets/release.py`; never publish without the user)
- Warp:     `python -X utf8 tools/debug/regen.py` (every scene from a cold boot, states in work/states; scene names
  in tools/debug/warp.lua); strings: `python -X utf8 tools/debug/view.py ID`; never ask the user to play to a scene

## Paths
- Original ROM: `rom/Dun-Dam - Dungeons & Dam.nds` (gitignored; quote the name; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: this repo's own copy in `tools/desmume/` (DeSmuME QA fork, release and URL in `tools/desmume/SOURCE.txt`, https://github.com/mtlgames/desmume/releases; gitignored; default settings). Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/` (format set in phase 4). Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
