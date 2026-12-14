from common import *
FILES = ["storygame/runtime/draft_request.py"]
SPEC = r'''TASK (do not send a scripted opening to the model as "Just shown"; engine only, no story change). Owner decision (option a): the model keeps copying the worry in scene 1A's opening ("her stomach dropped", "Not knowing was the worst of it", "Kristin is too frantic to read any of it yet. She calls for Shelly.") on a scene's first turn, because `_just_shown` in storygame/runtime/draft_request.py falls back to the scene's entry text when the scene has no committed piece yet. The player must keep reading the opening exactly as today; only the MODEL's request changes. New behaviour: in `_just_shown`, that fallback to the scene entry text (the last branch that calls `scene_entry_texts`) applies ONLY when the scene is NOT a scripted opening, that is when `scene.metadata.scripted_opening` is False (the engine shows a scripted opening itself with no model call, see storygame/runtime/engine.py near line 284). For a scene with `scripted_opening` True the function returns None on the scene's first turn, so the request has no `just_shown` entry (draft_wire.render_draft already renders the "- Just shown:" line only when the key is present, and `_check` accepts its absence; confirm). Keep everything else unchanged: a committed piece of the SAME compound line is still returned; once the scene has a committed piece the result is still None; scenes that are not scripted openings keep sending their entry text on the first turn. The lake-photograph recall (`recalled_by`, the "- Known: Michelle is missing." line when a command names the photograph) must not change. Do not touch the engine's opening, the entry snapshots, story files, storygame/runtime/cloudflare.py, draft_wire.py, draft_fallback.py or draft_scorer.py.
EXACT NEW/UPDATED TESTS (names exact; write them first; use the real continuity-initiative package like the nearby tests in tests/test_draft_request.py):
- tests/test_draft_request.py::test_scripted_opening_scene_sends_no_just_shown_on_its_first_turn  (a 1A first-turn request has no `just_shown` entry, its rendered user text has no "Just shown" line and none of "Not knowing", "too frantic", "calls for Shelly")
- tests/test_draft_request.py::test_scene_without_a_scripted_opening_still_sends_its_entry_text_on_the_first_turn  (use `model_copy` to set `scripted_opening` False on 1A's metadata, or pick a real scene that is not scripted, and assert `just_shown` is the entry text)
- tests/test_draft_request.py::test_first_turn_photograph_command_still_recalls_missing  (1A turn 1, command "Study the lake photograph closely.": `known` carries "Michelle is missing.")
Update the old tests that pinned the 1A entry text as `just_shown` on the first turn (for example test_just_shown_is_the_entry_text_only_on_the_first_turn_of_the_scene: keep its assertion for a scene that is not a scripted opening and make the 1A case assert absence; also test_just_shown_ignores_prose_from_an_earlier_scene and test_just_shown_ignores_a_noncommitted_piece if they expect entry text). `rg -n "just_shown|Just shown" tests` finds the rest; tests/test_1a_arrival_glance.py must pass untouched.
''' + "\n" + REFREEZE_SPEC + "\n" + pack(FILES, ["_just_shown"]) + "\n" + impact(FILES, ["_just_shown", "just_shown"])
names = ["test_scripted_opening_scene_sends_no_just_shown_on_its_first_turn", "test_scene_without_a_scripted_opening_still_sends_its_entry_text_on_the_first_turn", "test_first_turn_photograph_command_still_recalls_missing"]
CHECK = DRY_FROZEN + r'''$PY scripts/ringer/mfix_builders/diff_just_shown.py $R/dry/payloads.jsonl $R/dry/m6/payloads.jsonl $R/dry/m7/payloads.jsonl || { echo "a rebuilt request changed beyond the scripted opening's Just shown"; exit 1; }
$PY - <<'E2'
import json
for f in ("dry/payloads.jsonl","dry/m6/payloads.jsonl","dry/m7/payloads.jsonl"):
    for l in open(".plans/new-game-plan/step4-run/"+f):
        r=json.loads(l)
        for w in ("Not knowing was the worst","too frantic","calls for Shelly"):
            assert w not in r["user"], (f, r.get("case"), w)
print("no frozen request carries the scripted opening")
E2
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 5 tests/test_draft_request.py tests/test_draft_wire.py tests/test_1a_arrival_glance.py tests/test_step4_proofs.py tests/test_step4_cues.py tests/test_draft_turn.py > $W/out/wide.log 2>&1 || { tail -30 $W/out/wide.log; exit 1; }
bad=$(git status --porcelain -- data || true)
[ -z "$bad" ] || { echo "no story file may change in this task: $bad"; exit 1; }
'''
allowed = "^storygame/runtime/draft_request\\.py$|^tests/|^\\.plans/new-game-plan/step4-run/(dry/|frozen-sha256\\.json$)|^\\.plans/qualification/"
write("t47", manifest("t47", SPEC, CHECK, allowed, "A scripted opening is no longer sent to the model as Just shown; every rebuilt frozen request differs only by that entry.", names, 3000, 12))
