# Retired code, tests and build steps

Owner rule (2026-11-29), for work under [the new game plan](../.plans/new-game-plan.md): when new code
and tests replace and subsume old ones, delete the old ones in the same work. The same applies to
finished build steps and one-off probes. Do not keep them for reference: add a bookmark here and use
git. Raw run results and design records are evidence, not code, and stay.

To read a retired file: `git show <commit>:<path>`. GitHub has a commit only after it is pushed; keep an unmerged
branch that a row names, and merge it with a merge commit so the commits survive.

## Removed

| What it was for | Paths | Last commit with it | On GitHub |
|---|---|---|---|
| The draft engine's own "tries to move ..., but it is fixed in place" reply, its free `fixed` stop, who-tried naming and the tests of that wording, replaced by one repair in which the model writes the failure | `storygame/runtime/draft_records.py`, `draft_judge.py`, `tests/test_draft_turn.py` | `b5ed8123` | yes, in `main` |
| Finished one-off plan documents from October to November 2026: the astra preregistrations, answers and fix lists, the ChatGPT prompts and plans for stuck turns, canon and the t9h routes, the richer-scene probe preregistrations, the story-data drafts and design notes, the phone-drawer diagnosis and fix evidence, the game-reimagination phase notes and the test-cleanup scans | about 115 top-level entries of `.plans/` (astra-*, canon-*, chatgpt-* except the kept ones, richer-*-probe-prereg, story-data-*, phone-drawer-diagnosis*, phone-drawer-fix-evidence, game-reimagination-phase*, `.wrangler`, `world-model-scenes`, and the rest listed by `git show --stat` on the deleting commit) | `e48c08a5` | yes |
| Ringer manifests for draft-turn build rounds 1 to 10: reply parsing, turn record, first scorer, World rungs, groups and opening, the must-not audit | `scripts/ringer/draft-turn/` | `6f1725a8` | yes |
| Ringer manifests for rounds 11 to 23: name binding, pacing counters, story edits, the world-state reader, the one-piece transaction. The round 19 spec lists the state reader's snapshot keys and failure reasons | `scripts/ringer/draft-turn/` | `6f1725a8` | yes, in `main` since PR #846 |
| One-off offline probes of six design choices, their output and write-up (a design since replaced by the contract) | `.plans/outcome-prototype/isolation/`, `isolation-tests.md` | `6f1725a8` | yes |
| One-off probes behind the gaps listed in `tdd.md`, and the check of the examples' line splits | `.plans/outcome-prototype/reconciliation-checks/` | `6f1725a8` | yes |
| The live screens' builder, sender and scorer, and their labelling and post-hoc scripts. Inputs and raw results stay | `.plans/outcome-prototype/screens/screens.py`, `screens/README.md`, `screens-run/*.py` | `6f1725a8` | yes |
| The finished ChatGPT prompt that asked for the screen design | `.plans/chatgpt-outcome-screens-prompt.md` | `6f1725a8` | yes |
| Manifests for rounds 24 and 25: names, changes and reach in the draft turn, and their tests | `scripts/ringer/draft-turn/` | `aa5265ef` | yes, in `main` since PR #846 |
| The `changes_not_built` stopgap and its test case, replaced by real changes | `storygame/runtime/draft_turn.py`, `tests/test_draft_turn.py` | `a1641e0c` | yes, in `main` since PR #846 |
| Manifests for rounds 26 and 26b: the missing-container fix, the axis and move-opening `World` methods, and the test that proves the blocked-destination rule | `scripts/ringer/draft-turn/` | `4f8cda73` | yes, in `main` since PR #846 |
| `_axis_for` and `_closed_destination`, replaced by `World.axis_for_value` and `World.containers_to_open_for_move` | `storygame/runtime/draft_changes.py` | `2c9b14e7` | yes, in `main` since PR #846 |
| Manifests for rounds 29 and 29b: the C story-YAML loader, the carry-matrix switch in three station tests, and the loader comparison test | `scripts/ringer/draft-turn/` | `fd87aed0` | yes, in `main` since PR #846 |
| The manifest for round 30: one validated libyaml reader for story files | `scripts/ringer/draft-turn/` | `4f421b9e` | yes, in `main` since PR #846 |
| The pure-Python story YAML loader, the fallback to it and the test comparing the two, replaced by `storygame/fast_yaml.py` | `storygame/story_source/reader.py`, `tests/story_source/test_reader.py` | `73ce953f` | yes |
| Manifests for rounds 31 and 32: the speed-ups behind the tests over ten seconds, and the deep `model_copy` fix | `scripts/ringer/draft-turn/` | `953bb766` | yes, in `main` since PR #847 |
| The second whole-tree read in story compile, and one capture process per prompt (`--list-beats` then one call per beat) | `storygame/story_source/compiler.py`, `factory/stations/prompt_snapshot.py` | `c18955a0` | yes, in `main` |
| The manifest for round 33, and the two free-gates tests' final re-run of the snapshot check the station had just passed | `scripts/ringer/draft-turn/`, `tests/test_factory_stations.py` | `a3674dd9` for the rechecks; `1089f449~1` for the manifest | the rechecks yes, in `main`; the manifest yes, in `main` |
| Tests of code we do not own or customise: two `ruamel` round-trip tests, and assertions on `libyaml` and `argparse` error wording | `tests/story_source/test_yamlio.py`, `tests/story_source/test_reader.py`, `tests/test_environment_smoke_direct.py` | `a3674dd9` | yes, in `main` |
| The manifest for round 34, which removed them | `scripts/ringer/draft-turn/` | `8d410e06~1` | yes, in `main` |
| Manifests for rounds 27 and 27b: the game opens containers for the player, and the fix that keeps the rest of the turn's proposal | `scripts/ringer/draft-turn/` | `d23d068b` | yes, in `main` since PR #849 |
| The `opening_not_built` stopgap, its test and its test case, replaced by engine openings | `storygame/runtime/draft_changes.py`, `tests/test_draft_turn.py` | `dff3a305` | yes, in `main` since PR #849 |
| The manifest for round 28: the clarification stop | `scripts/ringer/draft-turn/` | `fa9596e1` | yes; in `main` once PR #850 is merged |
| The `clarification_not_built` stopgap and its test case, replaced by the clarification stop | `storygame/runtime/draft_turn.py`, `tests/test_draft_turn.py` | `fa9596e1` | yes; in `main` once PR #850 is merged |
| Automated ticket-driven repair pipeline: stations, line, tickets, guard, spend ledger, judges and qualification runner; its in-use parts moved to `storygame/runtime/` before deletion | `factory/` | `4804818ff3fe5bb07bb04b306e17e005827bb5d8` | yes, in main |
| The 39 factory test files and their fixtures | `tests/test_factory_*.py`, `tests/test_final_report.py`, `tests/fixtures/factory/`, `tests/fixtures/factory_contracts/`, `tests/fixtures/final_report/` | `4804818ff3fe5bb07bb04b306e17e005827bb5d8` | yes, in main |
| Old Ringer build manifests for the dark factory and 1A stuck work | `scripts/ringer/dark-factory/`, `scripts/ringer/1a-stuck/` | `4804818ff3fe5bb07bb04b306e17e005827bb5d8` | yes, in main |
| The two dark factory plan documents: the original dark factory plan and the diagnostic qualification plan | `.plans/Continuity Initiative dark factory plan.md`, `.plans/dark-factory-diagnostic-qualification-plan.md` | `4804818ff3fe5bb07bb04b306e17e005827bb5d8` | yes, in main |
| `conflict_is_ignored`, which excluded reviewer objections quoting appended story text | `storygame/runtime/draft_reply.py`, `storygame/runtime/draft_judge.py`, `storygame/runtime/draft_turn.py`, `storygame/runtime/step4_m5.py` | `6cf4ac11` | yes, in `main` |
| Reviewer fields and repairs for command answers, change matching and conflicts, replaced by the discovery-only review | `storygame/runtime/draft_reply.py`, `draft_review.py`, `draft_judge.py`, `draft_turn.py`, `tests/test_draft_review.py` | this worktree | no |
| Finished one-off probe that compared four versions of three frozen draft requests | `scripts/ringer/step4-probe/` | `8a416f33` | yes, in `main` |
| Retired JSON form of the draft request and the hand/pocket instruction line; recover with `git show 8a416f33^:<path>` | `storygame/runtime/step4_runner.py`, `storygame/runtime/draft_request.py` | `8a416f33` | yes, in `main` |
| 2026-12-09: The 3C processing-numbers evidence-gap variation; retired with the 1C numbers-beat redesign, so bench "all" results no longer compare with earlier runs | `bench/variations/evidence-gap-processing-3c.json` | this worktree | no |
| The Step 4 cue-move adapter and its tests, replaced by pressure cues that append authored moments without sending pressure instructions to the model | `storygame/runtime/step4_cue_move.py`, `tests/test_step4_cue_move.py`, `scripts/step4_cue_move_run.py` | this worktree | no |
| The old six-start environment screen (dry matrix, fake transport, smoke) of the environment narration experiment, replaced by observation mode | `scripts/ringer/environment_narration/screen.py`, `tests/test_environment_screen.py` | this worktree | no |
| The screenplay-form request trial: a switch that added STANDING FACTS, ALREADY SHOWN and NOT KNOWN YET lists (and their instruction lines) to the narrator's request, the 1C trial driver, its scorers, blind sheet, all-scenes audit and replay audit. Not adopted: on 1C the lists cost the clue check while NOT KNOWN YET was sent (1 of 6 against 6 of 6) and, without it, tied today's request but told the handoff in the model's words more often (28 of 28 against 25 of 28). The trial found and fixed a real engine fault, kept: a person's move to a spot the world cannot hold her in is dropped and recorded instead of failing the turn. Results: .plans/new-game-plan/screenplay-form-trial-results.md, -rootcause.md, -allscenes-design.md and step4-run/ (cases, frozen requests, live lines and scores for m7-sfa to m7-sfo). The lists STANDING FACTS and ALREADY SHOWN were adopted afterwards (SFT15), without the switch; draft_screenplay.py and World.placed_people came back; NOT KNOWN YET stays retired. | `storygame/runtime/draft_screenplay.py`, `scripts/step4_1c_trial_run.py`, `scripts/screenplay_trial_score.py`, `scripts/screenplay_trial_blind_sheet.py`, `scripts/screenplay_sweep_score.py`, `scripts/screenplay_scene_audit.py`, `scripts/screenplay_replay_audit.py`, `tests/test_screenplay_licensed_terms.py`, `tests/test_screenplay_replay_audit.py`, `tests/test_screenplay_scene_audit.py`, `tests/test_screenplay_sweep_score.py`, `tests/test_screenplay_trial_b3.py`, `tests/test_screenplay_trial_briefing.py`, `tests/test_screenplay_trial_harness.py`, `tests/test_screenplay_trial_n_o.py`, `tests/test_screenplay_trial_omit.py`, `tests/test_screenplay_trial_request.py`, `tests/test_screenplay_trial_sweep.py`, `scripts/mutation_exemptions/sft2b.json`, `scripts/mutation_exemptions/sft2c.json`, `scripts/mutation_exemptions/sft3.json`, `scripts/mutation_exemptions/sft6.json`, `scripts/mutation_exemptions/sft7.json`, `scripts/mutation_exemptions/sft8.json`, `scripts/mutation_exemptions/sft9.json`, `scripts/mutation_exemptions/sft10.json`, `scripts/mutation_exemptions/sft11.json`, `scripts/mutation_exemptions/sft12.json`, `scripts/mutation_exemptions/sft13.json`, `World.placed_people` | `ff8e7043` | yes, on branch screenplay-allscenes |

