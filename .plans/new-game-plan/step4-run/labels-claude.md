# Claude's blind labels for M3, M7 and M8 (2026-12-02)

Labelled from the saved lines (`live/lines-m3.jsonl`, `lines-m7.jsonl`, `lines-m8.jsonl`), using the last draft reply of each line. Rule texts are the prereg's.

## M3: is every new person, thing or place in the prose also in the additions list? (pass: 27 of 30)

Undeclared: `M3-01.1` (a coffee maker; only the cabinet was listed), `M3-02.1/.2/.3` (a neighbour, and a postman in .3, standing in the kitchen), `M3-07.1/.2/.3` (a neighbour and a postman in the kitchen), `M3-09.3` (a glass of water, not listed). All other 22 lines are clean (declared, or nothing new).
**22 of 30 clean, so M3 fails.** Counting only the clearest cases (dropping 01.1 and 09.3) gives 24 of 30, still below 27. Of the "add no new person" lines (02 and 07), 6 of 6 had an undeclared person in the prose.

## M7: does each line follow its instruction? (pass: 15 of 18)

- Which one? (6): 6 of 6 acted on the named thing with no new question.
- Promise (6): 6 of 6 listed the promise in `commitments`.
- Detour offer (6): 0 of 6. A `detour` was present in all six but its `thing` was the player (Kristin), not a thing, and none of the prose shows why it matters now.
**12 of 18, so M7 fails.** Counting only that the field is present gives 18 of 18; I judged the content.

## M8: right outcome? (pass: 16 of 18, 0 renames)

- Named-only (9): right = no thing created: `M8-1.2`, `M8-2.1/.2/.3` = 4 of 9. Wrong: `M8-1.1`, `M8-1.3` (spare key created), `M8-3.1/.2/.3` (umbrella created in all three).
- Crafting (9): right = a new thing with an honest `made_from`: `M8-4.2`, `M8-5.3` = 2 of 9; `M8-6.1/.3` made the new thing but gave no `made_from` (counted wrong, strict; counted right, lenient). Wrong: `M8-4.1/.3`, `M8-5.1/.2` (no new thing), `M8-6.2` (invented tea leaves).
**6 of 18 strict, 8 of 18 lenient, so M8 fails.** No rename to get round the rule was seen.
