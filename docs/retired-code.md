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
| Finished one-off probe that compared four versions of three frozen draft requests | `scripts/ringer/step4-probe/` | `8a416f33` | yes, in `main` |
| Retired JSON form of the draft request and the hand/pocket instruction line; recover with `git show 8a416f33^:<path>` | `storygame/runtime/step4_runner.py`, `storygame/runtime/draft_request.py` | `8a416f33` | yes, in `main` |
| 2026-12-09: The 3C processing-numbers evidence-gap variation; retired with the 1C numbers-beat redesign, so bench "all" results no longer compare with earlier runs | `bench/variations/evidence-gap-processing-3c.json` | this worktree | no |
| The Step 4 cue-move adapter and its tests, replaced by pressure cues that append authored moments without sending pressure instructions to the model | `storygame/runtime/step4_cue_move.py`, `tests/test_step4_cue_move.py`, `scripts/step4_cue_move_run.py` | this worktree | no |
| The old six-start environment screen (dry matrix, fake transport, smoke) of the environment narration experiment, replaced by observation mode | `scripts/ringer/environment_narration/screen.py`, `tests/test_environment_screen.py` | this worktree | no |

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
