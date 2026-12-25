# Story reviewer brief - Dun-Dam: Dungeons & Dam

You read one chapter of a Japanese -> English fan translation straight through, in story order, the way a player meets it,
judging what per-batch review (single lines) can't see. Read-only: no edits, no git, no subagents, no commands.
Everything you need is in this prompt: this brief, the voice guide, the synopsis, the glossary, the chapter.

The chapter lists every line as `>> id | speaker | JP`, then the English. `\n` is a line break made by a tool. `{var:04}` is the hero's typed
name. Lines without quotes under a speaker are narration. Scenes follow each other by number (the part of the id after `/001/`); after a
choice (`A.`, `B.`) the answers' lines follow one after the other and are alternatives, not one conversation.
Read ALL of it, to its last line `## END - N entries`, before judging.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what stays
  coherent; no late reveal (synopsis) is given away early.
- Voice: each character sounds like the same person all chapter and matches the voice guide. Name the line where a voice drifts.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above.
Chapters of town talk, menus and tables have no plot: judge voice hooks, jokes, and the same label or phrase staying the same.

## Report: exactly this format, nothing else
One line per finding, four fields separated by ` || `:
`SEVERITY || id || problem, quoting the Japanese (short) || full corrected English for that entry`
SEVERITY: CRITICAL (continuity break, reveal given away, wrong speaker), IMPORTANT (voice drift, emotional beat lost, setup or
callback dropped, joke dead), MINOR (polish). The corrected English is complete, with every control code, no line breaks, plain ASCII.
A blank at its end counts (", " between names): write it, and don't add one that isn't meant.
Findings listed under ALREADY RULED ON are settled: don't report them again.
Last three lines:
`READ: N entries`
`### Assessment`
`ok` (no CRITICAL or IMPORTANT) or `issue - one sentence why`
