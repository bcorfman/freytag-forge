from light import *

SPEC = r'''TASK M8PART (no model or network call). One change: when refused additions are dropped, any remaining addition's `made_from` stops naming the dropped ones.

Edit only storygame/runtime/draft_judge.py and tests/test_draft_makes.py.

PROBLEM, seen live and reproduced free: the command "Tear a strip from the wall calendar to make a bookmark." The model replies with attempt.makes ["bookmark"], attempt.about ["wall calendar"], additions [A: "strip from wall calendar" (no made_from), B: "bookmark" with made_from ["strip from wall calendar"]] and a change {"op":"place","thing":"strip from wall calendar","to":"Kristin","by":"Kristin"}. The owner's ruling: the torn strip IS the bookmark, it does not exist separately. Today the engine refuses A (a player-named thing not in makes) and `_drop_refused_additions` (storygame/runtime/draft_judge.py, near line 300) drops A and the change that names A, but B still lists the dropped A in its made_from, so on the second `apply_additions` call B is refused too (its source is not a known thing), the turn becomes a piece failure, and the model's retry gives up. The player ends with nothing made.

CHANGE: in `_drop_refused_additions`, for every addition that is kept, remove from its `made_from` any name that belongs to a dropped addition (compare casefolded names, as the function already does for `names`), using dataclasses.replace; additions with an empty made_from are untouched. The second `apply_additions` call then sees B with an empty made_from and, because B is listed in attempt.makes, the engine fills its sources from attempt.about (existing behaviour). Change nothing else. No story or test word may be written into storygame/ (the check greps for "bookmark", "strip from", "calendar", "airplane", "umbrella").

TEST, written first, appended to tests/test_draft_makes.py with its existing helpers (state_for, reply, addition, run; the `reply` helper accepts the attempt and the changes as the earlier tests there use them; extend it with a `changes=()` argument if it has none, default unchanged): test_a_dropped_part_is_not_a_source_of_the_thing_made: command "Tear a strip from the wall calendar to make a bookmark."; prose "Kristin tears a strip from the wall calendar and keeps it as a bookmark."; attempt {"about": ["wall calendar"], "relocates": [], "makes": ["bookmark"]}; additions [addition("strip from wall calendar", parent=sw("$player.first")), addition("bookmark", parent=sw("$player.first"), made_from=["strip from wall calendar"])]; changes [{"op": "place", "thing": "strip from wall calendar", "to": sw("$player.first"), "by": sw("$player.first")}]. Assertions: the first record's stop is None; its repair is None (no retry was needed); a "bookmark" exists in the world and the protagonist can reach it; no thing named "strip from wall calendar" exists; the published text contains "keeps it as a bookmark". Time it (under 10 s) and report. Do not run the whole test suite.
'''
CHECK = r'''! grep -rniE 'bookmark|strip from|calendar|airplane|umbrella' storygame/ || { echo "a test word is hard-coded in storygame"; exit 1; }
git diff --quiet HEAD -- packages storygame/runtime/draft_additions.py storygame/runtime/draft_request.py storygame/runtime/draft_reply.py storygame/runtime/draft_repair.py || { echo "only draft_judge.py may change in storygame"; exit 1; }
cp storygame/runtime/draft_judge.py $W/out/new_judge.py
git show HEAD:storygame/runtime/draft_judge.py > storygame/runtime/draft_judge.py
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 tests/test_draft_makes.py -k "test_a_dropped_part_is_not_a_source_of_the_thing_made" > $W/out/red.log 2>&1 && red_rc=0 || red_rc=$?
cp $W/out/new_judge.py storygame/runtime/draft_judge.py
[ "$red_rc" -ne 0 ] || { echo "the new test passes on the ORIGINAL code"; exit 1; }
grep -E "^E +(Assertion|assert)" $W/out/red.log > /dev/null || { tail -30 $W/out/red.log; echo "the red run did not fail on an assertion"; exit 1; }
! grep -E "^E +(ImportError|ModuleNotFoundError|NameError|SchemaError|SyntaxError|KeyError|AssertionError: fake model)" $W/out/red.log || { tail -30 $W/out/red.log; echo "red run failed for another reason"; exit 1; }
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 6 tests/test_draft_*.py tests/test_door_request.py --durations=3 > $W/out/draft.log 2>&1 || { tail -40 $W/out/draft.log; exit 1; }
tail -3 $W/out/draft.log
'''
light("m8part", SPEC, CHECK, r"^(storygame/runtime/draft_judge\.py|tests/test_draft_[a-z_]*\.py)$",
      "A dropped part name is no longer a source of the thing made",
      ["test_a_dropped_part_is_not_a_source_of_the_thing_made"])
