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

## Parked until the story is locked (`story_in_flux`)

- `tests/test_game_path_journeys.py`, `tests/test_journey_prefix_equivalence.py`, `tests/test_evidence_gap_journeys.py`
  pin the route through the current 1A reveals.
- The carry-matrix whole-story test above, and the scheduled run of the carry-matrix workflow.

## Findings

- Hidden decay: nightly-only tests were not seen by pull-request CI, so the nightly stayed red for days and one test
  hung a whole shard for hours. Anything marked `nightly` that runs over about ten seconds needs a decision, not a
  longer timeout.
- The 2026-12-18 context report: 5,150 of 5,841 test cases cover no line that another case does not also cover.
