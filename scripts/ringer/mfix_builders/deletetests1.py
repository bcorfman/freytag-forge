from light import *

# Owner, 2026-12-18: approved the test audit. Family 1 = tests of finished one-off experiment scripts under
# scripts/ringer/ that nothing in storygame, bench, CI or the docs uses. Coverage counts only storygame.
FILES = """tests/test_3c_families_offer_probe.py tests/test_3c_state_compare.py tests/test_adopted_trial_driver.py tests/test_affordance_digest.py tests/test_door_ask_player_cap.py tests/test_drain_condition_corpus.py tests/test_drain_condition_heldout.py tests/test_enforce_drain_report.py tests/test_enforce_report.py tests/test_enforce_report_scope.py tests/test_enforce_report_t9c.py tests/test_enforce_report_t9d.py tests/test_enforce_report_t9h.py tests/test_enforce_report_timing.py tests/test_enforce_stage1_harness.py tests/test_enforce_stage2_harness.py tests/test_environment_baseline.py tests/test_environment_classifier_smoke.py tests/test_environment_smoke_direct.py tests/test_hidden_clues_smoke_report.py tests/test_live_baseline_default_output.py tests/test_live_baseline_request_identity.py tests/test_refusal_checker.py tests/test_shadow_report.py tests/test_shadow_sample2_harness.py tests/test_shadow_sample2_topup_harness.py tests/test_shadow_sample2_topup_manifests.py tests/test_shadow_sample3_postchange_harness.py tests/test_t9c_run_manifests.py tests/test_t9d_run_manifests.py tests/test_t9e_run_manifests.py tests/test_t9h_run_manifests.py tests/test_verifier_calibration.py tests/test_x1_condition_count.py""".split()
SPEC = r'''TASK DELETETESTS1 (no model or network call). Delete 34 finished test files and their duration entries. Nothing else.

These tests only exercise one-off experiment scripts under scripts/ringer/ (environment narration, shadow and enforce reports, t9 run manifests, drain corpora, live-baseline harness, verifier calibration). The experiments are finished and nothing in storygame, bench or CI uses the scripts. Delete exactly these files with git rm:
- tests/test_3c_families_offer_probe.py
- tests/test_3c_state_compare.py
- tests/test_adopted_trial_driver.py
- tests/test_affordance_digest.py
- tests/test_door_ask_player_cap.py
- tests/test_drain_condition_corpus.py
- tests/test_drain_condition_heldout.py
- tests/test_enforce_drain_report.py
- tests/test_enforce_report.py
- tests/test_enforce_report_scope.py
- tests/test_enforce_report_t9c.py
- tests/test_enforce_report_t9d.py
- tests/test_enforce_report_t9h.py
- tests/test_enforce_report_timing.py
- tests/test_enforce_stage1_harness.py
- tests/test_enforce_stage2_harness.py
- tests/test_environment_baseline.py
- tests/test_environment_classifier_smoke.py
- tests/test_environment_smoke_direct.py
- tests/test_hidden_clues_smoke_report.py
- tests/test_live_baseline_default_output.py
- tests/test_live_baseline_request_identity.py
- tests/test_refusal_checker.py
- tests/test_shadow_report.py
- tests/test_shadow_sample2_harness.py
- tests/test_shadow_sample2_topup_harness.py
- tests/test_shadow_sample2_topup_manifests.py
- tests/test_shadow_sample3_postchange_harness.py
- tests/test_t9c_run_manifests.py
- tests/test_t9d_run_manifests.py
- tests/test_t9e_run_manifests.py
- tests/test_t9h_run_manifests.py
- tests/test_verifier_calibration.py
- tests/test_x1_condition_count.py

Then edit tests/shard_durations.json: remove the entry for each deleted file from its "files" object. Keep the rest of the file byte-for-byte (same indent and key order) and keep it valid JSON. Do not touch any other test, any script under scripts/, or any doc. Do not delete the scripts those tests covered.
'''
CHECK = r'''for f in tests/test_3c_families_offer_probe.py tests/test_3c_state_compare.py tests/test_adopted_trial_driver.py tests/test_affordance_digest.py tests/test_door_ask_player_cap.py tests/test_drain_condition_corpus.py tests/test_drain_condition_heldout.py tests/test_enforce_drain_report.py tests/test_enforce_report.py tests/test_enforce_report_scope.py tests/test_enforce_report_t9c.py tests/test_enforce_report_t9d.py tests/test_enforce_report_t9h.py tests/test_enforce_report_timing.py tests/test_enforce_stage1_harness.py tests/test_enforce_stage2_harness.py tests/test_environment_baseline.py tests/test_environment_classifier_smoke.py tests/test_environment_smoke_direct.py tests/test_hidden_clues_smoke_report.py tests/test_live_baseline_default_output.py tests/test_live_baseline_request_identity.py tests/test_refusal_checker.py tests/test_shadow_report.py tests/test_shadow_sample2_harness.py tests/test_shadow_sample2_topup_harness.py tests/test_shadow_sample2_topup_manifests.py tests/test_shadow_sample3_postchange_harness.py tests/test_t9c_run_manifests.py tests/test_t9d_run_manifests.py tests/test_t9e_run_manifests.py tests/test_t9h_run_manifests.py tests/test_verifier_calibration.py tests/test_x1_condition_count.py; do [ ! -e "$f" ] || { echo "still present: $f"; exit 1; }; done
$PY - <<'PYEOF'
import json, sys
files = ['tests/test_3c_families_offer_probe.py', 'tests/test_3c_state_compare.py', 'tests/test_adopted_trial_driver.py', 'tests/test_affordance_digest.py', 'tests/test_door_ask_player_cap.py', 'tests/test_drain_condition_corpus.py', 'tests/test_drain_condition_heldout.py', 'tests/test_enforce_drain_report.py', 'tests/test_enforce_report.py', 'tests/test_enforce_report_scope.py', 'tests/test_enforce_report_t9c.py', 'tests/test_enforce_report_t9d.py', 'tests/test_enforce_report_t9h.py', 'tests/test_enforce_report_timing.py', 'tests/test_enforce_stage1_harness.py', 'tests/test_enforce_stage2_harness.py', 'tests/test_environment_baseline.py', 'tests/test_environment_classifier_smoke.py', 'tests/test_environment_smoke_direct.py', 'tests/test_hidden_clues_smoke_report.py', 'tests/test_live_baseline_default_output.py', 'tests/test_live_baseline_request_identity.py', 'tests/test_refusal_checker.py', 'tests/test_shadow_report.py', 'tests/test_shadow_sample2_harness.py', 'tests/test_shadow_sample2_topup_harness.py', 'tests/test_shadow_sample2_topup_manifests.py', 'tests/test_shadow_sample3_postchange_harness.py', 'tests/test_t9c_run_manifests.py', 'tests/test_t9d_run_manifests.py', 'tests/test_t9e_run_manifests.py', 'tests/test_t9h_run_manifests.py', 'tests/test_verifier_calibration.py', 'tests/test_x1_condition_count.py']
d = json.load(open("tests/shard_durations.json"))
left = [f for f in files if f in d["files"]]
assert not left, "still in shard_durations.json: %s" % left
print("durations ok", len(d["files"]))
PYEOF
timeout 900 $PY -m pytest -q -p no:cacheprovider -n 4 --no-cov tests/test_entry_points_misc.py tests/test_coverage_redundancy.py tests/test_shard_balance.py tests/test_regen_shard_durations.py tests/test_quick_suite.py > $W/out/sh.log 2>&1 || { tail -25 $W/out/sh.log; exit 1; }
tail -1 $W/out/sh.log
timeout 900 $PY -m pytest -q -p no:cacheprovider -n 4 --no-cov --collect-only tests > $W/out/col.log 2>&1 || { tail -25 $W/out/col.log; exit 1; }
tail -1 $W/out/col.log
'''
light("deletetests1", SPEC, CHECK, r"^tests/(test_[a-z0-9_]+\.py|shard_durations\.json)$", "34 finished experiment test files are deleted", [])
