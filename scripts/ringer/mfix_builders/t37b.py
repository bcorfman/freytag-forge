from common import *
SPEC = r'''TASK (add two tests; change no source). You own only tests/test_closed_place_travel.py. A mutation gate broke two lines that the last commit added and no test noticed:
1. storygame/runtime/draft_names.py line 37: `ids.update(closed_place_ids(state.package, state.facts))` in `known_ids`. Deleting it changes nothing in tests because the existing test uses a closed place (`outside_house`) that is already known another way (it is connected to the kitchen). Add test_a_closed_place_that_nothing_else_makes_known_still_binds_by_name: build the package copy and state like the neighbouring tests, but close a place that is NOT otherwise known from the kitchen start (for example `los_angeles_park`; first assert it is NOT in `known_ids(state)` when it has no closing, then close it with `closes_when` set to a story fact that is true in the state, and assert it IS in `known_ids(state)` and that `bind_name(state, <its name>)` binds to it).
2. storygame/runtime/draft_changes.py line 143: `_refusal(7, "place_closed", ...)`: the number is the reply-check step carried in the refusal. Changing 7 to 8 changes nothing in tests. Add test_a_closed_place_refusal_carries_the_same_step_as_an_unreachable_one: refuse one move to a closed place and one move to a place that cannot be reached (both with the same mover), and assert the two refusals carry the same step value (read how the refusal dict stores it, `_refusal` in draft_changes.py).
Write the tests so they FAIL if those two lines are deleted or changed (prove it: temporarily break each line, run the test, restore; never leave a source file changed). Keep each test under 10 s.
'''
CHECK = r'''git diff --quiet HEAD -- storygame packages scripts || { echo "no source file may change"; exit 1; }
grep -q "def test_a_closed_place_that_nothing_else_makes_known_still_binds_by_name" tests/test_closed_place_travel.py || { echo missing first test; exit 1; }
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 tests/test_closed_place_travel.py -rs > $W/out/ctp.log 2>&1 || { tail -30 $W/out/ctp.log; exit 1; }
if grep -qi skipped $W/out/ctp.log; then echo "a test was skipped"; exit 1; fi
tail -2 $W/out/ctp.log
timeout 900 $PY scripts/mutation_gate.py --base HEAD~2 --paths storygame/runtime/draft_changes.py storygame/runtime/draft_names.py storygame/runtime/draft_repair.py storygame/runtime/draft_travel.py storygame/runtime/world_model.py --tests tests/test_closed_place_travel.py tests/test_scene_retire_adapter.py --max-mutants 60 > $W/out/gate2.log 2>&1 || { grep -E "^(SURVIVED|ERROR)|^mutation gate|^baseline" $W/out/gate2.log | head -30; echo "these mutants still survive: pin each in tests/test_closed_place_travel.py"; exit 1; }
tail -2 $W/out/gate2.log
'''
allowed = r"^tests/test_closed_place_travel\.py$"
write("t37b", manifest("t37b", SPEC, CHECK, allowed, "Two new tests pin the two surviving lines; the gate over the t37 lines kills everything.", [], 2400, 6))
m = json.load(open(f"{REPO}/scripts/ringer/mfix-t37b-manifest.json"))
c = m["tasks"][0]["check"]
c = c.replace('timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 tests -k "" -rs > $W/out/new.log 2>&1 || { tail -30 $W/out/new.log; exit 1; }\n', '')
open("/tmp/claude-1000/s/795438262223/scratchpad/t37b.check.dbg","w").write(c)
