# A creative model with an authoritative game engine

Revised 2026-11-28 after the outcome screens and the owner's clarification.

**Recommendation: keep the LLM as the interpreter and improviser. Stop the current draft outcome contract, not the redesign. Build toward a model that proposes a complete turn and an engine that accepts, records and plays its consequences.**

The model should be allowed to invent people, things and developments. Once accepted, those inventions become part of the world, with the same persistence and constraints as authored elements. The bridge is a validated transaction containing both the proposed fiction and its durable consequences. It is not another word matcher, and it cannot make semantic judgment deterministic.

## Progress

**About 78% of the 32 test steps** (updated 2026-12-01; the request is outside the 32 steps). Update this section after each completed and tested feature.

How it is counted: one step is one piece of the [test-first ladder](outcome-prototype/tdd.md), proven by its own tests. All steps count equally, so this is not a share of the effort or the budget. Partial credit is a judgment. A round that is running or failed adds nothing.

| Test steps | Fully proven | Partly done |
|---|---|---|
| World (W1–W10) | 10 of 10 | none |
| Game engine (E0–E15) | 15 of 16: E0–E14 | none |
| Live model (M1–M6) | 0 of 6 | none |
| **Total** | **25 of 32 (78%)** | none |

| Stage ([section 6](new-game-plan/implementation-path.md#6-bounded-implementation-path)) | Status |
|---|---|
| 1. Freeze the contract; 1b. First code | done |
| 2. Mechanical bridge | built |
| 3. Persistent creativity | built 2026-12-01, all with fake replies ([record](new-game-plan/step3-order-and-specs.md#build-record)); the new instruction lines are untested on a model |
| 4. Connect a real model and bounded review | in progress: the scene test is stopped at continuity 2A ([resume here](#resume-here)); 899 requests and $0.846 of the owner's ceiling of 1,400 / $1.60 ([preregistration](new-game-plan/step4-prereg.md)). [Open items in step 4](#in-step-4) |
| 5. Evaluate once | not started. First: [open items before step 5](#before-step-5) |
| Moving players over | not started; needs a separate approval. First: [open items before players move over](#before-players-move-over) |

Outside the 32 steps: travel in the new turn (TW, TR1, TB, TB-s and TR2 done; approved 2026-11-29), scene wants and building the model's request ([built](new-game-plan/model-request-rounds-47.md)). The new turn path is off for players.

## Open items, by when to tackle them

Left open when step 3 was merged (2026-12-01). Only E14, the request trim and the clue order fix are approved (2026-12-01). Remove an item when it is done.

### Before step 4

No paid run is needed for these.

### In step 4

Each needs an approved paid run.

- **Test every new instruction line on a model**; none has been: whether a new place may be added; listing additions; "Add no new person or group."; the "which one?" answer; listing promises; the closing line for an open lead; the remembered detail; the three detour-offer lines.
- **Test the player-named-thing rule on a model:** that it refuses what it should and lets crafting through; whether the model sets `made_from` honestly or renames things to get round it ([record](new-game-plan/e14-finish.md#ruling-the-player-naming-a-thing-does-not-create-it)).
- **Check the new turn's speed and reply quality** with the larger request. The trim was closed with no change on the condition that both hold; reopen it if either fails ([record](new-game-plan/e14-finish.md#request-trim-closed-with-no-change)).
- **Test today's game's three new clue-condition sentences** in the command-matching model (step 3 story data). They are already on `main`, so include them in the first approved paid run.

### Before step 5

Step 5's journeys include a deliberate detour, so settle these first.

- **Say in the request where the alarm log is.** Replies can put it on a wall while the clue text says it is on the supervisor's tablet (2026-12-04).
- **Fix how the written handoff reads.** It replaces the model's reply and reads badly as three separate sentences (owner, 2026-12-04; seen in all six lighthouse lines: "Ada finds the brass key and keeps it safe. Ada carries the lantern into the lamp room. Ada reaches the lamp room."). It is today's handoff rule, and the main story has such passages too.

- **Bring back a past player choice**, such as harm the player chose to continue with, as the remembered detail ([fun.md §6](outcome-prototype/fun.md#6-remembering-made-visible)). Deferred by the owner 2026-12-02: it needs a history log that does not exist.
- **Held, add only if a test shows the need: let a reply say words the player typed.** The old turn passes the command to the narration check, which then skips guarded story words the player used (`e3450908`, narrowed in `de30718d`); the new turn passes no command (`_validated_proposal` and `composed_line_rejected`). The related rule for fixed things in view is `a628561e` and still applies. Held so the listed-names rule can be measured alone (owner, 2026-12-04).

### Before players move over

- **Lock the 3B and 3C facility exits** ([TS](new-game-plan/step3-order-and-specs.md#later-ts-before-players-move-over)). Until then the player can walk out through them in the new turn.
- **Connect the new turn's answers to the game:** continue or go back, the "which one?" answer, and the detour's sentences and endings. Only tests call them now.
- **One stored question field, two engines:** both today's game and the new turn write `pending_reference_question`. That is safe only while one engine runs a session.
- **Limit save size.** The new turn's log (`draft_log`) grows about 1.7 KB a turn with no limit. Since 2026-12-04 each record also keeps the names listed to it, about 300 bytes more.

## Rules for every session

- Keep this file short. Update [Progress](#progress) and [Resume here](#resume-here) after each completed and tested feature; put build records and decisions in the matching detail file, or add one with an index line.
- Test first: nothing is built on a piece until it passes ([ladder](outcome-prototype/tdd.md#the-rule-for-every-rung)).
- Every model instruction line states when it is sent, from the scene, its current state and where safe the command ([rules](new-game-plan/instruction-trimming.md#rules-for-every-line-added-later)).
- Replaced work is deleted and bookmarked in [retired code](../docs/retired-code.md).
- No billed game-model run is approved beyond the Step 4 and Step 5 ceilings the owner set. PRs may be opened and merged until Step 5 is complete (owner, 2026-12-02).
- Claude writes all story text (owner, 2026-11-30).

## Resume here

**2026-12-05, now: the rename is built; waiting for the owner.** The scene test rerun stopped again at 2C, second visit (5 of 6 lines passed): the status sentence worked, but the retry added a thing on the broadcast uplink, which cannot hold one. The owner rejected free-form conditions and ordered the model's change names renamed after what the engine does with them: `move` is now `place` and `status` is now `damage` (owner: "Place" for every layer); `state` is unchanged. [Pull request 936](https://github.com/bcorfman/freytag-forge/pull/936) holds the code (free checks passed; tests running); [pull request 935](https://github.com/bcorfman/freytag-forge/pull/935) holds the records. Nothing has been sent to the model. **Waiting for the owner on:** (1) merging 935 and 936; (2) rebuilding the frozen first requests and their hashes, then restarting the scene test from the start: 96 lines, about 108 to 144 requests, $0.10 to $0.14, old scene test ledger set aside, M3 to M8 refrozen on the new text; (3) option A (a new thing hung on an item that cannot hold it goes where that item is), held until the rename is measured alone. Before any paid send I record how the rename is measured: how often a first reply has a disallowed damage value, against the 9 disallowed status words seen. ([record](new-game-plan/step4-prereg.md#renaming-the-change-names-owner-2026-12-05))

**Then:** the rest of gate S; M3, M4, M6, M7 and M8 on the new text (M4-07 is now "Push the back door closed."; Claude recommends keeping it as a command that should not earn); M5 with the owner's 30 labels; step 5; the full test suite once at the very end.

**Spent:** Step 4 936 requests, $0.883 of 1,400 / $1.60.

**Done 2026-12-04:** version C is in the draft prompt; the back door starts open and forced and the deadbolt has no state ([record](new-game-plan/step4-prereg.md#the-back-door-starts-open-owner-2026-12-04)); the model now writes a failed try at moving a fixed thing, and closing the broken door is not a move ([record](new-game-plan/step4-prereg.md#fixed-things-the-model-writes-the-failure-owner-yes-2026-12-04)); story names and items are defined once and used as variables. After a story rename the remaining hand edits are two lines in `deployment/knowledge-timeline-script.json`, the schema digest in `test_package_view_scope`, and bench judge prompts and one-off scripts.

Earlier entries: [resume history](new-game-plan/resume-history.md).

## Detail files

### Design

- [What the screens showed](new-game-plan/screens-findings.md): read this when checking what the outcome screens did and did not prove.
- [Causes of the screen failures](new-game-plan/screens-causes.md): read this when diagnosing why the draft contract failed.
- [What stays, and README promises](new-game-plan/product-promises.md): read this when changing product promises or README.md.
- [The bridge: one validated turn](new-game-plan/bridge.md): read this when working on the turn transaction, command pieces or World operations.
- [Invention and protected discoveries](new-game-plan/invention-and-mysteries.md): read this when working on additions, new characters, reveals or near misses.
- [Warnings and creative branches](new-game-plan/warnings-and-branches.md): read this when working on warnings, semantic review or detours.
- [Fun in every turn: mechanisms](new-game-plan/fun-in-each-turn.md): read this when building pacing, threads, repair or fallback.
- [Fun: measures and adoption](new-game-plan/fun-measures.md): read this when measuring fun, judging, or deciding adoption.
- [Bounded implementation path](new-game-plan/implementation-path.md): read this when choosing the next step or checking what a step waits for.
- [Prompts that worked and failed here before](new-game-plan/prompt-precedents.md): read this before changing the shape or wording of any model request.
- [Draft and review instruction text](new-game-plan/model-instructions.md): read this when building the draft, repair or review request.
- [Send only the instructions a turn needs](new-game-plan/instruction-trimming.md): read this when adding, changing or selecting any model instruction line or reply-format part.
- [Verification offline, and deleting replaced work](new-game-plan/verification-offline.md): read this when preparing any run, or removing replaced code.
- [Proposed paid comparison and adoption gates](new-game-plan/paid-comparison.md): read this when pricing or running any billed comparison.

### Build history and decisions (oldest first)

- [Resume history](new-game-plan/resume-history.md): read this when checking what happened before the current resume entry.
- [Status through the first slice](new-game-plan/status-first-slice.md): read this when checking what E0, E1 and the first scorer slice proved.
- [First slice: proof and unscored cases](new-game-plan/first-slice-proof.md): read this when extending the scorer, its cases or record formats.
- [World-rung build](new-game-plan/world-rung-build.md): read this when changing the World rungs, or building E4.
- [E2 and E10a build](new-game-plan/e2-e10a-build.md): read this when changing name binding or pacing counters, or building E10b.
- [Budget stop and owner decisions, 2026-11-28](new-game-plan/decisions-2026-11-28-budget.md): read this when checking what the owner approved for budget and story work.
- [Rounds 15 to 18](new-game-plan/rounds-15-18.md): read this when checking P1, P2 or the E3 prerequisites.
- [E3 stop and the cap after it](new-game-plan/e3-stop.md): read this when checking rounds 19 to 21 or the scorer state reader.
- [E3 rounds 22 to 26b](new-game-plan/e3-rounds-22-26.md): read this when checking how containers open or how the clarification stop works.
- [Test cleanup, speed and travel findings](new-game-plan/cleanup-speed-travel.md): read this when working on test cleanup, slow tests or travel.
- [Owner answers after the speed and travel report](new-game-plan/owner-after-speed-travel.md): read this when checking travel answers, the push or the latest budget words.
- [Step 2: approvals and finished work](new-game-plan/step2-approvals.md): read this when checking the 2026-11-28 rulings, or reusing the audit grader.
- [Step 2: order and notes for specs](new-game-plan/step2-order-and-specs.md): read this when writing a spec for any remaining step 2 rung.
- [One fast YAML parser, validated first](new-game-plan/fast-yaml-only.md): read this when changing how story YAML is read, or working on slow tests.
- [Tests that take ten seconds or more](new-game-plan/slow-tests.md): read this when working on slow tests.
- [E4 and the present-tense text, rounds 35 to 37](new-game-plan/e4-rounds-35-37.md): read this when checking the fixed-thing stop or the story tense edit.
- [Review of the travel design](new-game-plan/travel-review.md): read this before approving or building any travel step.
- [Owner answers after E4, and the new cap](new-game-plan/owner-after-e4.md): read this when checking what was approved after E4, or the budget.
- [Travel TW and TR1, rounds 39 to 42b](new-game-plan/travel-rounds-39-42.md): read this when working on travel, companions or reachable places.
- [One person per seat, rounds 43 and 44](new-game-plan/seats-rounds-43-44.md): read this when working on seats, boarding or bench sides.
- [The model's request, rounds 47a to 47d](new-game-plan/model-request-rounds-47.md): read this when changing what the new turn sends the model.
- [TB: beats that belong to a place, rounds 49a to 49c](new-game-plan/travel-tb-round-49.md): read this before TB-s or when changing when a beat fires.
- [Owner: finish Step 2 without stopping](new-game-plan/owner-finish-step2.md): read this for what is approved, each task's limit and what to do at the end.
- [Step 3: order, estimates and notes for specs](new-game-plan/step3-order-and-specs.md): read this when building or specifying any step 3 work, or TS.
- [Owner: start step 3](new-game-plan/owner-start-step3.md): read this for step 3's stop rule, merge groups and story data approval.
- [Step 4 preregistration](new-game-plan/step4-prereg.md): read this when approving, freezing or running any step 4 paid proof; scene gate first, then the proofs; ceiling 480 requests / $1.10 approved (number only); F3 result and the part 1 freeze hashes are in it. Frozen inputs and the free dry run are in [step4-run/](new-game-plan/step4-run/dry/dry-run.md).
- [E14 finish and the play-on decision](new-game-plan/e14-finish.md): read this when working on the scorer, case T04, or what play does after the planned story is lost.
