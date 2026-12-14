from common import *
from sf_common import HEAD_CODE_DUMP

# SFT1b: kill the mutation-gate survivors left by SFT1 (commit 5fa8dce6) and remove the dead branch in render_draft.
# Gate run by hand on 5fa8dce6 with only the two test files below: killed 70, survived 7 of 77 (the five in
# ringer-work/sft1/out/gate.log plus the two other drop-operand halves on lines 585 and 598).
FILES = ["storygame/runtime/draft_wire.py"]
SPEC = r'''TASK SFT1B (follow-up to SFT1, the screenplay-form trial for scene 1C; owner-approved trial): SFT1 is in HEAD. Its mutation gate left survivors: a test-strength gap, not a behaviour change. Add tests that kill every survivor below, and remove one dead branch in render_draft. Do not change storygame/runtime/draft_request.py or storygame/runtime/draft_screenplay.py. Rendered requests must stay byte-identical. Only this one Ringer run is going; for targeted runs of a few files use `-n 0`.

SURVIVORS (the gate mutates the lines SFT1 added; run `.venv/bin/python scripts/mutation_gate.py --base 5fa8dce6~1 --paths storygame/runtime/draft_request.py storygame/runtime/draft_wire.py storygame/runtime/draft_screenplay.py --tests tests/test_screenplay_trial_request.py tests/test_draft_wire.py --max-mutants 100 --jobs 8` to see them; the line numbers below are HEAD's):
1. draft_request.py:580 negate-condition `text in form.not_known_yet` (the ValueError label "not known yet line" vs "standing fact").
2. draft_request.py:585 drop-operand, both halves of `event.scene_id == state.current_scene_id and event.id in state.fired_event_ids`.
3. draft_request.py:588 delete the `candidates.extend(ShownCandidate(text, item_id) ...)` claim-delivery candidates.
4. draft_request.py:598 drop-operand, both halves of `record.scene == state.current_scene_id and record.outcome == "committed"`.
5. draft_wire.py:235 `key == "standing_facts"` -> True.

CODE CHANGE (draft_wire.py only): today render_draft validates all three screenplay keys in one loop, emits only STANDING FACTS there, and emits ALREADY SHOWN and NOT KNOWN YET in a second loop after the Known lines; the `if key == "standing_facts"` branch is dead weight. Replace both loops with one small helper `_screenplay_block(payload, key, heading) -> list[str]` that returns [] when the key is absent, raises ValueError(f"{key} must be a list of strings") when the value is not a list of strings, and otherwise returns [heading, *("- " + _value(item) for item in values)]. Call it once for standing_facts in the place of the first loop, and once each for already_shown and not_known_yet right after the Known lines, in that order. (One loop over all three in a row is NOT possible: ALREADY SHOWN and NOT KNOWN YET must stay after the Known lines, so the rendered text would change.) The rendered text must be byte-identical for every payload, with or without the keys.

EXACT NEW TESTS (names exact) in the EXISTING file tests/test_screenplay_trial_request.py (no shard row change). Use the file's `_request` helper style; where a test needs to see what the builder passes on, spy on `storygame.runtime.draft_request.shown_beat_texts` with monkeypatch (a wrapper that records `candidates`, `record_texts` and the keyword arguments, then calls the real function and returns its result). Write the tests FIRST, run the gate command above and see each named survivor become killed; say in your final message which test killed which survivor. Each test must run under 10 s.
- test_blocked_line_errors_name_their_kind (kills 1): with screenplay_form(["Whether the blanket numbers run in order."]) and 2 warm-up turns, building the request raises ValueError whose message == "not known yet line contains a blocked term: 'numbers run in order'"; then with monkeypatch replacing `storygame.runtime.draft_request.blocked_terms_for_scene` by a function returning frozenset({"water pallets"}) and screenplay_form([]), the message == "standing fact contains a blocked term: 'water pallets'" (the 1C situation mentions the water pallets).
- test_shown_candidates_are_this_scenes_fired_events_and_listed_claims (kills 2 and 3): with 2 warm-up turns inside screenplay_form([]) and the spy: (a) precondition asserted in the test: at least one event id in the prepared state's fired_event_ids belongs to another scene and has a realization, and at least one 1C event with a realization has NOT fired; (b) the spy's candidates with claim_id None have texts equal, as a list in package order, to the realization texts of the 1C pacing events whose ids are in fired_event_ids (today exactly the van_arrives_1c text); (c) the candidates include ShownCandidate(<delivery_text of k_sl_1c_b_r1>, "k_sl_1c_b_r1"), and every candidate with a claim id has a claim id among the request's listed Known claims.
- test_shown_records_are_this_scenes_committed_records (kills 4): prepare 2 warm-up turns, then append two copies of the last draft-log record to the state's draft_log with storygame.runtime.draft_history.append_records (and read it back with records_from_log): one with scene "1B" and text "Other scene text.", one with outcome "noncommitted" and text "Not committed text." (set any field the record model requires for that outcome so the turn still runs; the test must reach its assertions); run the command inside screenplay_form([]) with the spy: the spy's record_texts contain neither "Other scene text." nor "Not committed text.", and contain a text that includes the van_arrives_1c realization text.
- test_screenplay_blocks_render_in_place_and_validate (kills 5): render_draft on a minimal valid payload (copy one from `_request(2, [])`) with standing_facts ["s1"], already_shown ["a1"], not_known_yet ["n1"]: the user text holds "STANDING FACTS:" exactly once and before the first "- Known:" line, "ALREADY SHOWN:" exactly once and after the last "- Known:" line, followed directly by "- a1", "NOT KNOWN YET:", "- n1"; with each key alone set to ["x", 3] render_draft raises ValueError == "<key> must be a list of strings".
Edit only: storygame/runtime/draft_wire.py and tests/test_screenplay_trial_request.py.
''' + "\n" + pack(["storygame/runtime/draft_wire.py"], ["render_draft"])
names = [
    "test_blocked_line_errors_name_their_kind",
    "test_shown_candidates_are_this_scenes_fired_events_and_listed_claims",
    "test_shown_records_are_this_scenes_committed_records",
    "test_screenplay_blocks_render_in_place_and_validate",
]
CHECK = r'''bad=$(git status --porcelain -- data tests/golden .plans docs storygame/runtime/draft_request.py storygame/runtime/draft_screenplay.py packages || true)
[ -z "$bad" ] || { echo "only draft_wire.py and the trial test file may change: $bad"; exit 1; }
if grep -n 'key == "standing_facts"' storygame/runtime/draft_wire.py; then echo "the dead standing_facts branch is still in render_draft"; exit 1; fi
''' + HEAD_CODE_DUMP + DRY_SAME + r'''timeout 400 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { cat $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
cat > $W/render.py <<'EOF'
import copy
import json

from storygame.runtime.draft_screenplay import screenplay_form
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.draft_wire import render_draft
from storygame.runtime.step4_cues import _final_reply, _prepare

out = []
for n in (0, 2, 4):
    for form in (None, ["The number under the hooded woman's hood."]):
        group = {"id": "p", "cue": "nudge_follow", "story": "continuity-initiative", "scene": "1C",
                 "prelude": ["Watch the ramp."] * n, "expect_lines": [], "samples": 1,
                 "commands": [{"id": "c", "text": "Give the hooded woman my watch."}]}
        state = _prepare(group, [])
        seen = {}

        def model(req, group=group, seen=seen):
            if req.kind != "review":
                seen["payload"] = req.payload
            return _final_reply(req, group)

        if form is None:
            run_draft_line(copy.deepcopy(state), "Give the hooded woman my watch.", model)
        else:
            with screenplay_form(form):
                run_draft_line(copy.deepcopy(state), "Give the hooded woman my watch.", model)
        out.append(render_draft(seen["payload"]))
print(json.dumps(out))
EOF
rm -rf $W/headcode && mkdir -p $W/headcode && git archive HEAD storygame packages data | tar -x -C $W/headcode
TOP=$(pwd)
(cd $W/headcode && PYTHONPATH=$W/headcode:$W/headcode/packages/worldkeeper/src $TOP/.venv/bin/python $W/render.py > $W/out/render-head.json)
$PY $W/render.py > $W/out/render-now.json
cmp $W/out/render-head.json $W/out/render-now.json || { echo "rendered requests changed under the new render_draft"; exit 1; }
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 --durations=0 tests/test_screenplay_trial_request.py tests/test_draft_wire.py > $W/out/durations.log 2>&1 || { tail -30 $W/out/durations.log; exit 1; }
slow=$(awk '/s call / { t=$1; sub(/s$/, "", t); if (t + 0 > 20) print }' $W/out/durations.log)
[ -z "$slow" ] || { echo "a test takes over 20 s: $slow"; exit 1; }
timeout 900 $PY scripts/mutation_gate.py --base 5fa8dce6~1 --paths storygame/runtime/draft_request.py storygame/runtime/draft_wire.py storygame/runtime/draft_screenplay.py --tests tests/test_screenplay_trial_request.py tests/test_draft_wire.py --max-mutants 100 --jobs 8 > $W/out/sft1-gate.log 2>&1 || { grep -E "^(SURVIVED|ERROR)|^mutation gate|^baseline" $W/out/sft1-gate.log | head -30; echo "every mutant of SFT1's lines must be killed by the trial tests"; exit 1; }
grep -q "^baseline passed" $W/out/sft1-gate.log || { tail -20 $W/out/sft1-gate.log; echo "the gate baseline did not pass"; exit 1; }
grep -E "survived 0 of" $W/out/sft1-gate.log || { tail -5 $W/out/sft1-gate.log; echo "a mutant survived"; exit 1; }
'''
allowed = "^storygame/runtime/draft_wire\\.py$|^tests/test_screenplay_trial_request\\.py$"
write("sft1b", manifest("sft1b", SPEC, CHECK, allowed, "Every mutant of SFT1's added lines is killed by the trial tests (survived 0), the dead standing_facts branch in render_draft is gone, and rendered requests, frozen requests, the compiled package and sync_derived are byte-identical.", names, 2400, 16))
