from light import *

OLD = "Names of new things the player makes from things here. Use [] if the command makes nothing."
NEW = "Names of new things the player makes from things here. Use [] if the command makes nothing or the attempt stops before it is made."
SPEC = r'''TASK M8WORDING (no model or network call). One change: one sentence of request text.

Edit only storygame/runtime/draft_request.py and the tests/ files that pin this sentence (search tests/ for the old text).

TODAY the reply format's `attempt.makes` entry in storygame/runtime/draft_request.py reads exactly:
  "Names of new things the player makes from things here. Use [] if the command makes nothing."
CHANGE it to exactly:
  "Names of new things the player makes from things here. Use [] if the command makes nothing or the attempt stops before it is made."
(The line may be split over two string literals in the source; the joined text must be exactly the new sentence.) Change no other request or instruction text, and no other source file.

TESTS: update every existing test that pins the old sentence (at least tests/test_draft_attempt_makes.py::test_request_asks_for_makes_and_new_made_from_text) to the new sentence, and make sure that test fails on the old sentence. Time the tests you touch (under 10 s each) and report any over 10 s. Do not run the whole test suite.
'''
CHECK = r'''grep -q "Use \[\] if the command makes nothing or the attempt stops before it is made." storygame/runtime/draft_request.py || { echo "new sentence missing"; exit 1; }
! grep -rn --include="*.py" "Use \[\] if the command makes nothing\.\"" storygame tests || { echo "old sentence still pinned"; exit 1; }
git diff --quiet HEAD -- packages storygame/runtime/draft_wire.py storygame/runtime/draft_reply.py storygame/runtime/draft_additions.py storygame/runtime/draft_judge.py storygame/runtime/draft_repair.py || { echo "only draft_request.py may change in storygame"; exit 1; }
git show HEAD:storygame/runtime/draft_request.py > $W/out/orig_request.py
cp storygame/runtime/draft_request.py $W/out/new_request.py
cp $W/out/orig_request.py storygame/runtime/draft_request.py
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 tests/test_draft_attempt_makes.py -k "test_request_asks_for_makes_and_new_made_from_text" > $W/out/red.log 2>&1 && red_rc=0 || red_rc=$?
cp $W/out/new_request.py storygame/runtime/draft_request.py
[ "$red_rc" -ne 0 ] || { echo "the pinning test passes on the ORIGINAL code"; exit 1; }
grep -E "^E +(Assertion|assert)" $W/out/red.log > /dev/null || { tail -30 $W/out/red.log; echo "the red run did not fail on an assertion"; exit 1; }
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 6 tests/test_draft_*.py tests/test_door_request.py --durations=3 > $W/out/draft.log 2>&1 || { tail -40 $W/out/draft.log; exit 1; }
tail -3 $W/out/draft.log
'''
light("m8wording", SPEC, CHECK, r"^(storygame/runtime/draft_request\.py|tests/[a-z_0-9]+\.py)$",
      "attempt.makes says to use [] when the attempt stops before the thing is made", ["test_request_asks_for_makes_and_new_made_from_text"])
