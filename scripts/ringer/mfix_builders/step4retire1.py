from light import *

# Owner, 2026-12-18: Step 4 is done, so its experiment code goes. Part 1 of the Step 4 removal: the five modules
# nothing else imports (the M4 and M5 runners, the replay driver, the review adapter and the matcher), their tests,
# and the Step 4 entry-point test. The remaining Step 4 modules and the tests that borrow their helpers follow later.
FILES = """storygame/runtime/step4_m4.py storygame/runtime/step4_m5.py storygame/runtime/step4_replay.py storygame/runtime/step4_review.py storygame/runtime/step4_matcher.py tests/test_step4_m4.py tests/test_step4_m5.py tests/test_step4_replay.py tests/test_step4_review.py tests/test_step4_matcher.py tests/test_step4_entry_points.py""".split()
TESTS = ['tests/test_step4_m4.py', 'tests/test_step4_m5.py', 'tests/test_step4_replay.py', 'tests/test_step4_review.py', 'tests/test_step4_matcher.py', 'tests/test_step4_entry_points.py']
SPEC = r'''TASK STEP4RETIRE1 (no model or network call). Delete the finished Step 4 M4/M5/replay/review/matcher code and its tests. Nothing else.

Step 4 is finished. Nothing in storygame, scripts, bench or the docs imports these modules except each other and the tests listed here. Delete exactly these files with git rm:
- storygame/runtime/step4_m4.py
- storygame/runtime/step4_m5.py
- storygame/runtime/step4_replay.py
- storygame/runtime/step4_review.py
- storygame/runtime/step4_matcher.py
- tests/test_step4_m4.py
- tests/test_step4_m5.py
- tests/test_step4_replay.py
- tests/test_step4_review.py
- tests/test_step4_matcher.py
- tests/test_step4_entry_points.py

Then edit tests/shard_durations.json: remove the entry for each deleted TEST file from its "files" object. Keep the rest of the file byte-for-byte (same indent and key order) and keep it valid JSON. Do not touch any other file. Do not delete or edit step4_cues, step4_proofs, step4_live, step4_live_cues, step4_runner, step4_jev, step4_scoring, any scripts/step4_*.py, sync_derived, or any other test. If a surviving test fails to collect or import, STOP and report which deleted file it needs; do not add helpers or edit other tests.
'''
CHECK = r'''for f in storygame/runtime/step4_m4.py storygame/runtime/step4_m5.py storygame/runtime/step4_replay.py storygame/runtime/step4_review.py storygame/runtime/step4_matcher.py tests/test_step4_m4.py tests/test_step4_m5.py tests/test_step4_replay.py tests/test_step4_review.py tests/test_step4_matcher.py tests/test_step4_entry_points.py; do [ ! -e "$f" ] || { echo "still present: $f"; exit 1; }; done
$PY - <<'PYEOF'
import json
files = ['tests/test_step4_m4.py', 'tests/test_step4_m5.py', 'tests/test_step4_replay.py', 'tests/test_step4_review.py', 'tests/test_step4_matcher.py', 'tests/test_step4_entry_points.py']
d = json.load(open("tests/shard_durations.json"))
left = [f for f in files if f in d["files"]]
assert not left, "still in shard_durations.json: %s" % left
print("durations ok", len(d["files"]))
PYEOF
leftover=$(grep -rlE "step4_(m4|m5|replay|review|matcher)\b" storygame tests scripts/*.py bench packages 2>/dev/null || true)
[ -z "$leftover" ] || { echo "still referenced: $leftover"; exit 1; }
timeout 900 $PY -m pytest -q -p no:cacheprovider -n 4 --no-cov tests/test_step4_cues.py tests/test_step4_live.py tests/test_step4_live_cues.py tests/test_step4_proofs.py tests/test_step4_runner.py tests/test_step4_jev.py tests/test_step4_scoring.py tests/test_step4_park.py tests/test_sync_derived.py tests/test_entry_points_misc.py tests/test_shard_balance.py > $W/out/s4.log 2>&1 || { tail -25 $W/out/s4.log; exit 1; }
tail -1 $W/out/s4.log
timeout 900 $PY -m pytest -q -p no:cacheprovider -n 4 --no-cov --collect-only tests > $W/out/col.log 2>&1 || { tail -25 $W/out/col.log; exit 1; }
tail -1 $W/out/col.log
'''
light("step4retire1", SPEC, CHECK, r"^(tests/(test_[a-z0-9_]+\.py|shard_durations\.json)|storygame/runtime/step4_[a-z0-9_]+\.py)$", "Five finished Step 4 modules and their tests are deleted", [])
