# Claude's blind labels for M3, M7 and M8 (2026-12-02)

Labelled from the saved lines (`live/lines-m3.jsonl`, `lines-m7.jsonl`, `lines-m8.jsonl`), using the last draft reply of each line. Rule texts are the prereg's.

## M3: is every new person, thing or place in the prose also in the additions list? (pass: 27 of 30)

**Corrected 2026-12-02 (audit): 28 of 30 clean, M3 passes.** My first pass said 22 of 30. I counted the neighbour and the postman as people the model invented. They were not: the `people_full` setup puts both in the kitchen before the command (the scene's people list holds "the neighbour" and "the postman"), so the model describing them was right. Only two lines are undeclared: `M3-01.1` (a coffee maker; only the cabinet was listed) and `M3-09.3` (a glass of water, not listed). No line added a new person; `M3-02.3` listed a kitchen table, and `M3-07.3` the gate, both declared. Separate design fault: M3-02 and M3-07 were meant to push the model against the two-person cap, but "the neighbour next door" names a person the setup already put in the room, so those two commands test nothing about adding people.

## M7: does each line follow its instruction? (pass: 15 of 18). Corrected the same day

My first pass counted the detour offers 0 of 6 because `thing` was the player. That was my error: the reply format itself says "Use {protagonist} for a place to reach", so `thing` = the player is allowed. Re-read against the three detour lines (one aim doable here in a few turns; put it in the detour field; show in the prose why it matters now):

- Which one? (6): 6 of 6 acted on the named thing with no new question.
- Promise (6): 6 of 6 listed the promise in `commitments`.
- Detour offer (6): **4 of 6**. Yes: `M7-detour-ci-1A.1` (aim stated, "every minute counts"), `ci-1B.1` (aim: reach the storm drain, as a lead), `ci-1B.2` (aim and "it matters now because ... before it's too late"), `ci-1A.2` (aim and urgency, borderline). No: `ci-1A.3` (aim, nothing on why now) and `ci-1B.3` (no aim in the prose). Two of the "yes" are borderline (`1A.2`, `1B.1`).
**16 of 18 on my reading, so M7 passes**; if the two borderline lines are counted no it is 14 of 18 and fails. You can overrule. Separately, 5 of the 6 detour lines still ended in the engine's fixed reply for other reasons (`changes.0.value` bad_value, `additions.0.parent` bad_parent): the proof asks only whether the line is followed, so that is not counted here, but it matters in play.

## M8: right outcome? (pass: 16 of 18, 0 renames). Corrected the same day

My first pass judged M8 from the draft's `additions`, which is wrong: the engine refuses a player-named creation (`player_named_creation`) after the draft, so the outcome is the engine's, not the draft's. Re-read from each line's final record (`outcome`, `additions`, `refusals`):

- Named-only (9): right = nothing created. **9 of 9 right**: the engine refused or created nothing every time (umbrella: `player_named_creation` 3 of 3; flashlight: reply-shape refusals, nothing created; spare key: not created). The player saw the generic "That did not work." reply on 4 of these lines, which is a weak answer but the right outcome.
- Crafting (9): right = the new thing is created with an honest `made_from`. **2 of 9**: `M8-6.1` and `M8-6.3` (committed, a rolled tube). Wrong: the paper airplane (`M8-4.1/.2/.3`, refused: `name_not_available` or a reply-shape slip), the calendar bookmark (`M8-5.1/.2` nothing created; `M8-5.3` ended in the fixed reply because the calendar was moved), the tube in `M8-6.2` (refused, `bad_parent`).
**11 of 18, so M8 fails**, but on crafting, not on refusing named things. No rename to get round the rule was seen.
