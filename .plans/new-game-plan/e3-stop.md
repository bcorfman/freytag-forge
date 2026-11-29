# E3 stop and the cap after it

Part of [the new game plan](../new-game-plan.md).

### E3 stop (2026-11-29)

| Round | What | Result | Codex tokens (estimate) |
|---|---|---|---|
| 19 | The scorer reads world state | **failed**, two attempts. The worker re-made its saved failing run after the code. With a real one, my cases found two kinds of bug: a correct "nothing was created" result failed, and checks with missing saved states passed | 240k (80 to 150k) |
| 20 | Fix, starting from round 19's files; the check makes the failing run itself | **failed** on one repository architecture test: a private `World` read already in round 19's code. My spec did not tell either worker to run that test | 129k (50 to 80k) |
| 21 | Replace that one private read | passed; full suite 5858 passed, 26 skipped; Worldkeeper 248 | 17k |

**State reader:** 386k against 80 to 150k. It passes every case, term and missing-evidence check I have; its code is more tangled than it needs to be.

**Used: about 1.287 million of 1.6 million; 313k left.** E3 has used 386k of my 450k stop, and the next task (100 to 180k) would pass it.

| E3 left | Estimate |
|---|---|
| The transaction on a copy with private prose, and the fake model seam | 100 to 180k |
| Names, changes, reach, engine openings and the clarification | 100 to 180k |

**Fixed in round 22 (was an open fault in a repository test):** `test_state_bad_examples_have_pairs` writes B01 backwards (it reveals the card and checks `hidden`). The row means the clue is granted while the card stays hidden, so `holder(Michelle's memory card, Kristin)` must fail with `wrong_holder`. My hidden cases show the scorer fails that term when the card is not held; the repository does not prove B01. Fix it in the next task that touches the scorer, before E3 claims B01.

For the next specs: tell the worker to run `tests/test_architecture_boundaries.py`, and have the check make the failing run itself (round 20's way). The E3 rulings and the stopgap for a rejected piece are [dated in the contract](../outcome-prototype/contract.md#e3-rulings). The state reader's keys and reasons are in the round 19 spec ([retired](../../docs/retired-code.md)).

### After the E3 stop (owner, 2026-11-29)

| Owner's words | Recorded as |
|---|---|
| "Record that I'm raising the cap, and that I'm not stopping step 2." | The 1.6 million cap is being raised. No amount was given with this. Step 2 is not stopped |
| "Set to 2.5 million" | **The cap is 2.5 million Codex tokens**, with about 1.287 million used and 1.213 million left. No E3-only limit was given, so it covers all of step 2 and the Scene 1A story work, as before |

Still in force, since nothing said otherwise: the report after E3. **My E3 stop, reset from the new cap:** 700k more, about 1.99 million in all; I report then even if E3 is unfinished. Neither message asked for a build, so none was started.

What the cap has to cover (estimates at face value; some tasks have run two to five times over, others under): used 1.287 million; E3 left 200 to 360k; E4 and E5 130 to 200k, E9 80 to 150k, E10b 150 to 250k. That is **about 1.85 to 2.25 million to finish those rungs**, before any overrun and without the remaining Scene 1A story work (officer's list, photo rule, `wants` and `feeling`), which also counts against the cap. The request-building work no rung owns is not estimated.
