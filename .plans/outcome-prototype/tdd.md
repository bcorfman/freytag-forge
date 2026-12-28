# Test-first ladder: prove each small feature before building on it

Status (2026-11-28): **stopped on the owner's word**; the new budget cap is approved ([plan](../new-game-plan.md#resume-here)). W1, W2, W3, W4, W9 and part of W8 are proven, groups and opening included, and so are E2 and E10a. E3 is done (2026-11-29; one exception to rule 1, below). An audit found 89 must-not rules of E0, E1 and E14's first slice with no repository test; all are tested since `5f8184e9`. E10's rules changed with the adopted [pacing review](pacing-review.md).

| Rung | State |
|---|---|
| E1 reply parsing | **proven** (`storygame/runtime/draft_reply.py`); 36 of its first 38 tests are in the failing run saved before the code; 2 rows changed during the retry, and were checked afterwards: all 38 fail against an accept-all stand-in. Every must-not rule has since been tested, and an invalid `points_to` no longer refuses a reply |
| E0 turn record | **proven** (`storygame/runtime/draft_record.py`): nested entries are named and refuse unknown keys and position-only forms. A cue needs only the ids its kind uses. The fields E10a added are tested too since round 15 (14 rules, each shown to fail a test when switched off) |
| E14 scorer, first bad examples | **first slice proven** (`storygame/runtime/draft_scorer.py`: B02, B06, B07, B09, B11, B12, B14, each paired with an unspoiled result). E14 as a whole is complete only after E12 ([plan](../new-game-plan/first-slice-proof.md)). 2026-12-01: B01, B03, B04 and B16 have state tests too, and B05, B08, B10, B13 and B15 have real-run pairs ([record](../new-game-plan/e14-finish.md)). All 32 cases score a clean pass; T04 expects a refused attempt under the [owner's ruling](../new-game-plan/e14-finish.md#ruling-the-player-naming-a-thing-does-not-create-it) |
| W1 to W4, W9 | **proven**, every must-not rule tested ([build record](../new-game-plan/world-rung-build.md#world-rung-build)) |
| W5 | **proven** (`World.create_batch`, 2026-11-30; [record](../new-game-plan/step3-order-and-specs.md#build-record)) |
| W6, W10 | **proven** (`worldkeeper/memory.py`, 2026-11-30). The once-per-scene limit on the remembered detail is the engine's |
| W7, W8 | **proven** (`World.add_connection` and the full round trip, 2026-11-30) |
| E2 name binding | **proven** at the binder level ([build record](../new-game-plan/e2-e10a-build.md#e2-and-e10a-build)); T04 and T05 end to end wait for E3, E6 and E9 |
| E3 one-command transaction | **proven**, rounds 22 to 28 ([record](../new-game-plan/e3-rounds-22-26.md)): T01 and L01 pass end to end. **Exception to rule 1:** the tests for names, changes and reach (task 3a) were written after the code; run afterwards on the earlier code, 21 of 137 turn and record tests fail, all on assertions |
| E5 discovery and near miss | **proven** (E5a, E5b and E9, 2026-11-30; [record](../new-game-plan/step2-order-and-specs.md#step-2-order-and-notes-for-specs)): T11, T12 and T26 pass end to end |
| E9 repair, fallback, call limit | **proven** (2026-12-01, with E8): T06, T12, T13, T23, T24, T25, T26 and T28 pass |
| E6 inventions | **proven** for things, people and groups (2026-11-30; [record](../new-game-plan/step3-order-and-specs.md#build-record)): T02, T03, T07, T09 and T24 pass end to end. T08 waits for E11 (its promise) |
| E7 warnings | **proven** (2026-12-01; [record](../new-game-plan/step3-order-and-specs.md#build-record)): T19, T20, T29, T30 and T31 pass end to end. T10 has a promise and waits for E11 |
| E8 compound line | **proven** (2026-12-01; [record](../new-game-plan/step3-order-and-specs.md#build-record)): T14, T15, T17, T18, T21, T22, T23, T27 and T28 pass. E9 is proven with it |
| E11 threads and promises | **proven** (2026-12-01; [record](../new-game-plan/step3-order-and-specs.md#build-record)): T08, T09 and T10 pass with fake record runs; the ledger-choice fallback of the remembered detail is not built |
| E12 fun state restore | **proven** (2026-12-01; [record](../new-game-plan/step3-order-and-specs.md#build-record)): the named go-back test and T20 pass with a save and load |
| E13 detour | **retired 2026-12-12, no longer counted**; was proven (2026-12-01; [record](../new-game-plan/step3-order-and-specs.md#build-record)): a created place is entered and left, and a detour with a stake is won, runs out, is left or gives way to the planned route, with fake replies |
| E10a pacing counters | **proven** ([build record](../new-game-plan/e2-e10a-build.md#e2-and-e10a-build)) |
| E10b cue choice | **proven** ([record](../new-game-plan/step2-order-and-specs.md#step-2-order-and-notes-for-specs)): fake record runs and runs through the turn |
| All other rungs | not started |

Details: [the plan's Resume here](../new-game-plan.md#resume-here). Source: [new-game-plan.md](../new-game-plan.md).
Contract: [contract.md](contract.md). Fun design: [fun.md](fun.md). Test data:
[transactions/](transactions/README.md).

Owner requirement: use TDD to prove that smaller new or revised features work in isolation before
building major features around them.

Fun mechanisms are rungs like any other. Each is proven in the same layer and at the same time as the
turn mechanics it belongs to. There is no later fun pass.

## The rule for every rung

A rung is **proven** only when all of these hold:

1. Its test was written first and was seen to **fail for the stated reason** before any code change.
   A test that passes on the first run proves nothing new: find out why before going on.
   **Both sides are tested** (added 2026-11-28; owner: "you also must test things that must not
   happen"). Every rule about what must **not** happen has its own test, seen to fail on an assertion
   against a stand-in that does the forbidden thing. Run the tests against a stand-in that refuses
   everything and one that allows everything, then against one that breaks each must-not rule alone.
   The check reads why each test failed: a setup or type error does not count.
2. The test passes with the smallest change that does the job.
3. It runs alone: no network, no model, no live Worker. Engine rungs use fake replies or fake records.
4. Each refusal case also checks that **nothing changed**: facts, turn count, fun state and published
   text.
5. The tests that already passed still pass (Worldkeeper: 152 on 2026-11-28).
6. No rule names a player verb or a story word. A rung that touches the shared engine is also shown on
   a second story. A rung that reads an optional story field is also shown with the field missing.
7. The focused tests finish within 90 s. The full suite runs once, after the candidate is stable.

**Nothing starts until every rung it depends on is proven.** A rung that fails stops the work above it.
It is not patched from higher up. If proving a rung needs a story-specific rule or a large new
subsystem, stop and rescope.

World-state logic is a `World` method with its test in `packages/worldkeeper`. `storygame` only adapts
and calls it. Code changes go through Ringer, one rung or a few closely linked rungs per task. The spec
asks for the failing output from before the change. Add a test only when it is complete and useful.
The owner raised the two-build limit on 2026-11-28 and approved the first build
([evaluation.md](evaluation.md#budget-not-replenished)). It starts once the contract is frozen.

## Gaps found offline on 2026-11-28

Probe on the unmodified story: no model and no network (scripts: [retired](../../docs/retired-code.md)). These are what today's code does, not defects
in today's game: they matter because the new path would rely on these calls.

| Probe | Today |
|---|---|
| Create a thing with a hidden thing's exact name | refused, "an entity already has that name" |
| Create a thing with a name two things already share | **accepted**: `resolve` returns nothing for a shared name |
| Move a thing from another area into the protagonist's hands | **accepted**: `move` checks hidden, fixed and cycles, not reach |
| Create a thing inside a hidden container | **accepted** |
| Create a fixed thing | not possible: `create` has no such setting |
| Axes on a created thing | none |
| `import_state` of an export that holds a created thing | **refused**, "unknown world subject" (used by entry snapshots) |
| Save and load through the SQLite store | the created thing, its place and its name come back |
| Set a needed thing to `missing` | not counted as unavailable, so no warning |
| Destroy the memory card and its fallback, the phone, with `World.set_status` | **no warning**: the check reads `destroyed` facts and declared poles, not the status `World` writes. With `destroyed` facts the same check names the card. Today's engine does not call `set_status` |
| Mark Josephine or Officer Delgado incapacitated | **no warning**: only what a later transition needs can warn (Daniel, the memory card, the transit card). Hence the protected list |

From the code: connections between areas come only from the package, so a new area cannot be reached.
"Continue" on a warning re-applies the stored proposal's fact operations; today's world capture is
replayed separately.

## Layer 1: World rungs (`packages/worldkeeper`)

`move` also serves authored effects, so reach is a new check for player turns, not a change to `move`.

| Rung | Test first | Proven when |
|---|---|---|
| W1 shared names | create with a name two things share | refused; no fact written |
| W2 concealed parent | create inside an undiscovered place, and inside a container that stays closed | refused for a player turn when the place is undiscovered (hidden, or inside something hidden). A closed container, or a place inside one, is refused only if it is closed **both** before and after the turn's changes, so opening it and finding something, or putting something in and shutting it, is allowed (revised, owner, 2026-11-28) |
| W3 actor reach | can the actor act on this thing or destination? | far, hidden and shut-in cases refused; held, same-place and open-container cases allowed |
| W4 created fixedness | create a fixed thing, then move it | fixed move refused, also after export and import; a thing is movable unless marked. The world only stores and enforces the mark; when to set it is the [contract's rule](contract.md#additions). Needs the part of W8 that lets import accept created things |
| W5 additions batch | several additions that refer to each other by temporary names | applied on a copy, all or none; cycles, collisions and unknown references refused; no temporary name stored |
| W6 descriptions and commitments | store, read back by linked entity and by place | returned only through those links; text changes no mechanic |
| W7 runtime connections | add a connection to a created area | both areas must exist; nearness alone creates none |
| W8 state round trip | export and import after W4 to W7 | identical state; a created entity is accepted |
| W9 unavailability | destroy a thing with `set_status`, then ask whether it is unavailable | one query counts status, `destroyed` facts and declared poles; the dependency check uses it and names the memory card |
| W10 remembered detail | which player-made thing or fact links to an entity present or carried here? | chosen by link and recency, never by text; nothing when none ([fun.md §6](fun.md)) |

## Layer 2: engine rungs (`storygame`, fake replies and records)

"Cases" are rows in [transactions/cases.json](transactions/cases.json).

| Rung | Needs | Proven when | Cases |
|---|---|---|---|
| E0 turn record | | the new record is a superset of what `storygame/runtime/outcome_contract.classify_run` reads, shown by running it **unchanged** on fake records | |
| E1 reply parsing | | strict JSON; unknown fields, values and handles refused; no clue is kept from a refused reply | T13, captured rejects |
| E2 name binding | W1 | names resolve only within what the player can know; a shared name never creates | T04, T05 |
| E2b short and shown names | E2, RF | [as planned](../new-game-plan/step3-order-and-specs.md#e2b-short-names-and-shown-names-bind): every name the request shows binds to its thing; eligible short forms bind; shared ones ask; hidden ones never bind | all nine scene starts and the lighthouse story |
| E3 one-command transaction | E0 to E2, W2, W3 | all or nothing on a copy; draft prose is never visible before acceptance; an observation succeeds with no change | T01, L01 |
| E4 fixed refusal | E3 | computed from the attempted effect or a refused move; today's free reply; no model verdict | T14, T15, T16 |
| E5 discovery and near miss | E3 | only an offered, still-eligible opportunity; text inserted once; a denial builds the hint with a visible needed thing, spaced, without secret text | T11, T12, T26 |
| E6 inventions | E3, W4 to W6 | create, leave, return, save and load; a lead or obstacle without a target is downgraded; an invention adds no requirement and meets none; the caps are a repair reason | T02, T03, T07, T08, T09 |
| E7 warnings | E3, W9, S1 | pending candidate survives save and load; continue adopts **that** candidate with no model call; go back restores every field; a draft-caused conflict never prompts; warning text comes from package text; harming or destroying a protected entity warns even when nothing needs it and a fallback does not cancel it; an unlisted one does not warn for being harmed; harm to a listed one with `by` not the player character is a repair, not a warning; the warning says whether a route to an ending remains; go back publishes the not-done line; continue with no route records `off_route`; review never warns | T10, T19, T20, T29, T30, T31 |
| S1 protected list data | | `protected_entities` loads; an unknown ID is a load error; a story without it loads unchanged; the story CLI can set it. `josephine` is added to the real story only then, and entry snapshots are regenerated | |
| E8 compound line | E3, E4, E7 | each piece sees the real candidate facts; clock and due events per piece; one case per rollback point; publication is all or nothing | T15, T17, T18, T21, T22, T27 |
| E9 repair, fallback, call limit | E3, E5 | one repair per line; at most four calls; dropped parts and `flattened` recorded; fallback shows the goal and one visible thing; an infrastructure failure charges no turn; the repair message names nothing hidden | T06, T23, T24, T25, T26, T28 |
| E10 pacing | E0 | everything in [fun.md §4](fun.md), tests not hard-coding the numbers. Two halves. **E10a counters:** stalls counted once per typed line from progress (an invention, a return to an earlier value, a change naming an invented thing and `closed_empty` do not reset it; a first look at a pre-existing thing and a pre-play change reached first do); quiet count on charged turns only. **E10b cue choice, on E10a:** first pressure due at turn F, waiting while suppressed and cancelled by an authored beat; then the cue timer at Q−1 with one-piece beat lookahead and rotating subject; goal cue at W−2, then W−2 stalled lines after each send, with a new thing, kept due when skipped; one cue per piece (closing, goal, pressure, with the closing take-turns exception), on the line's last piece, never with an authored beat or nudge; nothing at W; authored nudge and handoff unchanged; none on two charged pieces after a tentpole, incident outcomes included; nothing auto-awarded. A phase with no bounds (`inciting_incident`, `falling_action`; no story uses either) is an error, not a guess | fake record runs |
| E11 threads and promises | E6, E10 | closing cue pending after two fruitless pursuits, sent before a line's last piece when the thing is present, visible or carried (or the promiser present), pending until `attempt.about` names it or it resolves; thread state crosses scene changes; a promise is due after max(W, 5) turns and is `lapsed` if never triggered by the end of the next scene (the turn record needs that new thread event); remembered detail at most once a scene | fake record runs |
| E12 fun state restore | E8, E10, E11 | go back, line restore and save/load return counts, threads, caps and cue history to the checkpoint | T20 and record runs |
| E13 detour (retired 2026-12-12) | E6, E7, E11, W7 | a created area can be entered and left, and one detour with stakes and an end can finish. **Write its reply fields first** | to be written |
| E14 full-path scorer | starts beside E0 and E1; complete after E12 | fails every row of the bad examples, each for its stated reason, then passes the good cases | scorer-bad-examples |
| E15 judge packet | E0 | engine-inserted text masked identically in both arms; arm labels absent; both orders produced | fake records |

E14 is proven on bad examples first. A scorer that has never failed an example proves nothing. It grows
one term at a time beside the rungs it scores, so the contract, examples and scorer are shown to agree
before engine work builds on them.

## Layer 3: what fake replies cannot prove

Fake replies prove that the engine handles a reply correctly. They cannot show that the model writes
that reply. These are separate small features, each needing a live proof **alone**, before the full
comparison:

| Proof | Question | Estimate |
|---|---|---|
| M1 shape | does the model return the reply format often enough with one repair? | not set |
| M2 attempted effect | does it report what the player tried apart from what happened, including names it tries to move? | not set |
| M3 declared additions | is everything new in the prose also in the reply's lists, with the right role? | roles are in M6 |
| M4 discovery choice | does it ask for a discovery only when the command meets the condition? | not set |
| M5 review | does the review agree with human labels, on faults and on harmless additions? | not set |
| M6 cues and roles | does it follow the pressure, closing, near-miss and remembered cues, and mark roles? ([fun.md §13](fun.md)) | 45 calls + 2 smokes, about $0.07 |

Each needs its own pass rule written before the run, new commands not used in the screens, and a smoke
call first. A failed proof stops the features that depend on it; do not carry on to see whether the
whole game hides it. All are billed, so all are **proposed, not approved**, and come out of the
plan's existing request and dollar ceilings. Except for M6, sample sizes and the cost forecast are not
set yet.

## What each later step waits for

| Plan step (section 6) | May start when |
|---|---|
| 1b first code: E0, E1 and the scorer's first bad examples | the contract and examples are frozen, and the build is approved (**done 2026-11-28**) |
| 2 mechanical bridge | step 1b proven and the scorer agrees with the examples it covers. Then W1 to W4, W9, E2 to E5, E9, E10 |
| 3 persistent creativity | E3 proven; then RF, E2b, W5 to W8, W10, S1, SD, E6 to E8, TR3, E11 to E12; E13 retired ([order and notes](../new-game-plan/step3-order-and-specs.md)) |
| 4 one model proposal and review | E0 to E14 proven; then M1 to M6 |
| 5 evaluation | every rung and model proof green; E15; the owner's 30 calibration labels and the judge agreement check |
