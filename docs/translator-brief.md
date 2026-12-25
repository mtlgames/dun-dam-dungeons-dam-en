# Translator brief - Dun-Dam: Dungeons & Dam (Nintendo DS, 2008)

You translate part of the Japanese script into English for a fan patch. A comic, warm strategy RPG: a town defends itself
every night against monsters from the mine by flooding them with its dam, with a serious family story underneath.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself, by reading and writing: no machine-translation scripts, no subagents.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file comes back cut.

## Read first
1. `docs/style-reference.md` - voices, approved pairs, fixed lines.
2. `docs/synopsis.md` - plot, who is who, late reveals. Never give a reveal away before its scene.
3. `glossary.md` lines 1-40 (rulings, style rules), then `build/terms_<batch>.txt`: the binding terms of each batch.
4. For event batches, the notes of the scouts who read the whole script: `work/story/partN.md`, sections "Traps" and the
   scenes you translate (part1: events 1-48, part2: 49-95, part3: 96-138, part4: 139-211, part5: CharaScriptPack = C,
   ShopScriptPack = S). Their proposed spellings are superseded by `glossary.md`.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`, in story order. `limit` is pixels per line x lines (a letter is about
5-6 px, so 224px x3 is about 3 lines of 38 letters). Speaker names are already translated and are not in the batch.
`{var:04}` is the hero's name. A speaker's name stays attached to narration that follows: Japanese with 「」 is speech, without is
narration (or system text).
One sentence may run over two entries (two boxes): make the pieces read in sequence.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--`, `~`.
**Do not break lines in message boxes** (`...line`, `...narration`, descriptions): write the text in one piece, the tool wraps it.
Write `\n` (backslash n) only in fixed layouts of more than one line, or where a pause must start a new line.

## Validate
`python -X utf8 tools/batches.py check <batch>` from the repo root; fix every reported id until it prints OK.
Dry run: `python -X utf8 tools/batches.py fit "text" --id ID`. "N lines, the box draws 3" means: shorten the wording.
Don't twist a good sentence to satisfy a glossary row that hits the wrong word: report it as `GLOSSARY: id - why` and find
wording that passes for now.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes).
- Keep the speaker audible, per style-reference: the register markers (じゃ/のう, ぜ/ねぇ, わよ/かしら, ～です～, っ！) must turn into
  English devices, not vanish. A line any speaker could have said is a mistake.
- Natural spoken American English, contractions. No calques ("It can't be helped", "As expected of", "I'll do my best!" for
  every 頑張る). Vary the interjections: あ, えっ, うーん are not always "Ah", "Eh", "Hmm".
- 「」 -> "...". When 「 opens in one entry and 」 closes in a later one, do the same with ". 『』 -> '...'.
- Honorifics stay on names: "Macsa-san", "{var:04}-kun". Titles are translated (young master, my lady, Elder, Dr. Did).
- Names and terms exactly as in the glossary, full words, never abbreviated to fit. If nothing full fits, keep the meaning and report
  `LONG: id`.
- Copy every control code; singular-safe pronouns and no a/an right before a name or `%s`.
- Pronouns: who is he, she or it is in the synopsis. For unnamed people the notes mark `?`, avoid the pronoun.
- Choices (`...choice` boxes) are one line, `A. `/`B. ` kept.

## Tables and menus (batches with `code_`, `myu0_`, `ymdh_db_`, `ymdh_result_`, `ymdh_night_` boxes)
- Short label boxes: Title Case nouns, short verbs. The same Japanese gets the same English everywhere (Yes, No, Back, Cancel, OK).
- **Numbers written over blanks** (`myu0_result_*`: `被害   ％`, `耐久値   ％`, `選択数残り  まで`, `Lv 5 → Lv 6`, `     kl`): the code writes digits at fixed
  BYTE offsets; a Japanese or full-width character is 2 bytes, ASCII is 1. Keep each run of blanks at the same byte offset and
  length: pad the English label with spaces before the blanks to the byte length of the Japanese label. If the label does
  not fit in those bytes, keep the blanks after a shorter true word and report `LAYOUT: id`.
- Skill texts in `DataBase/036`, `037`, `038` are lines 1, 2, 3 of one description, cut mid-sentence, and rows are shared: the
  batch notes which rows go together only by their order. Make each row a phrase that reads well alone and in sequence.
- Leading and trailing blanks of the Japanese must be kept as a blank at that side.
- Suggested names (`myu0_name_entry_007`): at most 8 letters, a plain romanisation or the English word they stand for; no two alike.

## Mistakes from earlier batches
- Facility names are lower case in running dialogue and narration (the smithy, the depot, the clinic, the tavern), capitals only in menus, tutorials and unlock messages.
- Cries and gasps are English: no "Uuh", "Fweeeh", "Ugyah", "Hwah", "Kyui". Crying is "Sniff", "Waaah"; a shriek is "Eek!", "Eeep!".
- 溺れた of someone who lived: "nearly drowned" / "were drowning", never "drowned".
- A speaker who uses the listener's name (「{var:04}が正しい」) says "you" in English; one who talks of an absent person does not.
- No doubled vocative ("{var:04}-kun, my boy") where the Japanese has one.
- Match every quote mark: a line whose 「 closes in a later box stays open in English too.
- American English: no "Well done, you!", "Best ever, today too!".

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`, `LAYOUT: id - note`,
`GLOSSARY: id - note`.
