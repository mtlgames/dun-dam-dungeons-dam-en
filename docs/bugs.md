# Playtester reports (release candidate, 2026-12-26)

Six agent playtesters (`docs/playtester-brief.md`): the opening from a cold boot, chapters 2-4, 5-8, 9-11, 12-14, and
the town, shops, tutorials and menus (chapters 15-18). Sessions in `work/playtest/`. No freeze, leftover Japanese,
garbled glyph or clipped box was found.

- [x] wording - event 39: Did's "what do you say?" -> "but should she?"
- [x] wording - 『新迷宮について』 titled two ways -> "About the New Dungeon" everywhere
- [x] wording - event 16: "little kids like you" -> "take to you"
- [x] wording - event 114: "To put it kindly" -> "Even generously"; "Master" -> "master"
- [x] wording - ending: "the companions" -> "the others"; "all question marks" -> "utterly lost"; line break after "..."
- [x] wording - ending: `"'...'"` shows three quote marks in a row - waived: the glossary's rule (『』 -> '...') marks the
      voice speaking from the jewel
- [x] wording - report: several facilities "is out of service" -> "Out of service:" and the list
- [x] wording - town defense ticker: "has entered Tavern" -> "has entered the Tavern"
- [x] text - Mystery Girl history: "0monsters" -> "0 monsters" (and adventurers, facilities)
- [x] wording - Depot footer: "In Depot" read as the number stored -> "Space"
- [x] wording - Guide menu "How to Flood", tutorial "How to Use a Water Release" - waived: the menu holds 72 px,
      "Water Release" is 73 px, and "flood" is a glossary form of 放水
- [x] wording - town map button says "Lab", other screens "Laboratory" - waived: D12, the 44 px map button
- [x] wording - exploration tutorial: "retreat", orders elsewhere "Fall Back" - waived: the original uses two words
      (撤退 withdraw at once, 後退 walk back to the entrance)
- [x] wording - event 87 report: a sentence runs over two pages - waived: the original splits it the same way

## Visual QA of the final build (Codex reviewer)

- [x] "Owned" ran over the materials table's frame -> "Have" again
- [x] ending cards with a lone last word ("went.", "them.") -> lines rebalanced
- [x] waived, as in the original (`work/qa/sheets_jp`): sword cursor over the keyboard tab above it; report lines whose
      building name the forced route leaves empty; placeholders run into the next word on forced `show_` pages
- [x] waived, not a fault: no opening quote on Chico's shout (the Japanese has only the closing one); "Beast Hair" and
      "Beast Fur" are two materials (体毛, 毛); the Guide highlight on a route that opens no entry

## Release candidate 1.1 (2026-12-28)

One scene per story chapter (events 5, 20, 39, 50, 65, 80, 93, 100, 112, 130, 143, 150, 153, 165, 185, 210) and four shop
scenes, 36 presses each with `play.py` on the final build, every finished page read; the opening (150 presses from a cold
boot), a town scene and the formation screens in melonDS. A sample, not the full playthrough v1.0's playtesters did: the
text of all other scenes is unchanged and was toured.

- [x] nothing found: no freeze, leftover Japanese, garbled glyph or clipped box
