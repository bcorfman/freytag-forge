# A creative model with an authoritative game engine

Revised 2026-11-28 after the outcome screens and the owner's clarification.

**Recommendation: keep the LLM as the interpreter and improviser. Stop the current draft outcome contract, not the redesign. Build toward a model that proposes a complete turn and an engine that accepts, records and plays its consequences.**

The model should be allowed to invent people, things and developments. Once accepted, those inventions become part of the world, with the same persistence and constraints as authored elements. The bridge is a validated transaction containing both the proposed fiction and its durable consequences. It is not another word matcher, and it cannot make semantic judgment deterministic.

Status (2026-11-28): the contract is frozen. Step 1b is **done**, and the World rungs of step 2 are proven (see [Resume here](#resume-here)). Of the new code, today's game uses only the shared unavailability query and the wider snapshot import. This document authorizes no story edits, deployment or billed run, and no build beyond what the owner has approved. The latest user direction supersedes the earlier prototype restriction that the narrator creates nothing. This file supersedes its own earlier recommendation to build the six-operation interpreter unchanged. The companion [contract](outcome-prototype/contract.md), [evaluation](outcome-prototype/evaluation.md) and [test-first ladder](outcome-prototype/tdd.md) were reconciled with this design on 2026-11-28.

## Progress

**About 30% of the 32 test steps** (updated 2026-11-29). Update this section after each completed and tested feature.

How it is counted: one step is one piece of the [test-first ladder](outcome-prototype/tdd.md), proven by its own tests. All steps count equally, so this is not a share of the effort or the budget. Partial credit is a judgment. A round that is running or failed adds nothing.

| Test steps | Fully proven | Partly done |
|---|---|---|
| World (W1–W10) | 5 of 10: W1–W4, W9 | W8 |
| Game engine (E0–E15) | 3 of 16: E0–E2 | E3 (all but the rest of task 3b), E10 (counters only), E14 (first slice) |
| Live model (M1–M6) | 0 of 6 | none |
| **Total** | **8 of 32 (25%)** | **about 30% with partial credit** |

| Stage ([section 6](new-game-plan/implementation-path.md#6-bounded-implementation-path)) | Status |
|---|---|
| 1. Freeze the contract; 1b. First code | done |
| **2. Mechanical bridge (current)** | **about 65%.** Left: the rest of E3 task 3b (its `World` part is done), E4, E5, E9, E10's cue choice |
| 3. Persistent creativity | step not started |
| 4. Connect a real model and bounded review | not started; the paid proofs are not approved |
| 5. Evaluate once | not started |
| Moving players over | not started; needs a separate approval |

Not covered by any approved step: travel in the new turn ([designed](outcome-prototype/travel.md), not approved), and building the model's request. The new turn path is off for players.

## Rules for every session

- Keep this file short. Update [Progress](#progress) and [Resume here](#resume-here) after each completed and tested feature; put build records and decisions in the matching detail file, or add one with an index line.
- Test first: nothing is built on a piece until it passes ([ladder](outcome-prototype/tdd.md#the-rule-for-every-rung)).
- Replaced work is deleted and bookmarked in [retired code](../docs/retired-code.md).
- No billed game-model run is approved. Nothing is merged without the owner's word.

## Resume here

**Paused after round 29 (owner, 2026-11-29: "Pause after Ringer finishes"). Resume here.**

1. **Round 29 passed on attempt 1** (44k tokens against 60 to 130k), **but is not applied.** Patch: `~/dev/ringer-work/draft-turn-bridge/out/speed/change.patch`. My review found that one new test, `test_fast_and_slow_loaders_have_the_same_results`, **always skips**: it patches `_FAST_LOADER` on the `require_story_source()` proxy, which skips for a missing name. It must patch `storygame.story_source.reader`. **My check's fault:** it did not refuse skipped new tests. The hidden comparison with the old reader passed, so the reader is checked apart from that test. Fix it through Ringer (one test, a check that fails on a skip).
2. Then: apply, regenerate `tests/shard_durations.json`, run the full suite once, add the retired-code row, and remove the round 29 build files.
3. **Push `draft-turn-step2`** (owner allowed: "whenever you're ready"). **Nothing has been pushed yet.** The retired-code rows that say "no (local)" change after it.
4. [travel.md](outcome-prototype/travel.md) was updated by Opus with the owner's answers and a fix per defect. **I have not reviewed that update.** One owner question is open: two story-text edits (present tense; place-aware 1A beats).
5. Round 27 is approved and not started.

Used: about 1.935 million Codex tokens; by my reading of "raise to 2M", about 1.956 million left.

**Open:** travel is refused (`travel_not_built`) and no rung owns it; it is needed before play. A change that needs review or a warning is refused until E5, E7 and E9.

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
- [Draft and review instruction text](new-game-plan/model-instructions.md): read this when building the draft, repair or review request.
- [Verification offline, and deleting replaced work](new-game-plan/verification-offline.md): read this when preparing any run, or removing replaced code.
- [Proposed paid comparison and adoption gates](new-game-plan/paid-comparison.md): read this when pricing or running any billed comparison.

### Build history and decisions (oldest first)

- [Status through the first slice](new-game-plan/status-first-slice.md): read this when checking what E0, E1 and the first scorer slice proved.
- [First slice: proof and unscored cases](new-game-plan/first-slice-proof.md): read this when extending the scorer, its cases or record formats.
- [World-rung build](new-game-plan/world-rung-build.md): read this when changing the World rungs, or building E4.
- [E2 and E10a build](new-game-plan/e2-e10a-build.md): read this when changing name binding or pacing counters, or building E10b.
- [Budget stop and owner decisions, 2026-11-28](new-game-plan/decisions-2026-11-28-budget.md): read this when checking what the owner approved for budget and story work.
- [Rounds 15 to 18](new-game-plan/rounds-15-18.md): read this when checking P1, P2 or the E3 prerequisites.
- [E3 stop and the cap after it](new-game-plan/e3-stop.md): read this when checking rounds 19 to 21 or the scorer state reader.
- [E3 rounds 22 to 26b](new-game-plan/e3-rounds-22-26.md): read this when building round 27 or 28 (E3 task 3b).
- [Test cleanup, speed and travel findings](new-game-plan/cleanup-speed-travel.md): read this when working on test cleanup, slow tests or travel.
- [Owner answers after the speed and travel report](new-game-plan/owner-after-speed-travel.md): read this when checking travel answers, the push or the latest budget words.
- [Step 2: approvals and finished work](new-game-plan/step2-approvals.md): read this when checking the 2026-11-28 rulings, or reusing the audit grader.
- [Step 2: order and notes for specs](new-game-plan/step2-order-and-specs.md): read this when writing a spec for any remaining step 2 rung.
- [One fast YAML parser, validated first](new-game-plan/fast-yaml-only.md): read this when changing how story YAML is read, or working on slow tests.
