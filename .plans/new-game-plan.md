# A creative model with an authoritative game engine

Revised 2026-11-28 after the outcome screens and the owner's clarification.

**Recommendation: keep the LLM as the interpreter and improviser. Stop the current draft outcome contract, not the redesign. Build toward a model that proposes a complete turn and an engine that accepts, records and plays its consequences.**

The model should be allowed to invent people, things and developments. Once accepted, those inventions become part of the world, with the same persistence and constraints as authored elements. The bridge is a validated transaction containing both the proposed fiction and its durable consequences. It is not another word matcher, and it cannot make semantic judgment deterministic.

## Progress

**About 90% of the 31 test steps** (updated 2026-12-18; E13, the detour step, was removed because the detour was retired on 2026-12-12; the request is outside the 32 steps). Update this section after each completed and tested feature.

How it is counted: one step is one piece of the [test-first ladder](outcome-prototype/tdd.md), proven by its own tests. All steps count equally, so this is not a share of the effort or the budget. Partial credit is a judgment. A round that is running or failed adds nothing.

| Test steps | Fully proven | Partly done |
|---|---|---|
| World (W1–W10) | 10 of 10 | none |
| Game engine (E0–E15, without E13) | 15 of 15 | none |
| Live model (M1–M6) | 3 of 6: M1, M4, M5 ([audit](new-game-plan/step5-run/preconditions.md)); the rest wait for step 5 | none |
| **Total** | **28 of 31 (90%)** | none |

