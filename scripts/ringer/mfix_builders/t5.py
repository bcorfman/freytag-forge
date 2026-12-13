from common import *
SPEC = r'''TASK (update tests that pin story data the M4 fix changed). The full suite has six failures. All are pinned expectations that are out of date after two intended, already-committed changes: (1) the catalog place `friend_home` gained the alias "front hall"; (2) the story gained the optional storylet variant SL-1A-L r2 (knowledge id k_sl_1a_l_r2, "looks closely at the lake photograph"), and r1 of SL-1A-L was narrowed to the wall calendar; (3) tests/test_step4_cue_move.py was deleted, so its row in tests/shard_durations.json is stale. Fix ONLY the expectations; do not change any story file or any code under storygame/.
The six tests and the exact assertion that fails now:
- tests/test_affordance_map.py::test_affordances_and_scene_location_include_aliases : the expected alias set lacks 'front hall'. Add it.
- tests/test_late_scene_repro.py::test_late_scene_place_and_scoped_alias_declarations_are_characterized : EXPECTED_PLACE_FORMS_BY_SCENE for the scene that holds friend_home lacks the new alias form. Add the exact form the test reports.
- tests/test_design_review_fixtures.py::test_more_than_four_eligible : 8 eligible claims now, expected 7 (and its comment says "eight eligible", so make the number match the comment).
- tests/test_audit_budget.py::test_all_alternates_are_reported_and_make_the_prompt_larger : the alternate pair list now also contains "SL-1A-L".
- tests/test_knowledge_projection.py::test_scene_1a_route_windows_preserve_the_recording_timeline : the candidate sets differ now because k_sl_1a_l_r2 is offered and one earlier candidate (k_sl_1a_g_r1) drops out of the four-slot prompt. Print the actual sets for each of the four inputs, and update `expected_candidates` to the actual sets ONLY IF every difference is exactly "k_sl_1a_l_r2 enters, one other candidate leaves". If any other difference appears (a candidate missing for another reason, or a different set size), change nothing in that test and say so in your final message with the printed sets.
- tests/test_regen_shard_durations.py::test_real_manifest_covers_test_files : remove the "tests/test_step4_cue_move.py" row from tests/shard_durations.json (keep the file's formatting and key order otherwise).
In your final message list each changed expectation as old -> new.
'''
CHECK = r'''timeout 600 $PY -m pytest -q -p no:cacheprovider -n 4 tests/test_affordance_map.py tests/test_late_scene_repro.py tests/test_design_review_fixtures.py tests/test_audit_budget.py tests/test_knowledge_projection.py tests/test_regen_shard_durations.py > $W/out/six.log 2>&1 || { tail -40 $W/out/six.log; exit 1; }
tail -2 $W/out/six.log
if grep -q "step4_cue_move" tests/shard_durations.json; then echo "stale shard row remains"; exit 1; fi
'''
allowed="^tests/"
check=(CHECK_HEAD % {"key":"t5"}) + CHECK + (CHECK_TAIL % {"key":"t5","allowed":allowed})
m = manifest("t5", SPEC, "", allowed, "The six pinned tests pass with updated expectations only under tests/.", [], 1800)
m["tasks"][0]["check"]=check
write("t5", m)
