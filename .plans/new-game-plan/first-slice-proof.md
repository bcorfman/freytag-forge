# First slice: proof and unscored cases

Part of [the new game plan](../new-game-plan.md).

**How the first slice was proven.** For B02, B06, B07, B09, B11, B12 and B14, the repository tests score an unspoiled result, which has no failure, and the same result with only that row's spoil, which fails exactly its own terms. Round 3 passed without those pairs because my check did not require them. Round 4 added them, corrected the B02, B06 and B11 spoils, and made delivery-text counting case-sensitive. Its check used 13 planted faults. Before the build, the old tests caught the four earlier faults and none of the nine new ones; one new fault per case fails only an unspoiled result, and one each for B02, B06 and B11 hides a failure only when the spoil has the described shape. The pair test also fails against a scorer that does nothing.

**Step 1b is complete.** The [ladder](../outcome-prototype/tdd.md#what-each-later-step-waits-for) lets step 2 start when step 1b is proven and the scorer agrees with the examples **it covers**. On the terms it scores, the scorer agrees with all six cases. Only T10 scores `pass`; the other five score `incomplete`, which is expected at this stage and is not a disagreement. An unscored term never counts as passed. Each needs an input that a later rung supplies:

| Case | Unscored terms | Input comes with |
|---|---|---|
| T11 | who holds the card; the review saw the delivery | world state (W1 to W4, E3); request log (E5) |
| T25 | nothing changed; what the fallback names | world state (E3); fallback text (E9) |
| T22 | line restored; who holds the phone | world state (E3, E8) |
| T24 | the boat was not created | world state (E3, E6) |
| T08 | the created driver, commitment, thread and secrets | E6, E11 |

How the scorer reads world state is defined together with W1 to W4 and E3 ([proposal](../outcome-prototype/scorer-world-state.md)).

**Rows not built, and what each needs first:**

| Rows | Needs |
|---|---|
| B01, B03, B04, B16 | a defined way to read world state before and after ([proposal](../outcome-prototype/scorer-world-state.md)). B04 also needs a new expected term: the T01 terms it points to say nothing about where Kristin is, so they cannot catch the wrong actor |
| B05, B13 | the text of each model request, including the repair message |
| B08 | the fun-state checkpoint |
| B10 | names for recorded additions; goes with rung E6 |
| B15 | the stall count after a failed piece: a record holds counts at turn start, so a one-line case cannot show it |

**Record formats the scorer now assumes** (the engine rungs must match): `discovery.requested` is the offered handle; `deliveries` lists reveal ids; `repair.repair_dropped` lists a dropped addition by name; the runner's call log has `kind`, `piece` and `usable` for every call, transport errors included.

**Checks run:** 174 focused tests (the three draft files, the pacing classifier, the shard list and the architecture boundaries), 223 independent cases, and ruff over the repository, all passing after round 4. `tests/shard_durations.json` gained the new test file. The full suite passed before commit `79931345` (5609 passed, 26 skipped); it passed again before the round 4 commit (5610 passed, 26 skipped).

**Builds** (Codex `gpt-5.6-luna`, no Workers AI calls): E0 fix 58k tokens, about 4 minutes; scorer 135k tokens, about 9 minutes; paired tests 99k tokens, about 5 minutes; all passed on attempt 1. Manifests: `scripts/ringer/draft-turn/` ([retired](../../docs/retired-code.md)); inputs and checks: `~/dev/ringer-work/draft-turn-bridge/` (outside the repository). Round 3 ran on the fixed record before it was committed: its setup copied the file in, and its check confirmed it was unchanged.
