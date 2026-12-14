from common import *
FILES = ["storygame/runtime/draft_request.py", "storygame/runtime/draft_wire.py"]
SPEC = r'''TASK (drop two worry sources from the draft request: the outline goal and the narrator's own previous prose; engine only, no story change). Read .plans/new-game-plan/step4-drop-worry-sources-design.md first (facts and changes 1).
(A) OUTLINE: the request no longer sends `outline.goal` (storygame/runtime/draft_request.py where `payload["outline"]` is built; rendered in storygame/runtime/draft_wire.py as "- Outline goal: ..."). Keep it ONLY when the story is off-route ("None now. The planned story can no longer finish." stays). The `pressure` entry is added only when its words differ from the scene's `objective` (compare against `scene.objective`, NOT against the payload goal, because in scenes 1A, 1B, 3A, 3B, 3C the pressure text equals the objective and would otherwise appear in place of the goal); scenes 2A, 2B, 2C have a different pressure text and keep it. When the outline would be empty, leave the `outline` entry out of the payload and render no outline lines; add the system line "Use the scene outline to guide the response." (it is `ALWAYS_LINES[2]` in draft_request.py; `instruction_lines` there picks lines by position, so fix the selection rather than shifting later lines) only when an outline entry exists. `_check` of the outline keys must accept an outline with only `pressure`, only `goal` (off-route), or neither (entry absent).
(B) JUST SHOWN: `_just_shown(state, world, records)` in draft_request.py. Today it returns the last committed record's prose from the whole draft log plus this line, else the scene's entry text, so after the first turn the narrator's own previous reply is sent back to it, and a scene's first turn can receive the previous SCENE's last prose because the draft log is not cleared on scene entry. New behaviour: (1) an earlier committed piece of the SAME compound line (the pieces of the current line passed in as `earlier`/this line's records; find how `run_draft_line` in storygame/runtime/draft_turn.py builds `earlier` from `records_from_log(state.draft_log)` plus the line's own records and tell them apart without changing the log format) is still returned as today; (2) prose of earlier turns is NEVER returned, including records from earlier scenes; (3) the scene entry text is returned only while the player has not yet had a committed turn in this scene (use `state.turn_index` against `state.scene_entered_at_turn` the way storygame/runtime/knowledge.py decides a claim has rested, and the draft log records' `scene` field if they carry one); otherwise `just_shown` is left out of the payload.
EXACT NEW TESTS (names exact; write them first; use the real continuity-initiative package like the nearby tests in tests/test_draft_request.py and tests/test_draft_wire.py):
- tests/test_draft_request.py::test_outline_left_out_when_pressure_matches_objective  (a 1A request has no `outline` entry and the rendered user text has no "Outline goal" or "Pressure" line and the system text has no "Use the scene outline" line)
- tests/test_draft_request.py::test_scene_with_its_own_pressure_keeps_the_pressure_line  (a 2A request still sends `outline == {"pressure": ...}` with the scene's pressure text and the system line)
- tests/test_draft_request.py::test_off_route_keeps_none_now_goal
- tests/test_draft_request.py::test_just_shown_is_the_entry_text_only_on_the_first_turn_of_the_scene
- tests/test_draft_request.py::test_just_shown_never_carries_an_earlier_turn_prose
- tests/test_draft_request.py::test_just_shown_ignores_prose_from_an_earlier_scene
- tests/test_draft_request.py::test_compound_second_piece_still_gets_the_first_piece
- tests/test_draft_wire.py::test_render_without_outline
Update old tests that pin the old text (`test_request_has_the_approved_sections`, the `outline.keys()` pin, tests/test_draft_wire.py's outline example, anything else rg finds for "Outline goal" or "Just shown"). Do NOT edit tests/fixtures/place_feed or the older narrator path (another task owns storygame/runtime/cloudflare.py), and do NOT edit draft_fallback.py or draft_scorer.py (another task owns them).
''' + "\n" + REFREEZE_SPEC + "\n" + pack(FILES[:1], ["_just_shown", "_outline_words"]) + "\n" + pack(FILES[1:], ["render_draft"]) + "\n" + impact(FILES, ["_just_shown", "just_shown", "Outline goal", "outline"])
names = ["test_outline_left_out_when_pressure_matches_objective", "test_scene_with_its_own_pressure_keeps_the_pressure_line", "test_off_route_keeps_none_now_goal", "test_just_shown_is_the_entry_text_only_on_the_first_turn_of_the_scene", "test_just_shown_never_carries_an_earlier_turn_prose", "test_just_shown_ignores_prose_from_an_earlier_scene", "test_compound_second_piece_still_gets_the_first_piece", "test_render_without_outline"]
CHECK = DRY_FROZEN + r'''for f in dry/payloads.jsonl dry/m6/payloads.jsonl dry/m7/payloads.jsonl; do
  $PY scripts/ringer/mfix_builders/diff_requests.py $R/$f || { echo "a rebuilt request changed beyond the dropped outline lines"; exit 1; }
done
$PY - <<'E2'
import json
for f in ("dry/payloads.jsonl","dry/m6/payloads.jsonl","dry/m7/payloads.jsonl"):
    for l in open(".plans/new-game-plan/step4-run/"+f):
        r=json.loads(l)
        assert "Outline goal" not in r["user"], (f, r.get("case"))
        if "Josephine's disappearance" in r["user"].split("Just shown")[0]: raise SystemExit(f"{f} {r.get('case')}: the goal text is still sent")
print("no frozen request carries an outline goal")
E2
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 5 tests/test_draft_request.py tests/test_draft_wire.py tests/test_draft_turn.py tests/test_step4_proofs.py tests/test_step4_cues.py > $W/out/wide.log 2>&1 || { tail -30 $W/out/wide.log; exit 1; }
bad=$(git status --porcelain -- data || true)
[ -z "$bad" ] || { echo "no story file may change in this task: $bad"; exit 1; }
'''
allowed = "^storygame/runtime/draft_request\\.py$|^storygame/runtime/draft_wire\\.py$|^tests/|^\\.plans/new-game-plan/step4-run/(dry/|frozen-sha256\\.json$)|^\\.plans/qualification/"
write("t43", manifest("t43", SPEC, CHECK, allowed, "The 1A request carries no outline goal and no earlier turn's prose; the entry text is sent only on the scene's first turn; every rebuilt frozen request differs only by the dropped outline lines.", names, 3000, 5))
