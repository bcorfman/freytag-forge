from common import *
SPEC = r'''TASK (B: one command that rebuilds every derived file). Today, after any story or model-request change, a worker must run by hand: entry snapshots, three frozen-request dry runs plus the frozen-hash file, the coverage ledger and the test-duration manifest, and a pinned schema hash in a test. Missing one fails a later check (the M6 pressure task left a stale shard row). Add ONE command that does all of it, and a `--check` mode that changes nothing and fails when anything is stale.

Command: `.venv/bin/python -m storygame.runtime.sync_derived [--check]` (new module storygame/runtime/sync_derived.py). Study first, reuse and do not reimplement: storygame/runtime/entry_snapshots.py (write_entry_snapshots, check_entry_snapshots, main), storygame/runtime/step4_proofs.py and step4_cues.py (their `dry-run` commands), .plans/new-game-plan/step4-run/frozen-sha256.json (four entries: dry/payloads.jsonl, dry/m6/payloads.jsonl, dry/m7/payloads.jsonl, dry/c/payloads.jsonl; the dry/c entry is NEVER changed because the matcher is not touched), scripts/qualification/coverage_ledger.py (`--write PATH`), scripts/regen_shard_durations.py (`--missing-only`), tests/test_package_view_scope.py (EXPECTED_SCHEMA_HASH and its _schema_hash helper), tests/test_coverage_ledger.py, tests/test_regen_shard_durations.py, and the REFREEZE steps this repository's earlier tasks used: step4_proofs dry-run --cases .plans/new-game-plan/step4-run/cases.json (writes payloads.jsonl, summary.json, dry-run.md into the out directory; they live in .plans/new-game-plan/step4-run/dry/), step4_cues dry-run for cases-m6.json -> dry/m6 and cases-m7.json -> dry/m7.

Design: a list of named STEPS in a fixed order, each producing the expected bytes for the files it owns and comparing them to disk. The runner writes the differing files (default mode) or only reports them (--check). Order: 1 story_fmt and story_names (story CLI `fmt --check` and `names --check`: these only check; a failure stops the run and says to fix the story first), 2 entry_snapshots, 3 frozen_requests (gate S dry run into dry/, m6, m7), 4 frozen_hashes (rewrite the three sha entries from the files just built; leave the dry/c entry alone), 5 schema_hash (compute with the same helper the test uses and rewrite only the EXPECTED_SCHEMA_HASH value in tests/test_package_view_scope.py), 6 coverage_ledger (.plans/qualification/coverage-ledger.md via the ledger tool), 7 shard_durations (add rows for new test files, remove rows for files that no longer exist, keep all other rows and the file's formatting). Print one line per step: `<name>: unchanged` or `<name>: wrote <n> file(s)` (default mode) or `<name>: STALE <n> file(s): <paths>` (--check). Exit code 0 when nothing is stale (--check) or after a successful write; 1 when --check finds any stale file; 2 when a step errors (print the step name and the error, stop). It must be idempotent: a second run changes nothing. Do not run any model or network. If a step needs a long dry run, that is fine; the whole command should finish in under 3 minutes.

Document it in ONE place: add a short paragraph to docs/contributor-guide.md (find the right section by reading its headings; one paragraph: when to run it and what it covers) and one line to docs/testing-runbook/local-checks.md. Do not edit other docs.

NEW TESTS (exact names, new file tests/test_sync_derived.py; unit tests with a tmp_path and FAKE steps injected into the runner, so no real dry run happens; each asserts exact output lines and exit codes):
- test_sync_writes_changed_outputs_and_reports_unchanged_ones  (two fake steps: one with a differing file gets rewritten and prints "<name>: wrote 1 file(s)", one in sync prints "<name>: unchanged"; the file contents on disk equal the expected bytes)
- test_sync_check_mode_writes_nothing_and_exits_1_naming_stale_steps  (file on disk is unchanged afterwards; the line is "<name>: STALE 1 file(s): <path>")
- test_sync_check_mode_exits_0_when_everything_is_in_sync
- test_sync_stops_at_a_failing_step_and_exits_2_naming_it  (later steps never run)
- test_sync_steps_run_in_the_documented_order  (the REAL step registry lists exactly: story_fmt, story_names, entry_snapshots, frozen_requests, frozen_hashes, schema_hash, coverage_ledger, shard_durations; no step is executed)
- test_sync_never_touches_the_matcher_hash  (the frozen_hashes step, run on a tmp copy of a four-entry frozen-sha256.json, leaves the dry/c entry byte-identical)
- test_shard_durations_step_adds_new_files_and_removes_deleted_ones  (tmp tests dir and manifest)
'''
CHECK = r'''$PY -m storygame.runtime.sync_derived --check > $W/out/sync0.log 2>&1 || { cat $W/out/sync0.log | tail -30; echo "the committed tree must already be in sync"; exit 1; }
# the check mode must notice a real story change: add a comment line to a scene, expect exit 1, restore it
cp data/stories/continuity-initiative/source/scenes/2B.yaml $W/out/2B.bak
echo "# stale probe" >> data/stories/continuity-initiative/source/scenes/2B.yaml
if $PY -m storygame.runtime.sync_derived --check > $W/out/sync1.log 2>&1; then
  cp $W/out/2B.bak data/stories/continuity-initiative/source/scenes/2B.yaml
  echo "sync_derived --check did not notice a changed story file"; exit 1
fi
grep -q "STALE" $W/out/sync1.log || { cp $W/out/2B.bak data/stories/continuity-initiative/source/scenes/2B.yaml; echo "no STALE line in the check output"; tail -20 $W/out/sync1.log; exit 1; }
# default mode repairs it, and a second run changes nothing
$PY -m storygame.runtime.sync_derived > $W/out/sync2.log 2>&1 || { cp $W/out/2B.bak data/stories/continuity-initiative/source/scenes/2B.yaml; tail -20 $W/out/sync2.log; exit 1; }
before=$(git status --porcelain; git diff | md5sum)
$PY -m storygame.runtime.sync_derived > $W/out/sync3.log 2>&1 || { tail -20 $W/out/sync3.log; exit 1; }
after=$(git status --porcelain; git diff | md5sum)
cp $W/out/2B.bak data/stories/continuity-initiative/source/scenes/2B.yaml
[ "$before" = "$after" ] || { echo "a second sync run changed files (not idempotent)"; exit 1; }
$PY -m storygame.runtime.sync_derived > $W/out/sync4.log 2>&1 || { tail -20 $W/out/sync4.log; exit 1; }
$PY -m storygame.runtime.sync_derived --check > $W/out/sync5.log 2>&1 || { tail -20 $W/out/sync5.log; echo "tree not back in sync after restoring the story"; exit 1; }
git diff --stat -- data .plans tests/test_package_view_scope.py tests/shard_durations.json | tail -3
'''
names=["test_sync_writes_changed_outputs_and_reports_unchanged_ones","test_sync_check_mode_writes_nothing_and_exits_1_naming_stale_steps","test_sync_check_mode_exits_0_when_everything_is_in_sync","test_sync_stops_at_a_failing_step_and_exits_2_naming_it","test_sync_steps_run_in_the_documented_order","test_sync_never_touches_the_matcher_hash","test_shard_durations_step_adds_new_files_and_removes_deleted_ones"]
allowed="^storygame/runtime/sync_derived\\.py$|^tests/test_sync_derived\\.py$|^tests/shard_durations\\.json$|^docs/contributor-guide\\.md$|^docs/contributor-guide/|^docs/testing-runbook/local-checks\\.md$"
m = manifest("t6", SPEC, CHECK, allowed, "One sync_derived command rebuilds every derived file, --check detects a changed story, a second run is idempotent, and the new tests pass.", names, 3600)
write("t6", m)