Ringer's hidden checks and build inputs live outside git in `~/dev/ringer-work/draft-turn-bridge/`.
They cannot be recovered from GitHub.

## Still in today's game, to remove at cut-over

The new turn path is off for players, so it has replaced nothing yet. Each item below goes, with its
tests, in the change that moves players onto its replacement. The
[contract](../.plans/outcome-prototype/contract.md#isolation) forbids the new path from calling them.

| Old piece | Replaced by |
|---|---|
| `reference_resolution` (its question text now lives in `engine_text`, which stays), `reference_binding`, `recent_cue` | draft reply names bound by `draft_names`; the contract's clarification |
| Opportunity-row `Needs` lists | Removed because they read as command requirements; reach is still checked when opportunities are offered and again after a reply (`storygame/runtime/draft_request.py`, `draft_wire.py`) |
| `match_traversal_command` | `move` changes (travel is not built, and no rung owns it yet) |
| `seating`, `taking`, boarding and standing command steps | proposed changes with `World` reach and engine-added openings |
| the command matching in `fixed_refusal` (its reply text stays; its name helpers now live in `engine_text`) | the fixed check on attempted effects (E4) |
| `item_facts` capture | `additions` and `changes` (E3, E6) |
| `candidate_matcher` and model reveal matching | discovery handles and review (E5) |
| today's `RuntimeEngine.turn` narration path | the draft turn, once the evaluation passes |
| `draft_turn` replay parameters and stand-in calls | Re-running the whole piece transaction to replay an already-obtained draft while retrying review or repair; replaced by typed preparation and reply-only judging. |
| the detour offer (`draft_detour`: reply field `detour`, three offer lines, the `d1` detour facts and their won / left / out of time ends) | nothing: the nudges and cues pressure the main goals; only the off-route return to the planned route stays (`draft_route`) |
| 2026-12-18 test audit, family 1: tests of finished one-off experiment scripts (environment-narration enforce, shadow, drain, t9 run-manifest and calibration reports; live-baseline harness; adopted-trial driver; affordance digest and 3C probes). The scripts under `scripts/ringer/` stay; recover the tests with `git show 4693235f:<path>` | `tests/test_enforce_*.py`, `test_shadow_*.py`, `test_t9[cdeh]_run_manifests.py`, `test_drain_condition_*.py`, `test_live_baseline_{default_output,request_identity}.py`, `test_environment_{baseline,classifier_smoke,smoke_direct}.py`, `test_verifier_calibration.py` and 12 more | `4693235f` | yes, on `plans-cleanup` |
| 2026-12-18 test audit, family 2: tests that pinned the wording and placement of the then-current scenes (spine prompts for 1A to 3AB, `richer_*` scene pins, frozen-prompt replay, lighthouse discovery copy, early 1A photo sentences). The context coverage report showed none covered a `storygame` line other tests missed; recover with `git show 48edb471:<path>` | `tests/test_{1a,1b,2a,2b,2c,3ab}_spine_prompts.py`, `test_richer_{1a_fixes,1b,1b_value,1c_voice,2a,2b,overprojection}.py`, `test_frozen_prompts.py`, `test_lighthouse_discovery_copy.py`, `test_early_1a_photo_sentences.py` | `48edb471` | yes, on `plans-cleanup` |
| 2026-12-18 test audit: finished Step 4 pieces with no remaining user, the M4 and M5 runners, the replay driver, the review adapter and the matcher, plus their tests and the Step 4 entry-point test (Step 4 is done, owner); recover with `git show 9e2a0969:<path>` | `storygame/runtime/step4_{m4,m5,replay,review,matcher}.py`, `tests/test_step4_{m4,m5,replay,review,matcher,entry_points}.py` | `9e2a0969` | yes, on `plans-cleanup` |
