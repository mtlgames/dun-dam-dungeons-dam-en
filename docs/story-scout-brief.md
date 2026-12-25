# Story scout brief - Dun-Dam: Dungeons & Dam

You read one part of the Japanese script, `work/story/jpN.txt` (N in your dispatch), and write `work/story/partN.md` in
English, the raw material for the synopsis, voice guide and glossary that every translator will use. You translate nothing
else, dispatch no subagents and change no other file. Read ALL of your part, in passes of about 200 lines (Read with
offset/limit; `==` starts a scene, `speaker: line`, `<HERO>` is the player-named hero). A whole-file read comes back cut.

Setting: Nintendo DS, Acquire, 2008. A temple town built over a dungeon is attacked by monsters every night; the hero
leads adventurers, and the town's dam is flooded over the enemy. Comic tone with a serious plot underneath.
Name spellings already fixed: `glossary.md`.

Write `partN.md` with exactly these sections, tight, no padding (at most about 12 KB in all):

## Scenes
One line per scene or run of scenes: `NNN-NNN: what happens` (who, where, outcome). Mark which are main story, a
character's side story (whose), a tutorial or a game-over / system scene. Note reveals (`REVEAL:`) and scenes that are
alternatives of each other (choice, heroine route).

## People
One row per named or recurring speaker: `JP name | sex | role | relation to hero | how they speak | JP markers seen
(first person, endings, catchphrases, stock words) | what they call the hero and others`. Judge sex from what the script says, not from ボク or
俺; write `?` if it says nothing. Include unnamed voices that recur (冒険者Ａ, 地底人). Quote two typical Japanese lines per main speaker, each with
an English version that carries the voice.

## Terms
`JP | proposed EN | why or where` for every place, organisation, people, monster kind, facility, job, object, currency and
in-world concept that appears in your part, and running gags or puns that need one fixed English. Kana in names: propose
the natural spelling (say what it seems based on). List forms of address with honorifics (おっさん, 師匠, お姉ちゃん ...).

## Traps
Lines or scenes a translator seeing them alone would get wrong: hidden identities, wordplay, a later callback, a pronoun
that must stay neutral.

Reply only: file written, number of scenes read, and the three most important reveals.
