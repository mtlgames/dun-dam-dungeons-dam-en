# Dun-Dam: Dungeons & Dam English translation

Unofficial English fan translation of **Dun-Dam: Dungeons & Dam** (ダン←ダム, Nintendo DS, Acquire, 2009): the source
text and tools that build the patch.

Work in progress; no release yet. See `docs/status.md`. This repository holds no game data you can play; you need your
own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue and story | Not started |
| Menus and system messages | Not started |
| Title screen and graphics with text | Not started |
| Credits | Not started |

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English (not extracted yet). Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/dun-dam-dungeons-dam-en
cd dun-dam-dungeons-dam-en
pip install -r requirements.txt
# copy your dump to: rom/Dun-Dam - Dungeons & Dam.nds
#   (67108864 bytes, SHA-1 198e890c4ca3c99873e246b0d3cbe10aea8b352e; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/dun-dam_en.nds
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Acquire's and is included only so the
translation can be checked against it. Dun-Dam: Dungeons & Dam is (c) 2009 Acquire Corp.; this project is not affiliated
with them. Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
