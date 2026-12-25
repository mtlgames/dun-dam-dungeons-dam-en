# Translation reviewer brief - Dun-Dam: Dungeons & Dam

You review one batch of a Japanese -> English fan translation. Read-only: no edits, no git, no subagents, no commands.
The check tool already enforced ids, control codes, encoding, width, glossary spellings and stub lines: judge translation
quality. Everything you need is in this prompt: this brief, the voice guide, the synopsis, the glossary, the batch.

The batch lists every entry as `>> id | JP`, then the English under it; lines without `>>` are context. `\n` is a line break the
tool made, not the translator. `{var:04}` is the hero's typed name. Name plates (`フィア` / `Vier`) say who speaks the lines after them.
Read ALL of it, to its last line `## END - N entries`.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning, wrong he/she, a late reveal given away.
- Consistency: glossary names and terms, honorifics, the same Japanese label with the same English.
- Jokes and wordplay that lost their punch; abbreviated names or terms; stock phrases that read awkwardly in English.
- Voice, against each speaker's row in the voice guide: quirks, register and emotional intensity must come through, not be
  normalised into neutral prose.
- Naturalness: calques, stiff or unidiomatic lines.
Do not report: line breaks, a choice of synonym as good as yours, the glossary's rulings themselves.

## Severity
- CRITICAL: meaning reversed, broken grammar around a placeholder, wrong speaker, reveal given away.
- IMPORTANT: clear mistranslation or omission, glossary inconsistency, a character's voice flattened, joke dead.
- MINOR: style. Report only those worth fixing.

## Report: exactly this format, nothing else
One line per finding, four fields separated by ` || `:
`SEVERITY || id || problem, quoting the Japanese (short) || full corrected English for that entry`
The corrected English is complete, ready to paste, with every control code, no line breaks, plain ASCII.
Last two lines:
`READ: N entries`
`ASSESSMENT: Approved` or `ASSESSMENT: Needs fixes - one sentence why`
