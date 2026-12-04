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
| 4. Connect a real model and bounded review | not started; no billed call approved. [Preregistration](new-game-plan/step4-prereg.md): ceiling approved (480 requests or $1.10); **part 1 (gate S, M3, M4, M8) dry-run and frozen 2026-12-02** (192 lines, 216 floor requests); part 2 (M5, M6, M7, C) still to build and freeze. First: [open items before step 4](#before-step-4) |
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

- **The warning record's new-goal field** (`branch_objective_id`) stays empty, because a detour starts on a later turn. Fill it another way or remove it.
- **Bring back a past player choice**, such as harm the player chose to continue with, as the remembered detail ([fun.md §6](outcome-prototype/fun.md#6-remembering-made-visible)). Not built: it needs a history log that does not exist.

### Before players move over

- **Lock the 3B and 3C facility exits** ([TS](new-game-plan/step3-order-and-specs.md#later-ts-before-players-move-over)). Until then the player can walk out through them in the new turn.
- **Connect the new turn's answers to the game:** continue or go back, the "which one?" answer, and the detour's sentences and endings. Only tests call them now.
- **One stored question field, two engines:** both today's game and the new turn write `pending_reference_question`. That is safe only while one engine runs a session.
- **Limit save size.** The new turn's log (`draft_log`) grows about 1.7 KB a turn with no limit.

## Rules for every session

- Keep this file short. Update [Progress](#progress) and [Resume here](#resume-here) after each completed and tested feature; put build records and decisions in the matching detail file, or add one with an index line.
- Test first: nothing is built on a piece until it passes ([ladder](outcome-prototype/tdd.md#the-rule-for-every-rung)).
- Every model instruction line states when it is sent, from the scene, its current state and where safe the command ([rules](new-game-plan/instruction-trimming.md#rules-for-every-line-added-later)).
- Replaced work is deleted and bookmarked in [retired code](../docs/retired-code.md).
- No billed game-model run is approved beyond the Step 4 and Step 5 ceilings the owner set. PRs may be opened and merged until Step 5 is complete (owner, 2026-12-02).
- Claude writes all story text (owner, 2026-11-30).

## Resume here

**2026-12-04, later:** version C and a Step 4 ceiling of 1,400 requests ($1.60 unchanged) are in (843 requests counted). The reward-review fix was withdrawn. The back door now starts open and is described as forced, the deadbolt has no state, and the deadbolt test commands read "Push the back door closed." ([record](new-game-plan/step4-prereg.md#the-back-door-starts-open-owner-2026-12-04)). The first door line of the gate S rerun failed on two faults ([result](new-game-plan/step4-prereg.md#door-line-result-2026-12-04-gate-s-not-run); 844 requests counted). The owner approved both fixes; built free 2026-12-04 ([record](new-game-plan/step4-prereg.md#fixed-things-the-model-writes-the-failure-owner-yes-2026-12-04)). One door line passed, then gate S stopped at continuity 1B ([result](new-game-plan/step4-prereg.md#gate-s-from-the-start-after-the-fixed-thing-change-2026-12-04-stopped-at-continuity-1b)). **Waiting for the owner.** After a story rename the remaining hand edits are two lines in `deployment/knowledge-timeline-script.json`, the schema digest in `test_package_view_scope`, and bench judge prompts and one-off scripts.

**2026-12-04, story text round 2:** run on version C (owner's choice); all three deadbolt state lines fail ([result](new-game-plan/step4-story-text-prereg.md#round-2-result-2026-12-04-all-three-forms-fail)). The failures follow the review step (no review 15 of 17 pass, with review 0 of 13). **Waiting for the owner:** build "keep the first draft when a reward-only review refuses it", whether version C goes into the real prompt, and a higher Step 4 request ceiling (843 / $0.79 of 1,000 / $1.60 used). Done: tests and bench variations read names and items from the story definitions (PRs #914 to #917 and one one-line fix). With every definition renamed in a throwaway copy, the full suite gave 5,771 passed, 27 skipped, 4 failed: one fixed since, and three that compare against frozen text or records (leak terms in `test_2b_delivery_repeat`, the schema digest in `test_package_view_scope`, the reveal list in `test_spine_expected_reveals`).

**2026-12-03, names and items (owner approved):** story labels are now named for roles (`player`, `friend`, `theorist`, `antagonist`, `executive`, `neighbor`, `officer`; `friend_home`). Built story unchanged apart from labels; model requests differ only in list order (dry payloads re-frozen; story text round 1 payloads kept as sent). Done: variables `$player`, `$friend`, ... in story text (forms `.full`, `.first`, `.last`, `.nickname`, `.lower`); each name is defined only in `characters.<id>.name` and `nickname`; `story_cli names --check` guards it. Next: items. Tests still spell names literally. Fixed after merge (story-guard): the protagonist id `player` collided with the engine's player audience, which weakened a speaker guard; the audience is now `PLAYER_AUDIENCE`. A non-character `$name` is now a build error outside `from:` lexicon references. Then (story-officer): `patrol_officer` renamed to `officer`, and the six bench variations that stopped applying work again. Items (owner approved 2026-12-04): labels now name roles (`key_evidence`, `author_record`, `secret_channel`, `evidence_backup`, `route_clue`, `coded_clue`). Their words are now defined once (`items.<id>.noun`, `names.secret_system`, `names.federal_program`) and used as variables; a mistyped variable stops the build. Generic words and scenery stay typed. The labels that said `janus` or `continuity_initiative` now name the role too (the story id stays), and protected words are spelled from the `names` definitions. All approved name and item variables are done. Tests still spell names literally. Round 2 of the story text test needs a new freeze. Old staging saves use old labels.

**Step 4, 2026-12-03 (story text round 1):** run and recorded (244 requests, $0.217; 749 / $0.716 of 1,000 / $1.60). **Waiting for the owner's blind grades** ([result](new-game-plan/step4-story-text-prereg.md#round-1-result-2026-12-03)), then round 2 (deadbolt state line; needs about 19 requests over the test's 300 cap, owner's word).

**Step 4, 2026-12-03 (names and story text):** the draft engine now names people by first name (free; Preston Whitlock still in full). The owner finds the story text reads like object-and-state reporting; [the story text test](new-game-plan/step4-story-text-prereg.md) (three prose changes in all combinations, then the deadbolt state line; cap 300 requests / $0.35) is drafted and **awaits the owner's yes**. Nothing sent.

**Step 4, 2026-12-03 (very latest):** the wording check ran (28 requests, $0.024; 505 / $0.499 spent of 1,000 / $1.60) after fixing two repair-request crashes (#898). Chair 10 of 10. Deadbolt: 2 of 10 lines say "already unlocked" while the bolt is locked, caused by the review of an unearned reward claim; 1 fixed reply. Gate S not rerun: **owner to decide** the proposed rule ([result](new-game-plan/step4-prereg.md#wording-check-result-2026-12-03-the-deadbolt-fails-on-the-review-path-gate-s-not-rerun)). Then gate S from the start and M3 to M8 on the new text. Earlier winning state lines (only the other value listed; named thing: "If it changes"): [precedents](new-game-plan/state-line-precedents.md).

**Step 4, 2026-12-03 (before the check):** owner approved the plain-text draft request, deadbolt locked / unlocked, the chair renamed "wooden chair", the hand line deleted and a ceiling of 1,000 requests / $1.60. Built and re-frozen free. Next: a 20-line paid check on the chair and deadbolt commands, read every reply, then gate S from the start ([prereg](new-game-plan/step4-prereg.md#wording-check-on-the-new-text-frozen-before-any-request)). Repair requests and several plain-text sections have never been sent to the model. M3 to M8 rerun on the new text.

**Step 4, 2026-12-03 (earlier):** the four-version prompt probe ran (135 requests, $0.11; 477 / $0.474 spent of 700 / $1.60). No version wins under the frozen rule. Plain (the old prompt's shape) is highest, 27 of 30 against the control's 19, but loses 3 on the deadbolt; removing the hand line from the old request form gave more invented hands (the plain form, without the line, gave none); the reviewer still grants the workstation reward for looking at the workstation chair. Owner to decide ([result](new-game-plan/step4-prereg.md#prompt-probe-result-2026-12-03-no-version-wins), [every reply](new-game-plan/step4-run/probe/rated-replies.md)).

**Step 4, 2026-12-02 (owner approved R2, the command replacements and a ceiling of 700 requests / $1.60):** a command audit found several of my proof commands did not make sense in their scene, and that M3 passes 28 of 30 (my label was wrong); R1 and R3 were withdrawn. R2 (discovery line) and the replaced M3, M6 and M7 commands are built and re-frozen free ([prereg](new-game-plan/step4-prereg.md#r2-the-command-replacements-and-the-higher-ceiling-2026-12-02-owner-approved-all-three), [audit](new-game-plan/step4-command-audit.md)). Gate S rerun 4 ran (14 requests, $0.015): lighthouse 1A passes 6 of 6; continuity 1A first visit fails again (invented reply keys, no rule for where a taken thing goes in a scene with nothing held, and "Scan the kitchen" answered with the room). Stopped to report; 306 requests / $0.33 spent of 700 / $1.60. Owner approved fixes: unknown reply keys dropped, a taken-thing line, a new scan command; built and re-frozen; gate S: both 1A first visits now pass (owner-approved scorer narrowing); the resume stopped at the continuity 1A second visit because the engine refuses most review replies (19 of 29 in all ledgers, four format slips, one of them our own `fact` / `fact_handle` mismatch). Owner approved both fixes; built. Rerun: the same scene fails 3 of 6 first-try, 5 of 6 after repair (invented hand twice, deadbolt with no declared state once); one unearned reward was granted by review. Owner to decide. 342 requests / $0.37 spent. Owner: look at prompt history, simplification fixed this before; history written up and a 90-request probe proposed, not run.

**Step 4 free work, 2026-12-02 (latest):** F3 and F4 are done for part 1 (gate S, M3, M4, M8) on branch `step4-f3-f4`: `storygame/runtime/step4_proofs.py` (dry run), `step4_scoring.py` (gate S scorer), the runner's worst-case price fix and call-kind ledger, `.plans/new-game-plan/step4-run/cases.json` and the dry-run output; hashes and findings are in the [preregistration](new-game-plan/step4-prereg.md#f3-result-2026-12-02). The dry run found: second visits can be built free in 6 of 9 scenes (1B, 2A, 2B have no place to leave), the lighthouse copy's scene 1B has nothing in view, and the people-full line needed its own setup. **Part 2 free build done and frozen 2026-12-02** (hashes and findings in the [preregistration](new-game-plan/step4-prereg.md#part-2-free-build-and-freeze-2026-12-02); M5 gained a Jev arm at the owner's word; a stray "None" in every review request was fixed). **Live drivers built free 2026-12-02** (smoke, gate S, M3, M4, M8, M6, M7, C, M5 arms, M4 scorer; rehearsed end to end with fake replies; see the [preregistration](new-game-plan/step4-prereg.md#live-drivers-free-build-and-rehearsal-2026-12-02)). The rehearsal found that gate S scene 2C ended in the fixed reply by construction because the cart tags were wrongly marked fixed; fixed 2026-12-02 with your word. **Live runs done 2026-12-02 (owner approved; 284 requests, $0.30 of the 480 / $1.10 ceiling): gate S, M3, M4, M8 and C failed, M7 passes on my reading (16 of 18, 14 if two borderline lines count no), M6 stopped partway, so step 5 is blocked under the prereg.** Gate S stopped at the continuity 1A first visit (the model returned `changes` as an object in 2 of 3 take-the-glasses samples); M3 28 of 30 (corrected from 22, my labelling error; passes); M4 earning 6 of 18 (calendar 1 of 6, Josephine's text 0 of 6); M8 11 of 18 (crafting); C earning 6 of 9; . M6's cue driver crashes when a review reply is invalid JSON on a near-miss line (frozen file, not edited). Details: [results](new-game-plan/step4-prereg.md#results-of-the-live-proofs-2026-12-02). Owner's pre-step-5 decisions: the always-empty warning field `branch_objective_id` is removed (2026-12-02, one Ringer task, merged with its pull request); the past-choice remembered detail is **not built** (deferred; there is no history log to read it from). After the parser and driver fixes (merged, #878) gate S was rerun once at the owner's word and failed the continuity 1A first visit again (3 of 6 first-try, 4 of 6 after repair; leftover slips: `additions.kind`, an unknown change target, a 502); total spend 292 requests, $0.31. Three instruction reword drafts wait for the owner's word ([drafts](new-game-plan/step4-rewords-draft.md); [causes](new-game-plan/step4-failure-causes.md)).

**Updated 2026-12-02.** On the owner's word, [PR #852](https://github.com/bcorfman/freytag-forge/pull/852) (travel TW and TR1, seats, center console) was merged into `draft-turn-e4`, then [PR #851](https://github.com/bcorfman/freytag-forge/pull/851) (that branch, with E4) into `main` (`96c39001`). The `main` run passed: tests, staging deploy and staging evaluation.

**Step 2 is built and merged** ([PR #853](https://github.com/bcorfman/freytag-forge/pull/853), `892fe523`; the `main` run passed, including the staging deploy and evaluation) ([record](new-game-plan/step2-order-and-specs.md#step-2-order-and-notes-for-specs)): the model's [request](new-game-plan/model-request-rounds-47.md), [trimmed](new-game-plan/instruction-trimming.md) to what a turn needs; [TB and TB-s](new-game-plan/travel-tb-round-49.md); [E5](outcome-prototype/contract.md#e5-rulings), [E9](outcome-prototype/contract.md#e9-rulings), [E10b](outcome-prototype/contract.md#e10b-rulings), NPC wants and [TR2](outcome-prototype/contract.md#tr2-rulings). The approval covered that one PR only ([answers](new-game-plan/owner-finish-step2.md)).

**Next: [step 3](new-game-plan/step3-order-and-specs.md)** (persistent creativity). The owner agreed to the order: first RF, the retry rebuild with no change in behaviour (`draft_turn.py` reruns itself with stand-in model calls), then E2b, the short names. About 3.0 to 6.0 million Codex tokens. [Owner's answers](new-game-plan/owner-start-step3.md): stop only past 3x a task's top estimate; a pull request per group, merged once checks pass. Group 1, RF (836k) and E2b (276k), is merged ([PR #854](https://github.com/bcorfman/freytag-forge/pull/854); the `main` run passed). W5 (113k), W6 and W10 (108k), W7 and W8 (77k) and S1 are done, and SD partly (245k for both); group 2 is merged ([PR #855](https://github.com/bcorfman/freytag-forge/pull/855); the `main` run passed). **Now: group 3.** E6 (465k) and TR3 (169k), inventions, are merged as group 3 ([PR #856](https://github.com/bcorfman/freytag-forge/pull/856)). **Now: group 4.** E7, warnings, is done (811k). E8, several commands in one line, is done (592k). Group 4 is merged ([PR #857](https://github.com/bcorfman/freytag-forge/pull/857)). **Now: group 5, E11 (promises and threads):** E11, promises, threads, the closing cue and the remembered detail, is done (876k); E12, state restore, is done (271k). E13, one detour, designed by Opus, is done (787k). **Step 3 is built and merged** (group 5: [PR #858](https://github.com/bcorfman/freytag-forge/pull/858), `ecf45343`; the `main` run passed, including the staging deploy and evaluation). 

**Approved 2026-12-01:** Claude's recommendations for the free work before step 4: **E14 first**, then **trim the model request**. E14's five bad examples are built on branch `e14-scorer` ([record](new-game-plan/e14-finish.md)). Owner, 2026-12-01: T04 option 1; close the trim if the prompt has room and performance is the same; commit and open the pull request (no merge yet). T04 is built under the owner's ruling (a thing the player only names is not created; crafting is allowed), so E0–E14 are proven; it is merged ([PR #861](https://github.com/bcorfman/freytag-forge/pull/861), `517e24f4`; the `main` run passed, including the staging deploy and evaluation). **Clue order bug fixed, 2026-12-02** (owner chose it as the next free item): the "rest of the files" clue now waits for the recording, so the first read always comes first ([PR #863](https://github.com/bcorfman/freytag-forge/pull/863), merged, `4997fea1`; three more old tests needed the same recording-first setup after CI found them; [record](new-game-plan/step3-order-and-specs.md#build-record)). Outside the 32 steps, so the count stays 25 of 32. **Drawer state built 2026-12-02** (owner chose it): the drawer has a `flush`/`gapped` state, and the gap fact sets `gapped` (340k tokens, one attempt; 6 old tests updated, full suite 6277 passed; pull request open, not merged). **Second story copy built 2026-12-02** (owner chose the durable copy): `tests/fixtures/stories/lighthouse-keeper-discovery` is the original fixture plus one `earn_when` line on `k_find_key`; the original is untouched, so the field-missing case still plays (107k tokens; the in-test copy E5 uses stays). Pull request open, not merged. **Step 4 preregistration drafted and answered 2026-12-02** ([prereg](new-game-plan/step4-prereg.md)): scene gate first (each scene start alone, first and second visits), then six small proofs; ceiling 480 requests or $1.10 approved as a number only. Free build approved and done: F1, the runner that cannot send without an approval file that does not exist (97k), and F2, the 12 KB request limit that drops the oldest invented things from the view (356k); pull request open, not merged. **`request_trimmed` record field built** (130k; each piece record says how many invented things the 12 KB limit left out; pull request open). **In-use factory pieces moved to `storygame/runtime/` (2026-12-02, owner ordered; 124k tokens; pull request open):** the draft scorer, fake model, state, contract and telemetry modules, the step 4 runner, the nightly carry matrix and `beat_position_error`. The rest of `factory/` is deleted next, after this merges. **Left before any paid call:** F3 (dry run: replaces the 1.3-calls-per-line guess; shows the second-visit state can be built free), F4 (freeze with hashes), your 30 labels for M5 after M3 and M4 run, and your word. Nothing billed. Open items are listed above; step 4 needs paid runs, which need the owner's word. Step 4 and the paid proofs wait for the owner's word.

The rest of `factory/`, its tests and fixtures, the two Ringer script folders and the two dark factory plan documents were deleted on 2026-12-02 and bookmarked in [retired code](../docs/retired-code.md). `.plans/qualification/` stays (shared evidence).

Used: about **15.9 million** Codex tokens (E5b 337k, E9 658k, E10b 284k, wants 108k, TR2 188k, RF 836k, E2b 276k, W5 113k, W6 and W10 108k, W7 and W8 77k, S1 and SD 245k, E6 465k, TR3 169k, E7 811k, E8 592k, E11 876k, E12 271k, E13 787k, E14 419k, T04 97k, T04 rule 97k, clue order 103k, drawer state 341k, lighthouse copy 107k, step 4 runner 97k, request limit 356k, trim record 130k, factory move 124k, factory delete 217k, step 4 runner fix 90k, scorer 310k, dry run 394k, people-full 115k). [Test cleanup candidates](test-cleanup-candidates.md) are listed, not approved.

**Open:** see [open items, by when to tackle them](#open-items-by-when-to-tackle-them). The owner wants the 3B and 3C exits locked; TS is outside this budget.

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
