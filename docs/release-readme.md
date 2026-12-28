# Dun-Dam: Dungeons & Dam, English translation v{VERSION}

Unofficial English fan translation of **Dun-Dam: Dungeons & Dam** (ダン←ダム, Nintendo DS, Acquire, 2009).

This zip holds a patch only. You need your own dump of the Japanese game. Please don't share patched ROMs.

## What is translated

| Part | Status |
|---|---|
| Dialogue and story | English |
| Menus, item and monster lists, system messages | English |
| Graphics with text (buttons, banners, cards, tutorial pictures) | English; the title logo and the Acquire logo are left as they are |
| Staff roll | English |
| Name entry | Latin keyboard first, 8 letters; the kana pages are still there behind it |

## How to patch

1. Check your dump. It must be exactly:

       {BASE}

2. Apply the `.xdelta` file in this zip to it with any xdelta3 patcher, for example Delta Patcher, or:

       xdelta3 -d -s "your dump.nds" DunDam_EN_v{VERSION}.xdelta "Dun-Dam (English).nds"

3. The patched file is:

       {PATCHED}

Start the game from its title screen (a cold boot). Savestates made with the Japanese game, or with another version of
this patch, keep the old code in memory and will show wrong text. Normal in-game saves are fine.

## Notes

- Tested in DeSmuME; the opening, a town scene and the formation screens also in melonDS. Not tried on real hardware by us.
- A typed name of 8 wide letters ("WWWWWWWW") loses the "'s Squad" after it in narrow lists.
- The green highlight on the name screen is slightly narrower than its page label.

## Changes

- v1.1: fixed a freeze early in the prologue on consoles and strict emulators, which could also have happened at other
  text boxes; shortened four answer choices that were too long for the game's memory; two lines of dialogue corrected.
  Thanks to KaroNiko for the report.
- v1.0: first release.

## Credits

Dun-Dam: Dungeons & Dam is (c) 2009 Acquire Corp. This project is not affiliated with them. The translation and tools
were made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
