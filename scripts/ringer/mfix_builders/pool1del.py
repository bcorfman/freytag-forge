from light import *

# Owner, 2026-12-18: "do the whole pool". Batch 1 = tests of finished 3C variation arms, the adopted-trial scorer, the
# invitation report, the affordance map and the live-baseline scene state. The joint coverage analysis (run
# 50352991613 data, with every deleted and parked file counted as gone) shows 0 new uncovered storygame lines.
FILES = """tests/test_3c_entry_package.py tests/test_3c_item_facts_arm.py tests/test_3c_families_offer_arm.py tests/test_3c_pump_need.py tests/test_3c_carried_start.py tests/test_3c_world_capture_wiring.py tests/test_3c_item_facts_capture.py tests/test_3c_custody_result.py tests/test_3c_escape_result.py tests/test_invitation_report.py tests/test_affordance_map.py tests/test_adopted_trial_score.py tests/test_live_baseline_scene_state.py tests/test_3c_adopted_package.py""".split()
SPEC = r'''TASK POOL1DEL (no model or network call). Delete 14 finished experiment test files and their duration entries, and fix one comment. Nothing else.

These test finished 3C variation arms, the adopted-trial scorer, the invitation report, the affordance map and the live-baseline scene state; each covers no storygame line that other tests do not also cover. Delete exactly these files with git rm:
- tests/test_3c_entry_package.py
- tests/test_3c_item_facts_arm.py
- tests/test_3c_families_offer_arm.py
- tests/test_3c_pump_need.py
- tests/test_3c_carried_start.py
- tests/test_3c_world_capture_wiring.py
- tests/test_3c_item_facts_capture.py
- tests/test_3c_custody_result.py
- tests/test_3c_escape_result.py
- tests/test_invitation_report.py
- tests/test_affordance_map.py
- tests/test_adopted_trial_score.py
- tests/test_live_baseline_scene_state.py
- tests/test_3c_adopted_package.py

Then edit tests/shard_durations.json: remove the entry for each deleted file from its "files" object. Keep the rest of the file byte-for-byte (same indent and key order) and keep it valid JSON.

Also, in tests/test_carry_matrix.py change only the one comment line above `@pytest.mark.nightly` on `test_whole_real_story_has_a_reachable_entry_state_for_every_scene` so it becomes exactly these two comment lines (each under 120 characters): "# Searches every route through the current story and no longer finishes: redo as a small bounded check," and "# then delete this test. Runs only with --run-in-flux."

Also, tests/test_quick_suite.py uses the file name tests/test_3c_carried_start.py as a stand-in heavy file in several places (it must exist on disk). Replace every occurrence of `tests/test_3c_carried_start.py` in tests/test_quick_suite.py with `tests/test_carry_matrix.py`, changing nothing else there.\n\nDo not touch any other file. If a surviving test fails to collect or import, STOP and report which deleted file it needs; do not add helpers or edit other tests.
'''
CHECK = r'''for f in tests/test_3c_entry_package.py tests/test_3c_item_facts_arm.py tests/test_3c_families_offer_arm.py tests/test_3c_pump_need.py tests/test_3c_carried_start.py tests/test_3c_world_capture_wiring.py tests/test_3c_item_facts_capture.py tests/test_3c_custody_result.py tests/test_3c_escape_result.py tests/test_invitation_report.py tests/test_affordance_map.py tests/test_adopted_trial_score.py tests/test_live_baseline_scene_state.py tests/test_3c_adopted_package.py; do [ ! -e "$f" ] || { echo "still present: $f"; exit 1; }; done
$PY - <<'PYEOF'
import json
files = ['tests/test_3c_entry_package.py', 'tests/test_3c_item_facts_arm.py', 'tests/test_3c_families_offer_arm.py', 'tests/test_3c_pump_need.py', 'tests/test_3c_carried_start.py', 'tests/test_3c_world_capture_wiring.py', 'tests/test_3c_item_facts_capture.py', 'tests/test_3c_custody_result.py', 'tests/test_3c_escape_result.py', 'tests/test_invitation_report.py', 'tests/test_affordance_map.py', 'tests/test_adopted_trial_score.py', 'tests/test_live_baseline_scene_state.py', 'tests/test_3c_adopted_package.py']
d = json.load(open("tests/shard_durations.json"))
left = [f for f in files if f in d["files"]]
assert not left, "still in shard_durations.json: %s" % left
print("durations ok", len(d["files"]))
PYEOF
grep -q "no longer finishes: redo as a small bounded check" tests/test_carry_matrix.py || { echo "carry-matrix comment not updated"; exit 1; }
timeout 900 $PY -m pytest -q -p no:cacheprovider -n 0 --no-cov tests/test_shard_balance.py > $W/out/sh0.log 2>&1 || { tail -25 $W/out/sh0.log; exit 1; }
timeout 900 $PY -m pytest -q -p no:cacheprovider -n 4 --no-cov tests/test_regen_shard_durations.py tests/test_quick_suite.py > $W/out/sh.log 2>&1 || { tail -25 $W/out/sh.log; exit 1; }
tail -1 $W/out/sh.log
timeout 900 $PY -m pytest -q -p no:cacheprovider -n 4 --no-cov --collect-only tests > $W/out/col.log 2>&1 || { tail -25 $W/out/col.log; exit 1; }
tail -1 $W/out/col.log
'''
light("pool1del", SPEC, CHECK, r"^tests/(test_[a-z0-9_]+\.py|shard_durations\.json)$", "Batch 1 of the redundant pool, finished experiment tests, is deleted", [])
