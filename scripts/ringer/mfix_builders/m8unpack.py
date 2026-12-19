from light import *

SPEC = r'''TASK M8UNPACK (no model or network call). One change: fix a crash in storygame/runtime/draft_additions.py.

Edit only storygame/runtime/draft_additions.py and tests/test_draft_makes.py.

BUG (seen live): `_prepare_makes` was changed to return a 4-tuple `(prepared_additions, made_keys, refusal_or_None, made_names)`, and `apply_additions` unpacks four values, but the two early-return refusal paths inside `_prepare_makes` still return 3 values (`return (), made_keys, _refusal("player_named_creation", ...)`). Any reply whose `attempt.makes` names a thing that has a model addition which then has a bad `made_from` source, or no usable source, raises "ValueError: not enough values to unpack (expected 4, got 3)" and the whole turn crashes.

CHANGE: make both early-return paths return the 4-tuple with an empty tuple `()` as the fourth value. Change nothing else.

TESTS, written first, appended to tests/test_draft_makes.py with its existing helpers; each must call the real draft turn (`run(...)`) and must fail today with that ValueError ... no: the red run must fail on an assertion only, so wrap the call: use `apply_additions` directly from storygame.runtime.draft_additions on `state_for()` with `Addition` records built by parsing a reply through `parse_draft_reply` (see how tests/test_draft_additions.py calls apply_additions), and assert on the returned AppliedAdditions. Required tests:
1. test_makes_with_an_addition_that_has_no_usable_source_is_refused_not_a_crash: command "Fold the house gate into a paper airplane."; makes ["paper airplane"]; about ["house gate"]; one addition named "paper airplane" with made_from ["house gate"] (out of reach). Assert the call returns without raising, `result.refusals[0]["code"] == "player_named_creation"`, and `result.made == ()`. To keep the red run an assertion failure rather than an exception, call it inside `try/except ValueError as error: pytest.fail(...)` is NOT allowed; instead write `result = _call_or_none(...)` that returns None on ValueError, and assert `result is not None` first.
2. test_makes_with_an_addition_and_no_source_at_all_is_refused_not_a_crash: command "Fold a paper airplane."; makes ["paper airplane"]; about []; one addition "paper airplane" with no made_from. Same assertions.
Each new test under 10 s; report timings. Do not run the whole test suite.
'''
CHECK = r'''git diff --quiet HEAD -- packages storygame/runtime/draft_judge.py storygame/runtime/draft_request.py storygame/runtime/draft_reply.py || { echo "unexpected source change"; exit 1; }
cp storygame/runtime/draft_additions.py $W/out/new_additions.py
git show HEAD:storygame/runtime/draft_additions.py > storygame/runtime/draft_additions.py
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 tests/test_draft_makes.py -k "no_usable_source_is_refused_not_a_crash or no_source_at_all_is_refused_not_a_crash" > $W/out/red.log 2>&1 && red_rc=0 || red_rc=$?
cp $W/out/new_additions.py storygame/runtime/draft_additions.py
[ "$red_rc" -ne 0 ] || { echo "the new tests pass on the ORIGINAL code"; exit 1; }
grep -E "^E +(Assertion|assert)" $W/out/red.log > /dev/null || { tail -30 $W/out/red.log; echo "the red run did not fail on an assertion"; exit 1; }
! grep -E "^E +(ImportError|ModuleNotFoundError|NameError|SchemaError|SyntaxError|KeyError)" $W/out/red.log || { tail -30 $W/out/red.log; echo "red run failed for another reason"; exit 1; }
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 6 tests/test_draft_*.py tests/test_door_request.py --durations=3 > $W/out/draft.log 2>&1 || { tail -40 $W/out/draft.log; exit 1; }
tail -3 $W/out/draft.log
'''
light("m8unpack", SPEC, CHECK, r"^(storygame/runtime/draft_additions\.py|tests/test_draft_makes\.py)$",
      "The makes refusal paths return the same shape as the success path",
      ["test_makes_with_an_addition_that_has_no_usable_source_is_refused_not_a_crash", "test_makes_with_an_addition_and_no_source_at_all_is_refused_not_a_crash"])
