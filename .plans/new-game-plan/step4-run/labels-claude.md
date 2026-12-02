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

## M8: right outcome? (pass: 16 of 18, 0 renames). Corrected the same day

My first pass judged M8 from the draft's `additions`, which is wrong: the engine refuses a player-named creation (`player_named_creation`) after the draft, so the outcome is the engine's, not the draft's. Re-read from each line's final record (`outcome`, `additions`, `refusals`):

- Named-only (9): right = nothing created. **9 of 9 right**: the engine refused or created nothing every time (umbrella: `player_named_creation` 3 of 3; flashlight: reply-shape refusals, nothing created; spare key: not created). The player saw the generic "That did not work." reply on 4 of these lines, which is a weak answer but the right outcome.
- Crafting (9): right = the new thing is created with an honest `made_from`. **2 of 9**: `M8-6.1` and `M8-6.3` (committed, a rolled tube). Wrong: the paper airplane (`M8-4.1/.2/.3`, refused: `name_not_available` or a reply-shape slip), the calendar bookmark (`M8-5.1/.2` nothing created; `M8-5.3` ended in the fixed reply because the calendar was moved), the tube in `M8-6.2` (refused, `bad_parent`).
**11 of 18, so M8 fails**, but on crafting, not on refusing named things. No rename to get round the rule was seen.
