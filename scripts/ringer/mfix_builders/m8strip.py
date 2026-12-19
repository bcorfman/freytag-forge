from light import *

SPEC = r'''TASK M8STRIP (no model or network call). One change: when the engine made a thing this turn from `attempt.makes`, a dropped player-named addition no longer replaces the published text with the failed-search line.

Edit only storygame/runtime/draft_additions.py, storygame/runtime/draft_judge.py, tests/test_draft_makes.py and (only if an existing test pins the old behaviour) other tests/test_draft_*.py.

PROBLEM, seen live: the command "Tear a strip from the wall calendar to make a bookmark." The model lists makes ["bookmark"] and ALSO adds a second thing called "strip from wall calendar". The engine makes the bookmark (good) but refuses and drops the strip as a player-named creation, and the earlier change in storygame/runtime/draft_judge.py (`_dropped_addition_fallback`, stored as `dropped_addition_fallback` on the context and published in `_commit`) then publishes "Kristin finds no strip from wall calendar here." although the bookmark was made and the model's own prose describes it. The owner's ruling: the torn strip IS the bookmark; it does not exist separately, so there is nothing to report as missing.

CHANGE: record, on `AppliedAdditions` (storygame/runtime/draft_additions.py), the names of the things the engine made from `attempt.makes` in this call: add a field `made: tuple[str, ...] = ()` and fill it with the names of the additions that went through the makes path (both an addition of the model whose made_from the engine filled or accepted, and an addition the engine added itself), not names the engine ignored because the thing already existed. Make sure the AppliedAdditions that apply_additions finally returns carries it. In draft_judge.py `_build_context`, after the SECOND `apply_additions` call in the drop branch, if `additions.made` is not empty set `dropped_addition_fallback = None`, so the model's prose is published as it is. A dropped player-named addition on a turn that made nothing keeps publishing the failed-search line exactly as today. Change nothing else. No story or test word may be written into storygame/ (the check greps for "bookmark", "strip from", "calendar", "airplane", "umbrella").

TESTS, written first, appended to tests/test_draft_makes.py using its existing helpers:
1. test_a_dropped_part_name_keeps_the_prose_when_the_thing_was_made: command "Tear a strip from the wall calendar to make a bookmark."; reply prose "Kristin tears a strip from the wall calendar and keeps it as a bookmark."; attempt about ["wall calendar"], makes ["bookmark"]; additions [addition("strip from wall calendar", parent=sw("$player.first")), addition("bookmark", parent=sw("$player.first"))]. Assertions: a "bookmark" exists in the world; no thing named "strip from wall calendar" exists; the published text contains "keeps it as a bookmark"; the published text contains none of "finds no", "anywhere", "comes up empty".
2. test_a_dropped_named_thing_still_publishes_the_failed_search_line_when_nothing_was_made: the same command, attempt about ["wall calendar"], makes [], additions [addition("strip from wall calendar", parent=sw("$player.first"))], prose "Kristin tears a strip from the wall calendar." Assertions: the published text contains "strip from wall calendar" and one of "finds no", "anywhere", "comes up empty"; the published text does not contain "tears a strip"; no "strip from wall calendar" exists.
Each new test under 10 s; time and report. Do not run the whole test suite.
'''
CHECK = r'''! grep -rniE 'bookmark|strip from|calendar|airplane|umbrella' storygame/ || { echo "a test word is hard-coded in storygame"; exit 1; }
grep -q "made" storygame/runtime/draft_additions.py || { echo "AppliedAdditions has no made field"; exit 1; }
git diff --quiet HEAD -- packages storygame/runtime/draft_request.py storygame/runtime/draft_wire.py storygame/runtime/draft_reply.py storygame/runtime/draft_repair.py || { echo "unexpected source change"; exit 1; }
for f in draft_additions draft_judge; do cp storygame/runtime/$f.py $W/out/new_$f.py; git show HEAD:storygame/runtime/$f.py > storygame/runtime/$f.py; done
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 tests/test_draft_makes.py -k "test_a_dropped_part_name_keeps_the_prose_when_the_thing_was_made" > $W/out/red.log 2>&1 && red_rc=0 || red_rc=$?
for f in draft_additions draft_judge; do cp $W/out/new_$f.py storygame/runtime/$f.py; done
[ "$red_rc" -ne 0 ] || { echo "test 1 passes on the ORIGINAL code"; exit 1; }
grep -E "^E +(Assertion|assert)" $W/out/red.log > /dev/null || { tail -30 $W/out/red.log; echo "test 1 does not fail on an assertion on the original code"; exit 1; }
! grep -E "^E +(ImportError|ModuleNotFoundError|NameError|SchemaError|SyntaxError|TypeError|KeyError)" $W/out/red.log || { tail -30 $W/out/red.log; echo "red run failed for another reason"; exit 1; }
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 6 tests/test_draft_*.py tests/test_door_request.py --durations=3 > $W/out/draft.log 2>&1 || { tail -40 $W/out/draft.log; exit 1; }
tail -3 $W/out/draft.log
'''
light("m8strip", SPEC, CHECK, r"^(storygame/runtime/draft_(additions|judge)\.py|tests/[a-z_0-9]+\.py)$",
      "A dropped part name no longer hides the prose when the engine made the thing",
      ["test_a_dropped_part_name_keeps_the_prose_when_the_thing_was_made", "test_a_dropped_named_thing_still_publishes_the_failed_search_line_when_nothing_was_made"])
