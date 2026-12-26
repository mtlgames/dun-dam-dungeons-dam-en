# Visual-QA reviewer brief - Dun-Dam: Dungeons & Dam (DS), English

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- The original ROM's sheets (`work/qa/sheets_jp/`, same ids, menus only) and `glossary.md`.

## Judge
The sheets show the Nintendo DS's two screens. `dialogue_*` sheets are message boxes at double size, each under its
script and page number; `menu_*` sheets are whole frames, one per key press, in reading order.

An `issue` is any of:
- Japanese still visible (kana or kanji, in text or drawn into a picture);
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- a label covered or cut by a number, a cursor or an icon covering a letter; two choices joined on one line or under
  one cursor; a page whose first row is blank; text left over from the previous entry or page (a name plate or line end
  not erased, a stray dot); a list line cut at an edge; Japanese pixels left beside English;
- a list whose entries open a detail view with no opened entry on the sheet or on another sheet of the same menu;
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report. Say which tile (row and
column, or the page number), quote the text, and say what is wrong. Judge only what you can see: wording and style were
reviewed before, so a line you would have phrased differently is `ok`.

Standing non-bugs, `ok`:
- text still typing out (a sentence that stops in the middle of a box with no "A" button at the lower right), a box
  mid-fade or mid-scroll, a cursor caught mid-blink, a screen sliding in or half drawn, a black or blank screen between
  two screens;
- a map or scene still loading after a warp;
- anything identical in the original's sheet;
- dialogue sheets show the same town picture behind every scene, or none, and speakers with no portrait: the tour runs
  the scripts out of their place;
- a sentence that goes on from one box to the next box, also in the middle of a sentence when the next tile continues it;
- a line that starts or ends with `"`: speech stands in quotes as in the original, sometimes over two boxes;
- "..." of any length, "~" for drawn-out words, and spellings of a speaker's accent ("wooork", "Whaddaya", "Nyah");
- the name keyboard's kana pages: kept on purpose, the last page has Latin letters. The title logo;
- the lists `menu_sweep_*`, `menu_show_*`, `menu_event_titles` and `menu_quote*` hand the screen other table rows than it asked
  for, so that every string is seen once in a real box: a title, picture, category, speaker or number that does not match the
  text beside it is `ok` there. Overflow, cuts, garbage and Japanese still count;
- `menu_full_*` and the shops started with full lists: members are all named MWMWMWMW (the widest name possible), items
  have "+9", the depot says a negative number is "In Depot" (it holds more than its size on purpose);
- a wide squad leader's name stands alone where shorter ones read "Macsa's Squad";
- letters set closer than usual in the skill lists and in long mission rows;
- `menu_cell_*` hand a screen the wrong label on purpose (title buttons, the banner at the top left, name plates in the
  town, "Medical Kit" over other items), so that every redrawn label is seen once: plates that stand in odd places or run
  off the screen are `ok`. The lettering itself still counts;
- `graphics_*` sheets are close-ups at three times the size of one redrawn label each, under its number and English: only
  the label in the middle counts, whatever is cut at the edges of the close-up. The label may be the highlighted, dimmed or
  greyed state;
- `menu_jobs`, `menu_dismiss` and `menu_full_*`: levels, points and lists filled in memory, impossible numbers are `ok`;
- `menu_tutorial_*`: small screenshots inside the tutorial pictures are drawn at reduced size and hard to read. Japanese in
  them still counts;
- compared with the original and the same there: dark speckles over the "Options / Members / Back" popup; the sword cursor
  and its sparkle over the last letters of the chosen button; "Attack by 2." of a curse's description below the panel's
  edge; "Quality100" without a gap; a skill's description box left empty, or "None" on every line; the tavern's menu with
  "Buy"; " has developed!" without a building; a first list row that is blank; a loot type that crosses the column line
  before the number; the name plate missing on the second box of a speech; one line of narration on the box's second row;
- "Tired" and "Upset" side by side without a gap (three states at once are rare), "Processed Material" in two small lines,
  the NEXT button over a tutorial picture, an item row without a real item ("Faber", "Base Max", "Display Max");
- a line half covered by the message box of a tutorial ("Exploring: 1" then looks like "Exploring* 1"), the header "Mission
  Details" over the mission list, the ATK tab's place, "%5S" in menu_show_* sheets, a quote that begins or ends on another page,
  the last tile of a route while a line is still being typed, "Heavy Synth Leather" (ruled), the Japanese in the company logo;
- a one-word last line in a description, a name's honorific or a price on a line of its own;
- a description's last letter close to the panel's right edge, as long as the whole letter can be read;
- "*" or "Macsa" in place of a name, a number or a building in `menu_show_*`, and "%-6S" there: the strings are shown
  without the values the game would put in;
- the same shot twice in a row, and a key press that changed nothing.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
