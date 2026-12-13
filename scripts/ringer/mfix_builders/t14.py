from common import *
SPEC = r'''TASK (add the missing tests for the M6 pressure code, found by the mutation gate). The gate (scripts/mutation_gate.py, read its --help and the paragraph about it in docs/agent-workflow-guide.md) broke only the lines t4 added in storygame/runtime/draft_pressure.py and storygame/runtime/draft_cues.py and 12 of 62 breakages were NOT caught by any test. Read both files and tests/test_draft_cues.py first, then add tests so each of these breakages fails a test (line numbers are in the current files):
- draft_pressure.py line 16: `_named_cue_count` counts a record whose pressure moment was NOT sent (an earlier record with a pressure cue and `pressure_moment_sent=False` must not advance the entity's line index).
- draft_pressure.py line 16/17: it counts sent moments for ANOTHER entity or for the clock (a sent clock moment or a sent moment for another entity must not advance this entity's index).
- draft_pressure.py line 28: `record.discovery.granted` is ignored (a record with a discovery that is NOT granted must still get its moment; a granted one must not).
- draft_pressure.py line 31 (four breakages): the moment is held back on a pressure_event, on tentpole_fired, and on a `handoff_nudge_turn` fact in facts_added; each of the three alone must hold it back, and none of them present must not.
- draft_pressure.py line 52: `pressure_moment_for` must return the chosen line text (call it directly and assert the exact string, and None when held back).
- draft_cues.py line 49: `cue_sent(record, "pressure")` is False when `pressure_moment_sent` is False even though the record has a pressure cue, and True when it is True.
Two breakages may be equivalent (cannot change behaviour): draft_pressure.py line 17 dropping the `cue.kind == "pressure"` test, and line 23 dropping the `record.pressure_moment_sent` test. For each, first try to write a test that kills it; only if you can show from the code that the mutated behaviour is identical (explain in the reason), add an entry to scripts/mutation_exemptions/draft_pressure.json: a JSON list of objects {"file": "storygame/runtime/draft_pressure.py", "text": "<the exact original text the gate prints>", "reason": "<why it cannot change behaviour>"}. Run the gate to see the exact original text. Do not exempt anything else.
Put the new tests in a NEW file tests/test_draft_pressure.py (add a row for it to tests/shard_durations.json with its measured seconds), building PieceRecord and the scene state the same way tests/test_draft_cues.py does; prefer one parametrized test per behaviour; every test asserts exact values.
HOW TO RUN the gate (about two minutes; use exactly this): `.venv/bin/python scripts/mutation_gate.py --base 6724ba3a --paths storygame/runtime/draft_pressure.py storygame/runtime/draft_cues.py --tests tests/test_draft_cues.py tests/test_scene_wants.py tests/test_step4_cues.py tests/test_draft_record.py tests/test_draft_closing_cue.py tests/test_draft_turn.py tests/test_draft_pressure.py --jobs 4 --exempt scripts/mutation_exemptions/draft_pressure.json`. It must end `survived 0` (exemptions print EXEMPT lines). Do not edit anything under storygame/. Time every new test and report any over 10 seconds.
NEW TESTS (exact names):
- test_an_unsent_pressure_cue_does_not_advance_the_entity_line_index
- test_other_entities_and_clock_moments_do_not_advance_the_entity_line_index
- test_a_discovery_that_is_not_granted_still_gets_its_moment
- test_a_pressure_event_a_tentpole_or_a_handoff_nudge_each_hold_the_moment_back
- test_pressure_moment_for_returns_the_chosen_line_or_none
- test_cue_sent_for_pressure_needs_the_moment_to_have_been_sent
'''
CHECK = r'''timeout 900 $PY scripts/mutation_gate.py --base 6724ba3a --paths storygame/runtime/draft_pressure.py storygame/runtime/draft_cues.py --tests tests/test_draft_cues.py tests/test_scene_wants.py tests/test_step4_cues.py tests/test_draft_record.py tests/test_draft_closing_cue.py tests/test_draft_turn.py tests/test_draft_pressure.py --jobs 4 --exempt scripts/mutation_exemptions/draft_pressure.json > $W/out/gate.log 2>&1 || { grep -E "SURVIVED|ERROR|baseline|^mutation gate" $W/out/gate.log | head -30; echo "the gate still lists uncaught mutants"; exit 1; }
tail -1 $W/out/gate.log | grep -q "survived 0 of" || { tail -5 $W/out/gate.log; exit 1; }
n=$(grep -c "^EXEMPT " $W/out/gate.log || true)
[ "$n" -le 2 ] || { echo "$n exemptions; at most 2 are allowed"; exit 1; }
'''
names=["test_an_unsent_pressure_cue_does_not_advance_the_entity_line_index","test_other_entities_and_clock_moments_do_not_advance_the_entity_line_index","test_a_discovery_that_is_not_granted_still_gets_its_moment","test_a_pressure_event_a_tentpole_or_a_handoff_nudge_each_hold_the_moment_back","test_pressure_moment_for_returns_the_chosen_line_or_none","test_cue_sent_for_pressure_needs_the_moment_to_have_been_sent"]
allowed="^tests/test_draft_pressure\\.py$|^tests/shard_durations\\.json$|^scripts/mutation_exemptions/draft_pressure\\.json$"
write("t14", manifest("t14", SPEC, CHECK, allowed, "Every mutant on the M6 pressure lines is killed by a test or exempted with a stated reason (at most 2).", names, 3000))
