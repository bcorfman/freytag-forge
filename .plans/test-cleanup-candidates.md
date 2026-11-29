# Test cleanup candidates (for the owner's approval; nothing deleted)

2026-11-29. Asked for under [the new game plan](new-game-plan.md). Counts are tests collected by the
default run (5,928); seconds are from `tests/shard_durations.json` and are rough.

## List A: tests that use only old experiment scripts (30 files, 286 tests, about 9 s)

They import no `storygame`, `bench`, `factory` or `worldkeeper` module directly. Their scripts may.
Delete each test with the scripts nothing else uses; raw results and design records stay.

| Script folder (`scripts/ringer/`) | Last change | Plan status found | Can the folder's code all go? |
|---|---|---|---|
| `astra` | 2026-10-17 | named by the 2C plan | yes, apart from one old manifest that names it |
| `affordance` | 2026-10-27 | no plan names it | no: four test files that use live code also load it |
| `environment_narration` | 2026-11-20 | [plan](grounded-llm-environment-narration.md) header still says **in progress** (2026-10-25) | no: list B |
| `transcript_1a` | 2026-11-19 | [plan](1a-transcript-continuity-plan.md) header still says **in progress** (2026-10-24) | no: list B |

Approval therefore also means treating those two unfinished plans as abandoned.

- `tests/test_affordance_digest.py`
- `tests/test_drain_condition_corpus.py`
- `tests/test_drain_condition_heldout.py`
- `tests/test_enforce_drain_report.py`
- `tests/test_enforce_report.py`
- `tests/test_enforce_report_scope.py`
- `tests/test_enforce_report_t9c.py`
- `tests/test_enforce_report_t9d.py`
- `tests/test_enforce_report_t9h.py`
- `tests/test_enforce_report_timing.py`
- `tests/test_enforce_stage1_harness.py`
- `tests/test_enforce_stage2_harness.py`
- `tests/test_environment_baseline.py`
- `tests/test_environment_classifier_smoke.py`
- `tests/test_environment_screen.py`
- `tests/test_environment_smoke_direct.py`
- `tests/test_hidden_clues_smoke_report.py`
- `tests/test_live_baseline_request_identity.py`
- `tests/test_refusal_checker.py`
- `tests/test_shadow_report.py`
- `tests/test_shadow_sample2_harness.py`
- `tests/test_shadow_sample2_topup_harness.py`
- `tests/test_shadow_sample2_topup_manifests.py`
- `tests/test_shadow_sample3_postchange_harness.py`
- `tests/test_t9c_run_manifests.py`
- `tests/test_t9d_run_manifests.py`
- `tests/test_t9e_run_manifests.py`
- `tests/test_t9h_run_manifests.py`
- `tests/test_verifier_calibration.py`
- `tests/test_x1_condition_count.py`

## List B: not reviewed yet (14 files, 124 tests, about 30 s)

Tests that load `environment_narration` or `transcript_1a` **and** live code (`observation_*`,
`live_baseline_*`, `opening_*`, `seat_scope`, `hidden_bench_1b2_capture`). Some may be the only tests
of behaviour players use today. Each needs reading before it goes on a list.

## Kept

- `stage7`: the testing runbook names its door probe and `pyproject.toml` imports from it.
- Tests of tools still in use (`review_risk.py`, `quick_suite.py`, coverage and staging scripts).
- Shared engine tests, and the old game's tests until players move.

## What this does and does not save

List A is about 5% of the tests and about 1% of the recorded test time. Time sits in a few slow
files (for example `test_recovery_after_choice.py` 53 s, `test_narration_corpus.py` 37 s,
`test_frozen_prompts.py` 35 s). The two largest recorded, the journey files, run only nightly.
Speeding up the suite is a separate pass over the slow files.
