from common import *
COMMON = r'''BOUNDARY: you add tests ONLY. Do not edit any file under storygame/, scripts/ or docs/. If a function cannot be tested without a source change, skip it and say which one in your final message. Every test is hermetic: no network, no credentials, no billed call. Where a function builds a live transport (live_transport, jev_transport, make_jev_transport) or reads CLOUDFLARE_WORKER_URL, monkeypatch that boundary with a fake that RAISES AssertionError if it is ever called unexpectedly, and use monkeypatch.setenv/delenv for the environment. Use tmp_path for every file you write; never write under .plans/. Entry points are called as functions with monkeypatch.setattr(sys, "argv", [...]) and capsys; assert the exact exit code (pytest.raises(SystemExit) with .value.code), the exact printed line, and the files written. Prefer ONE parametrized test over several near-identical ones. Never pass --cov. Time every new test with --durations=10 and report any over 10 seconds.
WHY: the nightly coverage gate (90%) fails at 89.2% and these entry points are the largest never-executed code: tests that pin their refusals (no approval file, missing URL, wrong frozen hash) are also the safety guards for billed runs, so assert the REFUSAL behaviour, not just the happy path.
'''
SPEC_A = COMMON + r'''
TASK: new file tests/test_step4_entry_points.py (add a row for it to tests/shard_durations.json with its measured seconds). Cover the command-line entry points of the Step 4 proof drivers, reading each function first:
- storygame/runtime/step4_replay.py `main` (subcommands `c` and `m5`): refusal exit code 2 when the approval file is missing/wrong scope; refusal when CLOUDFLARE_WORKER_URL is unset; happy path with `run_c` / `run_m5_arm` and the transports monkeypatched to fakes, asserting the printed JSON summary keys.
- storygame/runtime/step4_live.py `main` (subcommands `smoke` and `run`), `run_smoke` (with fake llama and jev transports and tiny fixture inputs in tmp_path) and `frozen_hash_for` (given a frozen-json in tmp_path: the hash for a path, and the error for a path that is not listed).
- storygame/runtime/step4_live_cues.py `main` (`run --proof m6|m7`, refusals and a happy path with the runner monkeypatched).
- storygame/runtime/step4_m5.py `main` (`build` and `score` with tiny fixtures in tmp_path), step4_m4.py `main` (`score`), step4_matcher.py `_dry_run` and `main`, step4_proofs.py `main` and step4_cues.py `main` (their `dry-run` subcommand with a tiny cases file in tmp_path, or a monkeypatched builder if the real inputs are slow).
NEW TESTS (exact names; each may be parametrized):
- test_replay_main_refuses_without_a_valid_approval
- test_replay_main_refuses_when_the_worker_url_is_missing
- test_replay_main_prints_the_summary_for_both_subcommands
- test_live_main_refuses_without_approval_or_url
- test_live_main_prints_the_summary_for_smoke_and_run
- test_run_smoke_uses_only_the_injected_transports
- test_frozen_hash_for_reads_the_listed_hash_and_rejects_an_unlisted_path
- test_live_cues_main_refuses_and_runs
- test_m5_main_builds_and_scores_a_tiny_proof
- test_m4_main_scores_a_tiny_proof
- test_matcher_dry_run_and_main_write_their_outputs
- test_proofs_and_cues_main_dry_run_write_their_outputs
'''
SPEC_B = COMMON + r'''
TASK: new file tests/test_entry_points_misc.py (add a row for it to tests/shard_durations.json with its measured seconds). Cover these functions that no test currently runs, reading each first:
- storygame/runtime/sync_derived.py: `_schema_hash`, `_shard_durations`, `_dry_run`, `_entry_snapshots`, `_coverage_ledger` (call through the module's own command functions with the step runners/subprocess boundary monkeypatched or pointed at a tmp copy; assert the unchanged/rewritten/mismatch outputs and the `--check` exit code; the existing tests/test_sync_derived.py shows the style: do not duplicate what it already pins).
- storygame/story_cli.py `_lock`, `_lock_report`, `_run_lock` (the lock subcommand: a story in tmp_path or a monkeypatched lock function; assert the report text and exit code).
- storygame/story_source/lookup.py `_source_outcome`, `_source_entity`, `_source_ending`, `_source_outline`, `_source_exit_scene`, `_source_beat` (one parametrized test over the real continuity-initiative source, asserting each returns the expected source address text for a known id), storygame/story_source/identity.py `_model_ids`, storygame/story_source/c_world.py `build_deliveries`.
- storygame/audit.py `main`, storygame/audit_budget.py `main`, storygame/story_package/authoring_view.py `_main` (argv + capsys; exact exit code and the first printed line; use tmp_path outputs).
NEW TESTS (exact names; each may be parametrized):
- test_sync_derived_schema_hash_and_shard_durations_steps
- test_sync_derived_dry_run_entry_snapshots_and_coverage_ledger_steps
- test_story_cli_lock_reports_and_exits
- test_lookup_source_helpers_return_the_address_text
- test_identity_model_ids_lists_the_declared_models
- test_c_world_build_deliveries_builds_each_delivery
- test_audit_mains_print_their_reports
- test_authoring_view_main_writes_its_view
'''
for key, spec, names in (("t11a", SPEC_A, ["test_replay_main_refuses_without_a_valid_approval","test_replay_main_refuses_when_the_worker_url_is_missing","test_replay_main_prints_the_summary_for_both_subcommands","test_live_main_refuses_without_approval_or_url","test_live_main_prints_the_summary_for_smoke_and_run","test_run_smoke_uses_only_the_injected_transports","test_frozen_hash_for_reads_the_listed_hash_and_rejects_an_unlisted_path","test_live_cues_main_refuses_and_runs","test_m5_main_builds_and_scores_a_tiny_proof","test_m4_main_scores_a_tiny_proof","test_matcher_dry_run_and_main_write_their_outputs","test_proofs_and_cues_main_dry_run_write_their_outputs"]),
    ("t11b", SPEC_B, ["test_sync_derived_schema_hash_and_shard_durations_steps","test_sync_derived_dry_run_entry_snapshots_and_coverage_ledger_steps","test_story_cli_lock_reports_and_exits","test_lookup_source_helpers_return_the_address_text","test_identity_model_ids_lists_the_declared_models","test_c_world_build_deliveries_builds_each_delivery","test_audit_mains_print_their_reports","test_authoring_view_main_writes_its_view"])):
    f = "test_step4_entry_points" if key=="t11a" else "test_entry_points_misc"
    allowed=f"^tests/{f}\\.py$|^tests/shard_durations\\.json$"
    write(key, manifest(key, spec, "", allowed, f"tests/{f}.py covers the never-run entry points with hermetic fakes and passes the quick tier.", names, 3000))
