from light import *

# Owner, 2026-12-18 (Q6): the model invents damage values ("modified", "damaged", "torn"); the engine accepts only
# "destroyed" and "incapacitated". Tell the model, in the damage entry of the reply format, when damage is meant.
SPEC = r'''TASK M8DAMAGE (no model or network call). One change: one added line in the reply format sent to the model.

Edit only storygame/runtime/draft_request.py and the tests/test_draft_*.py files that pin the reply-format text, plus the new test below in tests/test_draft_request.py.

TODAY: in `_reply_format` (storygame/runtime/draft_request.py near lines 372-382) the `damage` entry is {"required": ["op", "thing", "value", "by"], "by": "The name of who makes the change.", "value": ["destroyed", "incapacitated"]}. The model often writes values the engine refuses (for example "damaged" or "modified" when a page is torn), so the engine throws the change out and spends a retry.

CHANGE: add exactly one key to that `damage` entry, `"thing"`, with exactly this text: "Use damage only when a thing is destroyed or can no longer be used. Describe tearing, bending or marking in the prose only." `draft_wire.py` already accepts a `thing` key in a changes rule and renders it as a line under the damage lines, so no other file changes. Change no other request or instruction text.

TEST, written first, in tests/test_draft_request.py: test_damage_format_says_when_damage_is_meant: build the request the way the neighbouring tests there do and assert that the reply-format text contains exactly "Use damage only when a thing is destroyed or can no longer be used. Describe tearing, bending or marking in the prose only." Update any existing test that pins the whole format text. Time the new test (under 10 s) and report. Do not run the whole test suite.
'''
CHECK = r'''grep -q "Use damage only when a thing is destroyed or can no longer be used. Describe tearing, bending or marking in the prose only." storygame/runtime/draft_request.py || { echo "damage line missing"; exit 1; }
git diff --quiet HEAD -- packages storygame/runtime/draft_wire.py storygame/runtime/draft_reply.py storygame/runtime/draft_additions.py storygame/runtime/draft_judge.py || { echo "only draft_request.py may change in storygame"; exit 1; }
git show HEAD:storygame/runtime/draft_request.py > $W/out/orig_request.py
cp storygame/runtime/draft_request.py $W/out/new_request.py
cp $W/out/orig_request.py storygame/runtime/draft_request.py
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 tests/test_draft_request.py -k "test_damage_format_says_when_damage_is_meant" > $W/out/red.log 2>&1 && red_rc=0 || red_rc=$?
cp $W/out/new_request.py storygame/runtime/draft_request.py
[ "$red_rc" -ne 0 ] || { echo "the new test passes on the ORIGINAL code"; exit 1; }
grep -E "^E +(Assertion|assert)" $W/out/red.log > /dev/null || { tail -30 $W/out/red.log; echo "the red run did not fail on an assertion"; exit 1; }
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 6 tests/test_draft_*.py tests/test_door_request.py --durations=3 > $W/out/draft.log 2>&1 || { tail -40 $W/out/draft.log; exit 1; }
tail -3 $W/out/draft.log
'''
light("m8damage", SPEC, CHECK, r"^(storygame/runtime/draft_request\.py|tests/[a-z_0-9]+\.py)$",
      "The reply format says when damage is meant", ["test_damage_format_says_when_damage_is_meant"])
