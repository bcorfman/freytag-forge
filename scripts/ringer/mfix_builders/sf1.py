from common import *
FILES = ["storygame/runtime/sync_derived.py", "scripts/story_golden.py"]
SPEC = r'''TASK SF1 (owner-approved 2026-12-15, screenplay-form consolidation, decisions 3 and 3b): make `.venv/bin/python -m storygame.runtime.sync_derived` (1) regenerate the story golden file tests/golden/continuity_universe.json and (2) refuse any change to the seven finished-proof payload files, which become pinned records. No story file, frozen request, entry snapshot or golden VALUE may change in this task.
CHANGES:
1. scripts/story_golden.py: add `golden_bytes(story_root: Path) -> bytes` returning `(json.dumps(compute(story_root), indent=2, sort_keys=True) + "\n").encode("utf-8")`; make `--write` use it. `--check` behaviour and messages stay exactly as they are.
2. storygame/runtime/sync_derived.py:
   - add a module constant PROOF_RECORDS, a tuple of these seven paths in this order:
     .plans/new-game-plan/step4-run/dry/m6-cuemove/payloads.jsonl
     .plans/new-game-plan/step4-run/dry/m7-1c/payloads.jsonl
     .plans/new-game-plan/step4-run/dry/m7-1cb/payloads.jsonl
     .plans/new-game-plan/step4-run/dry/m7-1cc/payloads.jsonl
     .plans/new-game-plan/step4-run/dry/m7-1cd/payloads.jsonl
     .plans/new-game-plan/step4-run/dry/m7-lighthouse/payloads.jsonl
     .plans/new-game-plan/step4-run/dry/m7-nudge/payloads.jsonl
   - add a build function `_story_golden(root)` returning `{root / "tests/golden/continuity_universe.json": story_golden.golden_bytes(STORY_ROOT)}`.
   - add a build function `_proof_records(root)` that reads `root / ".plans/new-game-plan/step4-run/frozen-sha256.json"`. For each path in PROOF_RECORDS:
     - if the key is missing, raise RuntimeError(f"proof record is not pinned: {path}")
     - if the sha256 of `root / path` differs from the pinned value, raise RuntimeError(f"proof record changed: {path}; proof records are never rebuilt")
     - otherwise include `{root / path: <its current bytes>}` in the result, so the step reports "unchanged". It never writes a record.
   - STEPS becomes, in this order: story_fmt, story_names, entry_snapshots, frozen_requests, frozen_hashes, proof_records, schema_hash, story_golden, coverage_ledger, shard_durations.
3. .plans/new-game-plan/step4-run/frozen-sha256.json: add the seven PROOF_RECORDS paths as keys, each set to the sha256 of the committed file. Keep every existing key and value. Keep the file's existing format (2-space indent, sorted keys, newline at the end). Do not change any other file under .plans.
4. docs/contributor-guide.md, lines 31-32 only. Say that sync_derived also refreshes the story golden, so a count change shows as a git diff to review. Say that it checks the seven proof payloads, which are pinned records and are never rebuilt.
OLD TESTS TO UPDATE (only these):
- tests/test_sync_derived.py::test_sync_steps_run_in_the_documented_order: the new ten-name tuple above.
- tests/test_sync_derived.py::test_sync_never_touches_the_matcher_hash: add the key ".plans/new-game-plan/step4-run/dry/m7-1cd/payloads.jsonl" with value "record" to `original`, and assert it is unchanged after write_frozen_hashes.
tests/test_story_golden.py must pass unchanged.
EXACT NEW TESTS (names exact). Put them in tests/test_sync_derived.py. Write them FIRST and see each fail on its assertion; say in your final message what the first failure was. Each must run under 10 s.
- test_story_golden_step_writes_the_same_bytes_as_story_golden_write: `sync_derived._story_golden(tmp_path)` returns exactly one path, `tmp_path / "tests/golden/continuity_universe.json"`. Its bytes equal `(json.dumps(story_golden.compute(Path("data/stories/continuity-initiative")), indent=2, sort_keys=True) + "\n").encode("utf-8")`, and also equal `Path("tests/golden/continuity_universe.json").read_bytes()`.
- test_sync_check_reports_a_stale_golden_and_writes_nothing: write a golden under tmp_path whose JSON has "storylet_count": 70. `sync_derived.run(tmp_path, check=True, steps=(the story_golden Step from STEPS,))` returns 1. stdout starts with "story_golden: STALE 1 file(s): ". The file still holds 70.
- test_proof_records_step_passes_when_every_record_matches_its_pinned_hash: monkeypatch `sync_derived.PROOF_RECORDS = (".plans/x/payloads.jsonl",)`. Write that file under tmp_path, and write tmp_path/.plans/new-game-plan/step4-run/frozen-sha256.json mapping the path to its sha256. run(tmp_path, check=True, steps=(the proof_records Step,)) returns 0, and stdout equals "proof_records: unchanged\n".
- test_proof_records_step_fails_and_names_the_changed_record: same setup, but the pinned hash is of different bytes. run returns 2. stdout equals "proof_records: error: proof record changed: .plans/x/payloads.jsonl; proof records are never rebuilt\n". The file bytes are unchanged.
- test_proof_records_step_fails_when_a_record_is_not_pinned: frozen-sha256.json without that key. run returns 2, and stdout contains "proof record is not pinned: .plans/x/payloads.jsonl".
- test_every_proof_record_is_pinned_in_frozen_sha256: `sync_derived.PROOF_RECORDS` equals the literal seven-path tuple above. Each path is a key of the real .plans/new-game-plan/step4-run/frozen-sha256.json, and its value equals the sha256 of the real file.
Edit only: storygame/runtime/sync_derived.py, scripts/story_golden.py, tests/test_sync_derived.py, .plans/new-game-plan/step4-run/frozen-sha256.json, docs/contributor-guide.md. Add no new test file. Do not run sync_derived without --check.
''' + "\n" + pack(["storygame/runtime/sync_derived.py"], ["Step", "run", "write_frozen_hashes", "_frozen_hashes", "_schema_hash"]) + "\n" + pack(["scripts/story_golden.py"], ["compute", "main"]) + "\n" + impact(FILES, ["STEPS", "write_frozen_hashes", "compute", "run"])
names = ["test_story_golden_step_writes_the_same_bytes_as_story_golden_write", "test_sync_check_reports_a_stale_golden_and_writes_nothing", "test_proof_records_step_passes_when_every_record_matches_its_pinned_hash", "test_proof_records_step_fails_and_names_the_changed_record", "test_proof_records_step_fails_when_a_record_is_not_pinned", "test_every_proof_record_is_pinned_in_frozen_sha256"]
CHECK = r'''grep -q '"story_golden"' tests/test_sync_derived.py || { echo "the step-order test must name story_golden"; exit 1; }
grep -q '"proof_records"' tests/test_sync_derived.py || { echo "the step-order test must name proof_records"; exit 1; }
timeout 400 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { cat $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
grep -q "^story_golden: unchanged" $W/out/sync.log || { cat $W/out/sync.log; echo "story_golden step missing or stale"; exit 1; }
grep -q "^proof_records: unchanged" $W/out/sync.log || { cat $W/out/sync.log; echo "proof_records step missing or failing"; exit 1; }
bad=$(git status --porcelain -- data tests/golden .plans/new-game-plan/step4-run/dry || true)
[ -z "$bad" ] || { echo "no story, golden, frozen request or proof record file may change: $bad"; exit 1; }
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 4 tests/test_sync_derived.py tests/test_story_golden.py tests/test_step4_replay.py > $W/out/wide.log 2>&1 || { tail -30 $W/out/wide.log; exit 1; }
'''
allowed = "^storygame/runtime/sync_derived\\.py$|^scripts/story_golden\\.py$|^tests/test_sync_derived\\.py$|^\\.plans/new-game-plan/step4-run/frozen-sha256\\.json$|^docs/contributor-guide\\.md$"
write("sf1", manifest("sf1", SPEC, CHECK, allowed, "sync_derived regenerates the story golden and refuses any change to the seven pinned proof-record payloads; sync_derived --check is clean; no story, frozen request or golden value changed.", names, 3000, 8))
