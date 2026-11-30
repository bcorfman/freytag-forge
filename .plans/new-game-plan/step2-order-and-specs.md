# Step 2: order and notes for specs

Part of [the new game plan](../new-game-plan.md).

**Order of the rest, with estimates (Codex tokens):**

| Order | Work | Estimate | Actual |
|---|---|---|---|
| 1 | Groups and `containers_to_open` (World) | 60 to 100k | **59k**, done |
| 1, alongside | Audit E0, E1 and E14's first slice: one stand-in per must-not rule against the existing tests, then a task for the gaps (and the E1 bug). E2 to E5 build on E0 and E1 | 40 to 80k | **137k** (two attempts), done: over, because 89 rules were untested |
| 2 | E2 name binding | 60 to 90k | **399k** (rounds 11, 13, 14), done |
| 2, alongside | **E10a done, 170k; E10b not started.** E10 pacing to the adopted [fun.md §4](../outcome-prototype/fun.md) ([ladder row](../outcome-prototype/tdd.md)); tests do not hard-code the bounds. The estimate predates the review's rule changes and is likely low: re-estimate before building | 80 to 130k | |
| 3 | E3, **split into three tasks**: the transaction on a copy with private prose; names and changes, with reach and engine-added opens; the record and the [scorer state reader](../outcome-prototype/scorer-world-state.md) | 150 to 300k | |
| 4 | E4 fixed refusal; E5 discovery and near miss | 50 to 80k; 80 to 120k | |
| 5 | E9 repair, fallback, call limit | 80 to 150k | |

The owner was told 540 to 950k for everything but item 1's first line, and that I would stop and say so before going over. **Used so far against that total: 137k.** E10's line is likely low (above).

