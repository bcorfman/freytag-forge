from light import *

# Owner, 2026-12-18: Step 4 is done. Part 2a of the Step 4 removal: take the Step 4 frozen-request and proof-record
# steps out of sync_derived and the tests that import Step 4 modules only for them, so part 2b can delete the modules.
SPEC = r'''TASK STEP4SYNCDROP (no model or network call). Cut every link from the live code and the kept tests to the Step 4 experiment modules, so they can be deleted next. Step 4 is finished.

1. storygame/runtime/sync_derived.py: remove the three steps `frozen_requests`, `frozen_hashes` and `proof_records` from STEPS, and delete what only they used: RUN_ROOT, FROZEN_HASHES, PROOF_RECORDS, `_dry_run`, `_frozen_requests`, `write_frozen_hashes`, `_frozen_hashes`, `_proof_records`, and any import left unused afterwards (for example hashlib, json or tempfile only if nothing else uses them). Keep every other step (story_fmt, story_names, entry_snapshots, schema_hash, story_golden, coverage_ledger, shard_durations) and `run`/`main` exactly as they behave now. The module must no longer mention step4 anywhere.
2. tests/test_sync_derived.py and tests/test_entry_points_misc.py: delete the tests that exercise only the removed steps (the dry-run, frozen-hash and proof-record tests), and fix any assertion that lists the step names or counts them so it matches the seven remaining steps. Keep every test of a remaining step. Neither file may mention step4 afterwards.
3. tests/test_draft_live.py: delete the last test, `test_step4_review_omits_payload_and_draft_omits_instructions`, and the line `from storygame.runtime.step4_runner import Step4Runner, TransportReply, draft_model`, then drop any import that becomes unused. Keep the other six tests (they test `worker_draft_model` in storygame/runtime/draft_live.py, which the web demo uses).
4. Do not edit or delete anything else: no step4_*.py module, no scripts/step4_*.py, no other test, no .plans file. The remaining Step 4 modules are deleted by the next task.

Run these when done: .venv/bin/python -m pytest -q -n 0 --no-cov tests/test_sync_derived.py tests/test_entry_points_misc.py tests/test_draft_live.py. Do not run sync_derived itself (the orchestrator rebuilds the derived ledger afterwards).
'''
CHECK = r'''for f in storygame/runtime/sync_derived.py tests/test_sync_derived.py tests/test_entry_points_misc.py tests/test_draft_live.py; do ! grep -n -i "step4" "$f" || { echo "$f still mentions step4"; exit 1; }; done
$PY - <<'PYEOF2'
import importlib
m = importlib.import_module("storygame.runtime.sync_derived")
names = [s.name for s in m.STEPS]
assert names == ["story_fmt","story_names","entry_snapshots","schema_hash","story_golden","coverage_ledger","shard_durations"], names
print("steps ok")
PYEOF2
timeout 900 $PY -m pytest -q -p no:cacheprovider -n 4 --no-cov tests/test_sync_derived.py tests/test_entry_points_misc.py tests/test_draft_live.py > $W/out/sd.log 2>&1 || { tail -25 $W/out/sd.log; exit 1; }
tail -1 $W/out/sd.log
'''
light("step4syncdrop", SPEC, CHECK, r"^(storygame/runtime/sync_derived\.py|tests/test_(sync_derived|entry_points_misc|draft_live)\.py)$", "sync_derived no longer rebuilds Step 4 frozen requests", [])