| Stage ([section 6](new-game-plan/implementation-path.md#6-bounded-implementation-path)) | Status |
|---|---|
| 1. Freeze the contract; 1b. First code | done |
| 2. Mechanical bridge | built |
| 3. Persistent creativity | built 2026-12-01, all with fake replies ([record](new-game-plan/step3-order-and-specs.md#build-record)); the new instruction lines are untested on a model |
| 4. Connect a real model and bounded review | done (owner, 2026-12-18); the experiment code is retired |
| 5. Evaluate once | preparing ([preconditions](new-game-plan/step5-run/preconditions.md)). First: [open items before step 5](#before-step-5) |
| Moving players over | approved by the owner 2026-12-28; code switched, production not yet promoted. First: [open items before players move over](#before-players-move-over) |

Outside the 32 steps: travel in the new turn (TW, TR1, TB, TB-s and TR2 done; approved 2026-11-29), scene wants and building the model's request ([built](new-game-plan/model-request-rounds-47.md)). Staging has played the new turn since 2026-12-16 (PR 968, `storygame/web_demo.py` `draft_mode`); since 2026-12-28 the `production` channel selects it too (owner), and players move over with the next promotion.

## Open items, by when to tackle them

Left open when step 3 was merged (2026-12-01). Remove an item when it is done. Code checked against this list on 2026-12-18: the facility locks, the continue and go-back answers and the "which one?" answer are built (see the last section); the detour was retired on 2026-12-12; the screenplay-form idea is done (its lists were adopted on 2026-12-15, see [retired code](../docs/retired-code.md)).

### Step 4's four items: results recovered from git (2026-12-18)

All four were run on the live model in 2026-12-02 to 2026-12-13 (the M-series proofs, gate S and C). Their records were deleted with Step 4; the originals are in git: `git show 8bea9e51^:.plans/new-game-plan/step4-prereg.md` (results, rule by rule) and `git show 938fea74^:.plans/new-game-plan/step4-run/m-fixes-proof/replies-third.md` (every reply word for word, same folder for earlier rounds).

- **New instruction lines on a model** (new place, listing additions, "Add no new person or group.", which one, listing promises, closing line, remembered detail): which-one and listing promises passed 12 of 12 (M7, 2026-12-12). Listing additions and no new person (M3): **passed 30 of 30 clean (bar 27), 0 of 30 added a person, owner ruling 2026-12-18** on a free rescore of the third round; the refrigerator is a declared thing now, and the owner does not count the coffee items, the locksmith line or the faucet in 09.1. Closing line, remembered detail and pressure (M6): remembered detail 9 of 9 (2026-12-06), pressure 5 of 6 and closing 5 to 8 of 9 (2026-12-13, bar 7 of 9), role marking never tested; no final ruling.
- **Player-named-thing rule (M8): rerun 2026-12-18 on today's code (18 lines, 22 requests plus a 1-line smoke, about $0.023; [every reply](new-game-plan/m8-rerun-2026-12-18.md)).** Named-only: 9 of 9 right and none rejected (no key, flashlight or umbrella created; the old spare-key rejection did not recur). Crafting: still not working. All 9 turns committed, but no airplane, bookmark strip or tube exists afterwards. In 4 of 9 samples the model proposed the new thing and the engine refused it as `player_named_creation`, because the model wrote "made from a manuscript page" in the description and never filled the `made_from` field, so the reply still says "The torn strip is in Claire's hand." about a thing the world does not hold. The worldkeeper and engine changes since 2026-12-13 did not change this. No rename to get round the rule. Owner answers 2026-12-18: crafting must create the thing (shape-only changes make no new thing and use nothing up; a source is used up only if mixed, combined or chemically changed; a rename such as "black umbrella" for a thing the player only named is wrong). Opus design: [step4-m8-crafting-design](new-game-plan/step4-m8-crafting-design.md). **Built 2026-12-18 on local branch `m8-crafting` (committed, not pushed), each as one Ringer task:** (i) a `made_from` source must be within the protagonist's reach (`m8reach`); (ii) a dropped player-named thing publishes the engine's failed-search line, for any name (`m8dropped`; the first attempt hard-coded a test word and was rejected); (iii) `attempt.makes` parsed and requested (`m8makes`); (iv) the engine acts on `makes`: it creates the made thing held by Claire with no description, leaves the source alone, refuses a named thing not in `makes` even with `made_from`, and ignores a source that is out of reach, a person or a place (`m8engine`, 11 new tests in `tests/test_draft_makes.py`); (v) a line in the reply format on when damage is meant (`m8damage`). Opus design: [step4-m8-crafting-design](new-game-plan/step4-m8-crafting-design.md). Owner rulings 2026-12-18: a folded airplane or torn strip is a new thing made from the page or calendar, which stay; a source is used up only if mixed, combined or chemically changed; the engine adds no description; the damage list stays at two values; a "black umbrella" rename is wrong. The step 4 frozen-request tooling no longer exists, so nothing was re-frozen.
  **Paid proof 2026-12-18 (27 lines, 31 requests, estimate 45, about $0.03; [every reply](new-game-plan/m8-proof-2026-12-18.md)): NOT yet at the bar.** Named-only 9 of 9 right and nothing created, no rename; the three M3 named-only commands created no named thing (a `cabinet` was an uncommanded extra, which is allowed). Crafting: airplane exists 3 of 3 (but in 2 of 3 the prose says Claire stopped before finishing while the world holds the airplane); bookmark exists 2 of 3 (the third retry broke, the player saw "Claire finds no strip from wall calendar here."); the tube was created 3 of 3 as "tube of manuscript pages" or "rolled manuscript pages", beside the pages, which the owner's rule says should not be new. The damage line did not stop the model writing `damaged` for the calendar (3 of 3 in M8-5); the retry drops it, so it costs a request but shows nothing to the player. Counted as exists-and-reachable: 14 of 18 (bar 16) if the tube is wrong, 17 of 18 if a tube counts. Owner: the tube staying a new thing is fine; the hesitating-prose airplane, the one-off bookmark misses and the `damaged` value are model variance and stay (the damage line stays as built). Tried and dropped: a wording tweak on `makes` ("or the attempt stops before it is made") did not change the hesitating prose (3 of 6 again) and was reverted. **Fixes the later proofs forced (each one Ringer task, all on `m8-crafting`):** a dropped player-named thing no longer replaces the prose when the engine made something this turn (`m8strip`: the torn strip IS the bookmark); a crash where a `makes` entry with a bad or missing source raised an unpack error, found live and fixed with two tests (`m8unpack`; my free tests had missed it); a dropped part name is no longer a source of the thing made (`m8part`). **Final live results, all on the final code or its predecessors:** umbrella 6 of 6 and the 9 first-proof named-only lines created nothing; airplane exists 9 of 9 (hesitating prose in about 5 of 9, accepted); tube exists 3 of 3 (accepted); bookmark 6 of 6 after the last fix (earlier: 2 of 3, then 3 of 6). Counted as in the frozen bar, 18 of 18 right against the bar of 16, 0 renames. Total live cost for M8 on 2026-12-18: about 86 requests, $0.09. **Left:** run the whole test suite once, then the PR for `m8-crafting` (needs the owner's word to merge).
- **Speed and reply quality:** the speed rule (mean at most 10 s a typed line) was met by every proof (4.0 to 6.8 s on 2026-12-06); gate S on the final adopted request: first-try valid 94.8% (bar 75%), 100% after repair (bar 95%), 16 of 16 groups. The request trim's own test (median call at most 7 s) was never recorded as a median. The trim stays closed.
- **Today's three clue-condition sentences (C): dropped (owner, 2026-12-18).** Failed its last run (earning chosen 6 of 9, bar 8; near miss 0 of 9) and was never rerun. It is the old game's matcher and goes away when players move over, so it is not worth a paid fix.

**M6 closed apart from role marking (2026-12-18).** The engine no longer sends the model a pressure or closing line (`draft_cues.cue_lines` returns `[]` for both; the pressure moment is an authored line the engine appends), so those two have no model behaviour left to prove; free tests cover them (`test_draft_pressure.py`, `test_draft_cues.py`). **Role-marking proof 2026-12-18 (3 commands x 3 samples, 15 requests, estimate 12 / cap 20, about $0.015; [every reply](new-game-plan/m6-role-proof-2026-12-18.md)): INCONCLUSIVE.** The model added nothing in all 9 lines (0 of 9), so there was no role to check; the bar needed at least 6 lines to add something. Nothing was rejected except one line (`Try the back door.`, sample 1: a retry failure on `changes.0.by`). The model describes things already in the kitchen (the magnet, photograph, deadbolt) instead of inventing new ones. No rewording or rerun without the owner's word. **Second role-marking proof 2026-12-18 (`Examine the wooden chair.`, `Read the manuscript pages.`, `Check Josephine's phone.`, 3 samples each, 9 requests, estimate 12 / cap 20, about $0.009): INCONCLUSIVE again, 0 of 9 lines added anything**, all 9 committed with no refusals. The model describes what is already listed and never invents a new thing at the 1A entry state. Recommended: drop the dedicated proof and watch roles in the Step 5 creativity journeys (the engine already downgrades a lead or obstacle with no real target to scenery). **Owner dropped the dedicated role-marking proof (2026-12-18); roles are watched in the Step 5 creativity journeys.** M6 is closed. C is dropped. No Step 4 items are open.

### Before step 5

Step 5's creativity journeys no longer include a detour (retired 2026-12-12; they cover a near miss, an invented lead and a promise), so only the items below need settling first.

- **Alarm log: closed 2026-12-15, watch in step 5.** The request has said "It is on the tablet the supervisor carries" since 2026-12-06; both replies since then put it on his tablet (design). Reopen only if a step 5 reply moves it or hangs it on a wall.
- **Handoff throws away the model's reply, and the written handoff reads as three choppy sentences: fixed in the new turn 2026-12-15 (PR 959; owner approved decisions 1 to 4).** The new turn never replaces the reply or jumps on missing words (H1); a scene move is labelled "timer" or "earned", never "forced" (H4, H4b); the six 2A, 2B and 2C window beats print their own written lines (H6); `tests/test_idle_scenes.py` idles every scene and checks the reply is kept (H2). The old game still has the jump (`Engine._prepare_handoff`, `storygame/runtime/engine.py:1880`, cause `forced` at line 1163); it is deleted when players move over. Skipped by the owner: rewording the two choppy fallback lines (H5).

- **Bring back a past player choice**, such as harm the player chose to continue with, as the remembered detail ([fun.md §6](outcome-prototype/fun.md#6-remembering-made-visible)). Deferred by the owner 2026-12-02: it needs a history log that does not exist.
- **Held, add only if a test shows the need: let a reply say words the player typed.** The old turn passes the command to the narration check, which then skips guarded story words the player used (`c7eb2d25`, narrowed in `20f11834`); the new turn passes no command (`_validated_proposal` and `composed_line_rejected`). The related rule for fixed things in view is `352bff2a` and still applies. Held so the listed-names rule can be measured alone (owner, 2026-12-04).

### Before players move over

- **Done, checked 2026-12-18: the 3B and 3C facility exits are locked** until the evacuation route opens (`df7d019b`, `tests/test_facility_locks.py`; the TS item in [step 3's notes](new-game-plan/step3-order-and-specs.md#later-ts-before-players-move-over) is built).
- **Done, checked 2026-12-18: the new turn's answers are connected.** Continue and go back run through `/api/v1/game-break` in `draft_mode` (`draft_web.resolve_payload`, `draft_pending.resolve_draft_warning`); the "which one?" answer is read from the next typed line (`draft_turn._current_answer`). The detour was retired on 2026-12-12 (`draft_detour` is gone), so it has no sentences or endings to connect.
- **One stored question field, two engines: no action (owner, 2026-12-18).** Both today's game and the new turn write `pending_reference_question`, but `draft_mode` is chosen per deployment, so no session mixes them; the old writer goes away when the old game is removed.
- **Limit save size: done 2026-12-18.** `draft_history.append_records` keeps only the newest 400 records (`MAX_LOG_RECORDS`, about 800 KB at 2 KB a record), which always covers the current scene; every reader of the log looks at the current scene's records or the last one. Five tests in `tests/test_draft_history.py`.
- **Players move over: decided (owner, 2026-12-28).** The `staging` and `production` channels both run the new turn; promotion is still to do.

## Rules for every session

- Keep this file short. Update [Progress](#progress), [Resume here](#resume-here) and the Spent line after every change (a merge, a paid run or its stop, a decision, a fix, a record), not only finished features, unless the owner says otherwise (owner, 2026-12-06); put build records and decisions in the matching detail file, or add one with an index line.
- Test first: nothing is built on a piece until it passes ([ladder](outcome-prototype/tdd.md#the-rule-for-every-rung)).
- Every model instruction line states when it is sent, from the scene, its current state and where safe the command ([rules](new-game-plan/instruction-trimming.md#rules-for-every-line-added-later)).
- Replaced work is deleted and bookmarked in [retired code](../docs/retired-code.md).
- No billed game-model run is approved beyond the Step 4 and Step 5 ceilings the owner set. PRs may be opened and merged until Step 5 is complete (owner, 2026-12-02).
- Claude writes all story text (owner, 2026-11-30).

## Resume here

**2026-12-18: Step 4 is done (owner). The suite is being pared down while the story is still changing.**

- **Step 4 code is retired.** The experiment modules, their runners, tests and frozen-request checks are deleted and bookmarked in [retired code](../docs/retired-code.md); the run data and design records for Step 4, the screenplay-form trial and the old playthrough walks are deleted too (git history has them). The turn pipeline the game uses (`draft_*`) stays.
- **Test audit: merged (PRs 976, 977); see [test-suite audit](test-suite-audit.md).** Families 1 and 2, the Step 4 tests, the slowest-20 pass and pool batch 1 are done; the rest of the redundant pool is cheap engine and compiler rule tests and is kept. The carry-matrix test is redone as a bounded per-scene check, and the over-10-second tests are fixed (rule: none allowed). Open there: re-enable the `story_in_flux` files when the story locks.
- **Nightly:** green on `main` (coverage nightly, 2026-12-18). Eight whole-story files and the route-pinning journey tests stay parked behind `--run-in-flux` until the story is locked.
- **Story:** the new turn's playthrough fixes (PRs 968 to 972), the 1A pacing fixes (PR 974) and the three drawer faults (PR 975) are merged. The story is still being finished; staging runs the new turn and nothing is promoted yet.
- **PR 981 playthrough:** the revised Playwright route completed all nine scenes on staging `573e65a8` in 68 submissions and 69 committed turns. It verified the 2B voice recognition, the 3C authorization handoff to Josephine, and the browser ending after the timed evacuation recovery. The canon judge failed all nine scenes. The draft API returned no reveal bundles, so the judge lacked delivery provenance for its protected-fact verdicts. Evidence is in `artifacts/staging-playthrough-revised.22GxTB/`.
- **Park and freight terminal rewrite:** the 1B dead drop now shows the token rubbing and Josephine's underlined number. The 1C crossing cue recalls that number beside the one Claire saw, before the player chooses the watch or service route. Local draft replays cover rereading the paper and both ramp outcomes. The revised story is pending a hosted playthrough.
- **1B introduction:** asking the stranger about Josephine or showing him the photograph now gives him a spoken introduction on the turn his name unlocks. Local draft tests exercise both orders.
- **1A chair and drawer:** tests reproduced the duplicate seating line and missed initials before the fix. The draft renderer reserves boarding text for vehicle entry. Inspecting the workstation or its markings gives the authored clue, and the disclosure guard protects the letters until the initials are found. PR #989 carries the fix. The new story revision has not been playtested on staging.
- **1A staged room:** rebuilt the PR #980 sequence and the PR #983 door fix in the working tree on `e2c1c424`. The tea cools on the third turn. The door deduction follows a close inspection or a beat due from turn four in the house or side yard. The calendar and drawer hint follow in the kitchen, and the patrol takes priority once it arrives. The coverage run reached 91.06%. After updating the condition-field inventory, the nightly-enabled rerun passed 5,531 tests with one skip. The 16 new regressions, 410 Worldkeeper tests, 208 frontend tests and frontend build passed. The opt-in journey checks still reproduce two prefix comparisons and a 3C reveal expectation that fail on the base checkout. Hosted verification is pending.
- **PR #990 review fixes:** the review reproduced premature door deductions, an authored cue that could disclose unread initials, and a failed search that could suppress text recorded as delivered. The follow-up expands the door guard, validates the cue before publishing it, and keeps authored deliveries when the failed search replaces the model’s prose. Direct inspection and the timed backstop both defer once the patrol arrives. The targeted run passed 414 tests, and the follow-up covers 31 staged-room regressions plus legacy first-turn inspection.
- **Step 5 is not run.** It still needs the hidden 24-case file, final passes on several proofs and the open items below; see [preconditions](new-game-plan/step5-run/preconditions.md).
- **Spent:** about $3.39 of the 4,500 request / $4.95 ceiling (ledgers total 3,374 rows, 2026-12-15), plus under $0.03 for the 2026-12-18 drawer replay and about $0.023 (23 requests, estimate 30 / $0.03) for the 2026-12-18 M8 rerun, and about $0.03 (31 requests, estimate 45 / $0.05) for the 2026-12-18 M8 crafting proof, plus about $0.06 (about 55 requests, estimates 25, 9, 9) for three follow-up proofs the same day, and about $0.024 (24 requests, estimates 12 and 12) for the two M6 role-marking proofs.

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
- [E14 finish and the play-on decision](new-game-plan/e14-finish.md): read this when working on the scorer, case T04, or what play does after the planned story is lost.
