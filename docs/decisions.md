# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D7 come from the owner's standing answers for unattended runs (2026-12-25).

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-25 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-25 | Romanization source for names | official, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-25 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-25 | Abbreviations | engine work first (default), abbreviate | Skill default: full names and terms, engine work before shortening. |
| D5 | 2026-12-25 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards). The Japanese logo stays only if it has no official English version. |
| D6 | 2026-12-25 | Specs and plans | need approval, pre-approved | Pre-approved; go through every checkpoint without asking. Never create a GitHub release or change the repo's visibility. |
| D7 | 2026-12-25 | Review agent; existing saves | - | `antigravity:gemini-4-neon-high` through the skill's `review_agent.py`. No saves provided: build the debug tool. |
| D8 | 2026-12-25 | Title logo ダン←ダム and the Acquire company logo | redraw, keep | Keep both (unattended default under D5): the game's logo already carries the official English "DUNGEONS & DAM"; 株式会社アクワイア is a company mark. |
| D9 | 2026-12-26 | Length of typed names | 5 letters as in the original, 8 | 8 letters (unattended default under D4): 5 is too short for English names, and 8 is what every name box and the save record hold. |
| D10 | 2026-12-26 | Font | the game's own font made proportional, a new font | The game's own font (unattended default): same look, its text layer already draws proportional widths, no new licence. |
| D11 | 2026-12-26 | カーマット: the staff roll writes "Carmctt" | Carmctt as printed, Carmatt | Carmatt everywhere, staff roll included (unattended default): a typo nobody could read aloud. All other staff-roll spellings stay (Vier, Did, Ela), per D2. |
| D12 | 2026-12-26 | Facility names on 44 px map buttons | abbreviate, wider buttons, short full words | Short full words, the same in dialogue (unattended default): Clinic (養生所), Depot (倉庫), Lab for Laboratory. |
| D13 | 2026-12-26 | Ela's fake-out before the reveal (event 041, line 139) | breathy and flirtatious like the Japanese, startled slapstick | Startled slapstick (unattended default): Ela looks like a child, so the line isn't played as sensual. Reviewers keep asking for the first; the answer stays no. |
| D14 | 2026-12-26 | Name keyboard | Latin page only, Latin first with the kana pages kept | Latin first (tab "ABC 123"), katakana and hiragana kept behind it (unattended default): removing them takes nothing Japanese off the default screen. The Latin page's symbol keys are blank: a symbol takes two bytes of the name. |
| D15 | 2026-12-26 | Mission list: dungeon (81 px), mission (92 px) and "Name's Squad" (82 px) don't fit 256 px | shorten "Mana Source Hunt" and others, show the leader's name alone | The leader's name alone in this list (unattended default): mission and dungeon names stay whole and match the dialogue. |
| D16 | 2026-12-26 | Injury line of the daily report (reported / they say) | keep "reported!" on a line of its own, end with "today!" | "Hurt 2, Critical 1, Tired 2, Weak 1, Missing 1 today!" (unattended default): with all five counts the longer ending took a fourth line, and the box has three. |
| D17 | 2026-12-26 | Labels no full word fits: a squad's traits (panel 80 px, two on a line), the count column of the depot and loot tables (19 px) | wider container, smaller type, short forms | Short forms as a flagged last resort (unattended default): "ATK↑", "DEF↑", "MATK↑" ... in the squad panel only (the skill pages keep "Attack Up"), "Qty" for 数 ("Use" was wrong over loot). Also "Building Lv" for the facility level. |
| D18 | 2026-12-26 | Last screen: the original writes "2009 AQUIRE" | as printed, corrected | "2009 ACQUIRE" (unattended default): the staff roll itself ends with ACQUIRE; same rule as D11. |
| D19 | 2026-12-26 | Review agent from phase 9 on (replaces D7's review agent) | antigravity, codex | `codex`: the harness names it for this run, and it wins over D7. |
| D20 | 2026-12-26 | Title in the console's menu (NDS banner) | stay Japanese, English | "Dun-Dam / Dungeons & Dam / ACQUIRE" in all six language slots, the Japanese one included (unattended default under D5). |
| D21 | 2026-12-27 | Publish v1.0 | - | The owner asked to publish, then clean up: repo public, GitHub release v1.0. Lifts D6's ban for v1.0 only; ask before any later release. |
| D22 | 2026-12-28 | Publish v1.1 (fix for issue #1) | - | The owner: "Yes, release v1.1", only if the phase 8 and 9 checks pass. Push, GitHub release and the reply on issue #1; the issue stays open, no hardware test is claimed, other sites are left alone. For v1.1 only; ask before any later release. |
