# Dun-Dam: Dungeons & Dam English translation

Unofficial English fan translation of **Dun-Dam: Dungeons & Dam** (ダン←ダム, Nintendo DS, Acquire, 2009): the source
text and tools that build the patch.

The translation is complete; see `docs/status.md`. This repository holds no game data you can play; you need your own
dump of the Japanese game. Releases hold an xdelta patch and its README, never a patched ROM.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue and story | English |
| Menus, item and monster lists, system messages | English |
| Title screen and graphics with text | Buttons, banners, cards and tutorial pictures in English; the title logo (which already reads "DUNGEONS & DAM") and the Acquire logo are unchanged |
| Credits | English |
| Name entry | Latin keyboard first, 8 letters; the kana pages are kept behind it |

Tested in DeSmuME; the opening, a town scene and the formation screens also in melonDS. Not tried on real hardware by
us. Start from a cold boot: a savestate from the Japanese game or from another build shows wrong text.

## Changes

- **v1.1**: fixed a freeze early in the prologue on consoles and strict emulators, which could also have happened at
  other text boxes; shortened four answer choices that were too long for the game's memory; two lines of dialogue
  corrected.
- **v1.0**: first release.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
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
#   (67108864 bytes, game code CDDJ, CRC32 5BB2F111, MD5 2afd1b782f5782541723c001ae5b931c,
#   SHA-1 198e890c4ca3c99873e246b0d3cbe10aea8b352e; the build refuses any other dump, see rom.sha1)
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
