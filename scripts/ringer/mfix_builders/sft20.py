from common import *

# SFT20 (owner, 2026-12-15: "I approve whatever budget you need"): the shared paid-run ceiling in step4_live.py
# (3,000 requests / $3.30) is reached: the repository's ledgers hold exactly 3,000 rows. Raise it.
SPEC = r'''TASK SFT20 (raise the shared paid-run ceiling; free, no model or network call). Only this one Ringer run is going; use `-n 0` for targeted runs.

The owner (2026-12-15) approved whatever budget the screenplay-form work needs. The shared ceiling in `storygame/runtime/step4_live.py` is `TOTAL_REQUESTS = 3000` and `TOTAL_USD = 3.30`; the ledgers already hold 3,000 rows, so every paid run now stops with "maximum request count reached".
1. Set `TOTAL_REQUESTS = 4500` and `TOTAL_USD = 4.95` in storygame/runtime/step4_live.py (only those two lines change).
2. Update every test that pins the old literal values (tests/test_step4_live.py asserts `TOTAL_REQUESTS == 3000` and `3.30`): they now assert 4500 and 4.95. Tests that use the constants symbolically stay as they are. Search tests/ for the literals `3000` and `3.30` next to these names and update only those.
3. Frozen requests, story files, docs and every other file stay unchanged.
Edit only storygame/runtime/step4_live.py and the tests that pin the literals.
'''
names = []
CHECK = r'''bad=$(git status --porcelain --untracked-files=all | grep -v -E "storygame/runtime/step4_live\.py|tests/test_step4_[a-z_]*\.py|tests/shard_durations\.json" || true)
[ -z "$bad" ] || { echo "only step4_live.py and tests/test_step4_*.py may change: $bad"; exit 1; }
grep -q "^TOTAL_REQUESTS = 4500$" storygame/runtime/step4_live.py || { echo "TOTAL_REQUESTS must be 4500"; exit 1; }
grep -q "^TOTAL_USD = 4.95$" storygame/runtime/step4_live.py || { echo "TOTAL_USD must be 4.95"; exit 1; }
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 4 tests/test_step4_live.py tests/test_step4_live_cues.py tests/test_step4_replay.py tests/test_adopted_trial_driver.py > $W/out/focused.log 2>&1 || { tail -30 $W/out/focused.log; echo "focused tests must pass"; exit 1; }
''' + DRY_FROZEN
allowed = "^storygame/runtime/step4_live\\.py$|^tests/test_step4_[a-z_]*\\.py$|^tests/shard_durations\\.json$"
m = manifest("sft20", SPEC, CHECK, allowed, "The shared paid-run ceiling is 4,500 requests and $4.95; the tests that pinned the old numbers say so; frozen requests are unchanged.", names, 1500, 4)
write("sft20", m)
