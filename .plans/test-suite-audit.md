# Test-suite audit (active plan)

Owner rule, 2026-12-18: test value beats the coverage percentage. Delete, merge or loosen tests that no longer say
something true about the current game, and keep the 90% floor only as far as the kept tests earn it.

## Resume here

1. The nightly coverage run is being brought back to green on branch `plans-cleanup`. Failures fixed so far: stale
   park-bench expectation, docs path, re-entry cue test. Route-bound whole-game journey tests are parked behind
   `--run-in-flux` (marker `story_in_flux`). The whole-story carry-matrix test is being parked the same way.
2. The context coverage report (workflow `coverage context report`, now with the nightly tests and the raw data kept
   as `coverage-contexts.data` in the `test-suite-context-health` artifact) feeds the audit: per file, which lines only
   that file's tests cover.
3. Then classify every test file as keep, delete, merge or loosen, and bring the list to the owner before removing
   anything. Apply through Ringer, one family per task. Add a bookmark row to `docs/retired-code.md` for each family.

## Needs redoing regardless

- `tests/test_carry_matrix.py::test_whole_real_story_has_a_reachable_entry_state_for_every_scene` (owner, 2026-12-18):
  it searches every route through the whole story, so it can never run in under ten seconds in any version of the
  story. Parking it behind `--run-in-flux` is not the fix. Redo it as a small, bounded check (a fixed set of entry
  states, or one route per scene) that finishes in seconds, then delete this one.

## Parked until the story is locked (`story_in_flux`, run with `--run-in-flux`)

- Route-pinning journeys: `test_game_path_journeys`, `test_journey_prefix_equivalence`, `test_evidence_gap_journeys`.
- Whole-story runs, parked 2026-12-18 in the slowest-20 pass (about 136 s on one worker): `test_recovery_after_choice`, `test_narration_corpus`, `test_exit_audit`, `test_audit_budget_branches`, `test_canon_journey`, `test_spine_expected_reveals`, `test_stall_exit_audit`, `test_game_path_completion` (this one holds engine-rule tests such as "pressure event fires only once"; split those out into a small-fixture test when the story locks).
- The scheduled run of the carry-matrix workflow (manual dispatch only). The whole-story carry-matrix test itself is gone: it was replaced on 2026-12-18 by `test_every_scene_after_the_first_can_be_left_from_its_committed_entry_state`, which searches each scene alone from its committed entry snapshot with a 40-point budget (0.1 to 0.5 s per scene; scene 1A does not decide at 300 points, so `test_canonical_entry_path` covers leaving it).
- Re-enable all of them when the story is locked, then fix what drifted.

## Findings

- Hidden decay: nightly-only tests were not seen by pull-request CI, so the nightly stayed red for days and one test
  hung a whole shard for hours. Anything marked `nightly` that runs over about ten seconds needs a decision, not a
  longer timeout.
- The 2026-12-18 context report: 5,150 of 5,841 test cases cover no line that another case does not also cover.
- **Method for each batch:** compute lines that only the batch covers with every file already deleted or parked counted as gone (not the original report alone, which was computed while the Step 4 tests still existed), count only lines in modules that still exist, and check the nightly coverage gate afterwards. The analysis counts lines, not branches; the gate counts both, and sat at 91% against a 90% floor on 2026-12-18.
- **Time:** after the slowest-20 pass the default run holds about 5,900 tests. The rest of the redundant pool costs about 200 s on one worker, mostly files under 2 s that check real engine or compiler rules (kept).
- **Pool batch 1 (2026-12-18):** 14 finished experiment files deleted (3C arms, adopted-trial scorer, invitation report, affordance map, live-baseline scene state); 0 new uncovered `storygame` lines. The rest of the pool is cheap engine and compiler rule tests, kept. Open: redo the carry-matrix whole-story check as a small bounded test, then delete the old one; re-enable all `story_in_flux` files when the story locks.
- **Over-10-second rule (owner, 2026-12-18): not permitted.** Measured with one worker (`-n 0`, nightly included). Fixed on 2026-12-18: persona escalation (14 s setup, now each persona runs once, lazily; the dynamic whole-word name patterns in `knowledge.py`, `cloudflare.py` and `recent_cue.py` are now compiled once, which also speeds every real turn), mutation gate, audit budget, cmd_new position test, entry snapshots and canonical path. Shortcuts that were rejected in review: import-time work, patching production functions to return canned data, and global fixtures that change behaviour for tests that do not need it.
