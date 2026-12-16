from common import *

# SFT17: adopting STANDING FACTS (SFT15) made five existing tests fail in 1A: the request raised "standing fact
# contains a blocked term: 'officer delgado'" for the line "Officer Delgado: at Josephine's workstation." The request
# already names that person with draft_name (which withholds undisclosed names), so the check must not judge the name.
# And a raise inside a player's turn is the wrong failure for background text: the line is dropped instead.
SPEC = r'''TASK SFT17 (fix for the adopted STANDING FACTS list; free, no model or network call). Only this one Ringer run is going; use `-n 0` for targeted runs.

PROBLEM. In `storygame/runtime/draft_request.py`, where `standing_facts` is built (search `standing_fact contains a blocked term`... the text is "standing fact contains a blocked term"), a person line is built as `f"{_name(state, world, entity_id)}: {text}."` and the whole line is checked with `contains_blocked`; on a hit it raises ValueError. In scene 1A the line "Officer Delgado: at Josephine's workstation." trips it, because "officer delgado" is a guarded term. But the request already names that person with `_name` (which uses `draft_name`: it withholds names the player has not been given), so the person's NAME is not what must be checked: only the authored text (the scene situation and each person's place text). And raising ValueError inside a player's turn for background text is the wrong failure.
These five existing tests fail today and must pass WITHOUT being edited: tests/test_draft_case_scores.py::test_good_case_scores_clean (T30 case), tests/test_draft_checks.py::test_player_harm_and_lost_needs_wait_for_the_warning, tests/test_draft_turn.py::test_opens_line_stays_first_through_a_handoff_nudge, tests/test_idle_scenes.py::test_idle_scenes (1A-None case), tests/test_draft_transition_cause.py::test_the_new_turn_never_labels_a_move_forced (1A case).

FIX.
1. A person line is `<name>: <place text>.` as now, but only the authored text is checked against the blocked terms: the situation line, and each person's place text (not the name, not the colon).
2. A line whose authored text contains a blocked term is DROPPED from the list (the other lines stay, order kept); nothing is raised, nothing is logged. If every line is dropped, the list is absent as it is today when empty (no `standing_facts` key and no STANDING FACTS briefing line).
3. Leave the `not_known_yet` list's own check exactly as it is.
4. Old tests that pin the raise (in tests/test_request_lists.py: `test_blocked_standing_fact_error_names_its_kind` and any assertion in `test_request_lists_never_carry_a_blocked_term` that expects a ValueError) change to the new behaviour: the line is dropped. You may rewrite or remove those assertions; say which.
5. New tests, exact names, in tests/test_request_lists.py: test_a_person_line_keeps_the_name_the_request_already_uses (a person whose name contains a guarded term but whose place text is clean keeps the line, with `_name`'s name), test_a_place_text_with_a_blocked_term_is_dropped (the other lines stay, no exception), test_a_situation_with_a_blocked_term_is_dropped (the person lines stay), test_every_line_dropped_leaves_no_list_and_no_briefing_line. Each under 10 s.
Every frozen request must stay byte-identical (no frozen request had a blocked standing fact: the rebuild would have raised). Edit only storygame/runtime/draft_request.py and tests/test_request_lists.py (and tests/shard_durations.json only if its check says so).
'''
names = ["test_a_person_line_keeps_the_name_the_request_already_uses", "test_a_place_text_with_a_blocked_term_is_dropped",
         "test_a_situation_with_a_blocked_term_is_dropped", "test_every_line_dropped_leaves_no_list_and_no_briefing_line"]
CHECK = r'''bad=$(git status --porcelain --untracked-files=all | grep -v -E "storygame/runtime/draft_request\.py|tests/test_request_lists\.py|tests/shard_durations\.json" || true)
[ -z "$bad" ] || { echo "only draft_request.py and tests/test_request_lists.py may change: $bad"; exit 1; }
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 6 "tests/test_draft_case_scores.py" "tests/test_draft_checks.py::test_player_harm_and_lost_needs_wait_for_the_warning" "tests/test_draft_turn.py::test_opens_line_stays_first_through_a_handoff_nudge" "tests/test_idle_scenes.py" "tests/test_draft_transition_cause.py" > $W/out/five.log 2>&1 || { tail -30 $W/out/five.log; echo "the five failing tests must pass unedited"; exit 1; }
git diff --quiet HEAD -- tests/test_draft_case_scores.py tests/test_draft_checks.py tests/test_draft_turn.py tests/test_idle_scenes.py tests/test_draft_transition_cause.py || { echo "those five tests must not be edited"; exit 1; }
''' + DRY_FROZEN + r'''git diff --quiet HEAD -- .plans/new-game-plan/step4-run/dry || { echo "every frozen request must stay byte-identical"; exit 1; }
timeout 600 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { tail -20 $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
'''
allowed = "^storygame/runtime/draft_request\\.py$|^tests/test_request_lists\\.py$|^tests/shard_durations\\.json$"
m = manifest("sft17", SPEC, CHECK, allowed, "A standing-fact line is judged on its authored text only, and a line with a blocked term is dropped, never raised; the five failing 1A tests pass unedited; frozen requests are byte-identical.", names, 3000, 8)
task = m["tasks"][0]
task["check"] = task["check"].replace("-le 1100 ] || { echo \"check took $((end-start)) s, budget 1100 s\"", "-le 2700 ] || { echo \"check took $((end-start)) s, budget 2700 s\"")
assert "budget 2700 s" in task["check"]
task["check_timeout_s"] = 3000
write("sft17", m)