**Settle in the specs, before building:**
- **Any rung that adds model text (E5, E6, E9, E10b, E11, TR2):** each line states when it is sent ([rules](instruction-trimming.md#rules-for-every-line-added-later)).
- **E5a done, 2026-11-30** (round 51a, passed on attempt 1, **94k** against 60 to 90k): offers, opaque handles, the two discovery lines, refusal of unoffered handles; an offered handle is still refused as `discovery_not_built`. Full run, nightly included: 6179 passed, 34 skipped, 4 expected failures; ruff clean. **E5b next.** Notes for its brief: review and near-miss modules of their own; the review request carries prose plus delivery, the scene, fact handles and the offered condition; `parse_review_reply` exists; `PieceRecord` already has `discovery`, `review`, `deliveries` and `cues`; the scorer needs `review_saw_delivery` (so the fake model's log must keep the review request), must read handles from `record.offered`, and must fail B02 and B07 first; grant through `SelectedRevealResolver` with an empty command.
- **E5b done, 2026-11-30** (rounds 51b and 51c, **337k** against 100 to 180k, limit 540k): every eligible clue is offered (largest offer: 6 at K2; at scene entries 5, in 1B), a chosen one is granted after a review call, and the near-miss helpers exist. 51b failed one hidden case (the scorer called a missed delivery "unscored"); 51c fixed it and added the T11 end-to-end and near-miss spacing tests my first check had not enforced. Full run: 6187 passed, 34 skipped, 4 expected failures; ruff clean. T11 passes end to end; T12 and T26 need E9's second call. The near-miss hint is not sent or recorded until E9.
- **E9 done, 2026-11-30**, **658k** against 150 to 250k (limit 750k): E9a, the fallback line (round 52a, attempt 1, 135k); E9b, repair and the call limit (round 52b failed, 282k; fix round 52c passed, 242k). Full run: 6198 passed, 34 skipped, 4 expected failures; ruff clean. [Rulings](../outcome-prototype/contract.md#e9-rulings). Also fixed 1B's goal ("Josephines"). **Known faults:** (1) the worker did not restructure the turn: `draft_turn.py` repairs by rerunning itself with stand-in model calls. **Restructure it before E8** (not in Step 2). (2) When a repair asks again for a denied discovery, the near-miss hint was sent but its cue is not recorded; fix it in E10b's round.
- **Before-push checks, 2026-11-30, passed:** the story-gap rules give the same results as on `main` for every transition, incident and the six placed beats (ignoring line numbers); the pairwise carry matrix matches `main` (290 entry states, 0 stuck, same searches and turns).
- **E5 estimate, 2026-11-30:** E5a 60 to 90k, E5b 100 to 160k ([rulings](../outcome-prototype/contract.md#e5-rulings)). The earlier 80 to 120k was for E5 as one task without review or scorer work. Later, apart from E5: write `earn_when` for `h_r1`, `c_r1` and `d_r1`.
- **E5, checked 2026-11-30:** `earn_when` is already a story field, and `k_sl_1a_b_r0` has a sentence, so T11 and T12 need no story edit. `k_sl_1a_h_r1`, `c_r1` and `d_r1` still lack one, as the contract's story-data list says (add with the story CLI). T12 (denied, then redrafted) and T26 (two unusable reviews) need a second call, which E9 owns: E5 needs a stopgap ruling. The draft parser is given no opportunity handles yet.
- **E3, closed destination:** `World.move` already opens a closed container that something is moved into or out of, for **any** mover and without saying so (probed 2026-11-28). `containers_to_open(actor, box)` is `()` when the closed box is itself the destination, so "put it in the box" passes reach and the box then opens silently: no `engine_added` mark, no published line, and no repair when someone else does it. E3 needs its own rule for a closed destination (and for a closed source), applied before it calls `move`.
- **E3:** the engine opens containers only for a change `by` the player character; anyone else is repaired. The turn record needs an `engine_added` mark on a change. Decide what E3 does with a reply that has `additions` or `commitments` before W5 and E6 exist (for example a named repair reason). E3 is proven when the full-path scorer passes T01 and fails B01, B03 and B04.
- **E2:** what can be seen is a `World` query; what the player knows stays in `storygame`.
- **Shared once:** a fake model-call seam that plays a case's `calls` and writes the scorer's call log, transport errors included (E3, E5, E9). In every engine rung's check, an import scan showing the new modules never call what the [contract](../outcome-prototype/contract.md#isolation) forbids.
- **Second story** (ladder rule 6): the lighthouse fixture is at `tests/fixtures/stories/lighthouse-keeper`. L01 needs the contract's copy with `earn_when` and placements, made with the story CLI.
- **Every check:** two-sided stand-ins and one per must-not rule, reading why each test failed; for rule-shaped queries, also a randomized comparison.
- **Before reusing the audit grader:** six stand-ins in `grader/audit/rules_audit.py` still add made-up values to an allowed list instead of switching the rule off (`e1_kind_enum`, `e1_commitment_kind_enum`, `e1_answers_enum`, `e1_changes_match_enum`, `e1_discovery_met_enum`, `e1_caused_by_enum`). All are caught today, but a fair new test using another value would fail the check, as happened to the role rule in round 10.

- **E10 code shape** ([review](../outcome-prototype/pacing-review.md), "Rule changes that need more than a table"): needs the scene's history of entity, field and value changes, each fact's origin, pre-play actors, paid-off told apart from `closed_empty`, the authored beat schedule for the one-turn lookahead, and checkpointed cue history. The quiet count stays per piece; stalls and the cue are per typed line.
- **E11:** the turn record's thread events lack `lapsed`; adding it changes E0.

**E4:** built; its query, `World.fixed_in_view`, reads a created thing's mark in either stored shape ([record](e4-rounds-35-37.md)).

**Later:** not another billed wording screen. Preserve the raw screen evidence. Keep the working runtime available while this isolated alternative is tested. Revisit the README only after the replacement demonstrates persistent creativity, meaningful choices and fewer stalls within the agreed limits.
