from light import *

# Owner, 2026-12-18: Step 4 is done. Part 2b of the Step 4 removal: delete the remaining Step 4 modules, the
# scripts/step4_* runners, their tests and the harness tests that borrowed their helpers. Part 2a already cut every
# live link (sync_derived and the kept tests no longer import them).
FILES = """storygame/runtime/step4_cues.py storygame/runtime/step4_jev.py storygame/runtime/step4_live.py storygame/runtime/step4_live_cues.py storygame/runtime/step4_proofs.py storygame/runtime/step4_runner.py storygame/runtime/step4_scoring.py scripts/step4_1c_clock_run.py scripts/step4_1c_person_run.py scripts/step4_1c_reach_run.py scripts/step4_1c_trial_run.py scripts/step4_1c_watch_run.py scripts/step4_framing_test.py scripts/step4_handoff_compare.py scripts/step4_m7_lighthouse_run.py scripts/step4_nudge_follow_run.py scripts/step4_repeat_test.py scripts/step4_stitch_test.py tests/test_step4_cues.py tests/test_step4_jev.py tests/test_step4_live.py tests/test_step4_live_cues.py tests/test_step4_park.py tests/test_step4_proofs.py tests/test_step4_runner.py tests/test_step4_scoring.py tests/test_unplaceable_moves.py tests/test_cue_line_rule.py tests/test_blocked_terms_for_state.py tests/test_1c_clock.py tests/test_request_lists.py tests/test_draft_names_plural.py tests/test_not_yet_known.py""".split()
TESTS = ['tests/test_step4_cues.py', 'tests/test_step4_jev.py', 'tests/test_step4_live.py', 'tests/test_step4_live_cues.py', 'tests/test_step4_park.py', 'tests/test_step4_proofs.py', 'tests/test_step4_runner.py', 'tests/test_step4_scoring.py', 'tests/test_unplaceable_moves.py', 'tests/test_cue_line_rule.py', 'tests/test_blocked_terms_for_state.py', 'tests/test_1c_clock.py', 'tests/test_request_lists.py', 'tests/test_draft_names_plural.py', 'tests/test_not_yet_known.py']
SPEC = r'''TASK STEP4RETIRE2 (no model or network call). Delete the remaining finished Step 4 code and its tests. Nothing else.

Step 4 is finished and nothing live imports these files (a previous task cut sync_derived and the kept tests off them). Delete exactly these 33 files with git rm:
- storygame/runtime/step4_cues.py
- storygame/runtime/step4_jev.py
- storygame/runtime/step4_live.py
- storygame/runtime/step4_live_cues.py
- storygame/runtime/step4_proofs.py
- storygame/runtime/step4_runner.py
- storygame/runtime/step4_scoring.py
- scripts/step4_1c_clock_run.py
- scripts/step4_1c_person_run.py
- scripts/step4_1c_reach_run.py
- scripts/step4_1c_trial_run.py
- scripts/step4_1c_watch_run.py
- scripts/step4_framing_test.py
- scripts/step4_handoff_compare.py
- scripts/step4_m7_lighthouse_run.py
- scripts/step4_nudge_follow_run.py
- scripts/step4_repeat_test.py
- scripts/step4_stitch_test.py
- tests/test_step4_cues.py
- tests/test_step4_jev.py
- tests/test_step4_live.py
- tests/test_step4_live_cues.py
- tests/test_step4_park.py
- tests/test_step4_proofs.py
- tests/test_step4_runner.py
- tests/test_step4_scoring.py
- tests/test_unplaceable_moves.py
- tests/test_cue_line_rule.py
- tests/test_blocked_terms_for_state.py
- tests/test_1c_clock.py
- tests/test_request_lists.py
- tests/test_draft_names_plural.py
- tests/test_not_yet_known.py

Then edit tests/shard_durations.json: remove the entry for each deleted TEST file (15 of them, the ones under tests/) from its "files" object. Keep the rest of the file byte-for-byte (same indent and key order) and keep it valid JSON. Do not touch any other file; leave .plans, docs and every other test alone. If a surviving test fails to collect or import, STOP and report which deleted file it needs; do not add helpers or edit other tests.
'''
CHECK = r'''for f in storygame/runtime/step4_cues.py storygame/runtime/step4_jev.py storygame/runtime/step4_live.py storygame/runtime/step4_live_cues.py storygame/runtime/step4_proofs.py storygame/runtime/step4_runner.py storygame/runtime/step4_scoring.py scripts/step4_1c_clock_run.py scripts/step4_1c_person_run.py scripts/step4_1c_reach_run.py scripts/step4_1c_trial_run.py scripts/step4_1c_watch_run.py scripts/step4_framing_test.py scripts/step4_handoff_compare.py scripts/step4_m7_lighthouse_run.py scripts/step4_nudge_follow_run.py scripts/step4_repeat_test.py scripts/step4_stitch_test.py tests/test_step4_cues.py tests/test_step4_jev.py tests/test_step4_live.py tests/test_step4_live_cues.py tests/test_step4_park.py tests/test_step4_proofs.py tests/test_step4_runner.py tests/test_step4_scoring.py tests/test_unplaceable_moves.py tests/test_cue_line_rule.py tests/test_blocked_terms_for_state.py tests/test_1c_clock.py tests/test_request_lists.py tests/test_draft_names_plural.py tests/test_not_yet_known.py; do [ ! -e "$f" ] || { echo "still present: $f"; exit 1; }; done
$PY - <<'PYEOF'
import json
files = ['tests/test_step4_cues.py', 'tests/test_step4_jev.py', 'tests/test_step4_live.py', 'tests/test_step4_live_cues.py', 'tests/test_step4_park.py', 'tests/test_step4_proofs.py', 'tests/test_step4_runner.py', 'tests/test_step4_scoring.py', 'tests/test_unplaceable_moves.py', 'tests/test_cue_line_rule.py', 'tests/test_blocked_terms_for_state.py', 'tests/test_1c_clock.py', 'tests/test_request_lists.py', 'tests/test_draft_names_plural.py', 'tests/test_not_yet_known.py']
d = json.load(open("tests/shard_durations.json"))
left = [f for f in files if f in d["files"]]
assert not left, "still in shard_durations.json: %s" % left
print("durations ok", len(d["files"]))
PYEOF
leftover=$(grep -rlE "step4_[a-z0-9_]+" storygame tests scripts/*.py bench packages .github 2>/dev/null || true)
[ -z "$leftover" ] || { echo "still referenced: $leftover"; exit 1; }
timeout 900 $PY -m pytest -q -p no:cacheprovider -n 4 --no-cov tests/test_sync_derived.py tests/test_entry_points_misc.py tests/test_draft_live.py tests/test_shard_balance.py tests/test_regen_shard_durations.py tests/test_quick_suite.py > $W/out/s4.log 2>&1 || { tail -25 $W/out/s4.log; exit 1; }
tail -1 $W/out/s4.log
timeout 900 $PY -m pytest -q -p no:cacheprovider -n 4 --no-cov --collect-only tests > $W/out/col.log 2>&1 || { tail -25 $W/out/col.log; exit 1; }
tail -1 $W/out/col.log
'''
light("step4retire2", SPEC, CHECK, r"^(tests/(test_[a-z0-9_]+\.py|shard_durations\.json)|storygame/runtime/step4_[a-z0-9_]+\.py|scripts/step4_[a-z0-9_]+\.py)$", "The remaining Step 4 code and tests are deleted", [])
