from common import *

# SFT26b: the SFT26 run died mid-check; its tree left two surviving mutants.
SPEC = r'''TASK SFT26b (free, no model or network call; a very small follow-up in two files). Only this one Ringer run is going; use `-n 0` for targeted runs.

storygame/runtime/draft_reply.py `_review_bullets` (already committed) reads a judge reply written as a bullet list. Two deliberate breakages of it pass every test today. Fix both, tests first.

1. `_review_bullets` picks the first FIELD bullet and lets a single intro line ending in `:` come before it. A bullet line that is not one of the four fields can therefore pass as the intro (`* note: see below:` followed by the four fields is accepted today). That is wrong: a bullet before the fields must be refused with bad_json. Simplest form: the first bullet line of any name ends the intro, so the loop's existing "name not in fields" refusal catches it; remove the then-needless `field_indexes` collecting and the membership test in it.
2. `_review_word` strips a wrapper (`**`, backtick, double quote) only when the value BOTH starts and ends with it. No test shows that a value with only a leading wrapper is refused.

In tests/test_draft_reply.py add these two cases to the parametrize list of test_a_bullet_list_review_is_refused_when_it_is_not_exactly_the_four_fields:
  "* note: see below:\n* answers_command: yes\n* changes_match: yes\n* discovery_met: yes\n* conflicts: []"
  "* answers_command: \"yesx\n* changes_match: yes\n* discovery_met: yes\n* conflicts: []"
The first must fail before the code change (say so); the second passes already and pins behaviour. Everything else keeps behaving as now. Run tests/test_draft_reply.py, tests/test_draft_review.py and tests/test_draft_turn.py.
Edit only: storygame/runtime/draft_reply.py, tests/test_draft_reply.py. No other file.
'''
CHECK = r'''timeout 600 $PY -m pytest -q -p no:cacheprovider -n 4 tests/test_draft_reply.py tests/test_draft_review.py tests/test_draft_turn.py > $W/out/focused.log 2>&1 || { tail -30 $W/out/focused.log; exit 1; }
tail -1 $W/out/focused.log
cat > $W/out/cases.py <<'PYEND'
from storygame.runtime.draft_reply import ReplyRefused, parse_review_reply

rest = "* changes_match: yes\n* discovery_met: yes\n* conflicts: []"
for raw in ("* note: see below:\n* answers_command: yes\n" + rest, '* answers_command: "yesx\n' + rest):
    try:
        parse_review_reply(raw)
    except ReplyRefused as error:
        assert error.code == "bad_json", error.code
    else:
        raise SystemExit(f"must be refused: {raw!r}")
good = "Here is the review of the draft:\n\n* answers_command: yes\n" + rest
assert parse_review_reply(good).answers_command == "yes"
PYEND
PYTHONPATH=$PYTHONPATH $PY $W/out/cases.py || exit 1
grep -q 'see below' tests/test_draft_reply.py || { echo "the note-bullet test case is missing"; exit 1; }
grep -q 'yesx' tests/test_draft_reply.py || { echo "the leading-wrapper test case is missing"; exit 1; }
# the whole SFT26 change (since main), every breakable line
timeout 900 $PY scripts/mutation_gate.py --base 1b845cb2 --paths storygame/runtime/draft_reply.py --tests tests/test_draft_reply.py tests/test_draft_review.py tests/test_draft_turn.py --max-mutants 200 > $W/out/gate-all.log 2>&1 || { grep -E "^(SURVIVED|ERROR)|^mutation gate" $W/out/gate-all.log | head -30; exit 1; }
tail -1 $W/out/gate-all.log
'''
allowed = "^storygame/runtime/draft_reply\\.py$|^tests/test_draft_reply\\.py$"
m = manifest("sft26b", SPEC, CHECK, allowed, "A non-field bullet before the four fields is refused; the whole bullet parser survives the mutation gate.", [], 1800, 8)
write("sft26b", m)
