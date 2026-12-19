from common import *
from light import LIGHT_TAIL

# Owner, 2026-12-18 (M8 crafting design, Task 2, step a): the reply's attempt gains an optional `makes` list.
# This step only parses and asks for it; nothing acts on it yet (step b does).
SPEC = r'''TASK M8MAKES (no model or network call). One change: the draft reply's `attempt` gains an optional list `makes`, and the request asks the model for it. Nothing acts on `makes` in this task.

Edit only storygame/runtime/draft_reply.py, storygame/runtime/draft_wire.py, storygame/runtime/draft_request.py, the new file tests/test_draft_attempt_makes.py, existing tests/test_draft_*.py and tests/test_door_request.py that pin the request format, tests/shard_durations.json (one row for the new file: run `.venv/bin/python scripts/regen_shard_durations.py --missing-only`). Another task will later change storygame/runtime/draft_additions.py and draft_repair.py: do not touch them.

PARSE (storygame/runtime/draft_reply.py, `_attempt` near line 276, `Attempt` near line 83): `attempt` keeps its required keys `about` and `relocates`. It also accepts an OPTIONAL key `makes`: a list of at most 2 strings, each non-empty and at most 80 characters (use the same `_list` / `_string(..., nonempty=True, limit=80)` helpers as the other two lists; a third entry, a non-string entry, an empty or 81-character entry, or a value that is not a list raises ReplyRefused with the field `attempt.makes...`). A missing `makes` reads as `()`. Add `makes: tuple[str, ...] = ()` as the last field of the `Attempt` named tuple so every existing `Attempt(about, relocates)` call still works.

FORMAT (storygame/runtime/draft_wire.py and storygame/runtime/draft_request.py): the reply format sent to the model gains one more line under `attempt`, right after `relocates`, with exactly this text:
  "makes": "Names of new things the player makes from things here. Use [] if the command makes nothing."
`draft_wire.py` builds the text lines from that format and rejects unknown keys (`_check(fmt["attempt"], {"about", "relocates"}, "attempt")` near line 145, and the `for key in ("about", "relocates")` loop under it): extend both so `makes` is accepted and rendered the same way as the other two lines, as "attempt.makes: <text>". Also add `"makes": []` to the attempt in the wire EXAMPLE (line 13) only if the example is part of the text the model is sent; if so the example reply must still parse. In draft_request.py replace the `made_from` text (near line 307) with exactly:
  "For a thing listed in attempt.makes: the names of the things here it is made from."
Change no other request or instruction text.

RE-FREEZE (free): the request text changed, so rebuild the frozen request files and update the checksum file, exactly as described here:
No frozen request files exist any more (the step 4 proof tooling was retired), so there is nothing to re-freeze: do not look for storygame.runtime.step4_proofs or step4_cues.
TESTS, written first in the new file tests/test_draft_attempt_makes.py (import what the existing tests import; use parse_draft_reply from storygame.runtime.draft_reply as tests/test_draft_player_named.py does, and build_draft_payload as test_request_lists_made_from does). Required tests and assertions:
1. test_attempt_makes_is_parsed: a reply whose attempt is {"about": ["manuscript pages"], "relocates": [], "makes": ["paper airplane"]} parses and `parsed.attempt.makes == ("paper airplane",)`.
2. test_attempt_without_makes_reads_as_empty: attempt {"about": [], "relocates": []} parses and `parsed.attempt.makes == ()`.
3. test_attempt_makes_rejects_bad_shapes: parametrized over makes = "paper airplane" (not a list), [1], ["a", "b", "c"], [""], ["x" * 81]; each raises ReplyRefused.
4. test_request_asks_for_makes_and_new_made_from_text: the built request's reply-format text contains exactly "attempt.makes: Names of new things the player makes from things here. Use [] if the command makes nothing." and contains exactly "For a thing listed in attempt.makes: the names of the things here it is made from." and no longer contains "such as a paper boat folded".
Existing tests that pin the old made_from text or the attempt format (for example test_request_lists_made_from in tests/test_draft_player_named.py, and any test that compares the whole format text) must be updated to the new text. Each new test must run in under 10 seconds; time them with --durations=5 and report any over 10 s in your final message. Do not run the whole test suite.
'''
CHECK_BODY = r'''grep -q "Names of new things the player makes from things here. Use \[\] if the command makes nothing." storygame/runtime/draft_request.py || { echo "makes text missing from draft_request.py"; exit 1; }
grep -q "For a thing listed in attempt.makes: the names of the things here it is made from." storygame/runtime/draft_request.py || { echo "new made_from text missing"; exit 1; }
git diff --quiet HEAD -- packages storygame/runtime/draft_additions.py storygame/runtime/draft_repair.py storygame/runtime/draft_judge.py || { echo "only draft_reply, draft_wire and draft_request may change in storygame"; exit 1; }
# red proof: with the original three source files, the new tests must fail on assertions or on ReplyRefused, not on a broken fixture
mkdir -p $W/out/new $W/out/orig
for f in draft_reply draft_wire draft_request; do
  cp storygame/runtime/$f.py $W/out/new/$f.py
  git show HEAD:storygame/runtime/$f.py > storygame/runtime/$f.py
done
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 tests/test_draft_attempt_makes.py > $W/out/red.log 2>&1 && red_rc=0 || red_rc=$?
for f in draft_reply draft_wire draft_request; do cp $W/out/new/$f.py storygame/runtime/$f.py; done
[ "$red_rc" -ne 0 ] || { echo "the new tests pass on the ORIGINAL code: they do not prove the change"; exit 1; }
grep -E "^E +(Assertion|assert|DID NOT RAISE|Failed: DID NOT RAISE)" $W/out/red.log > /dev/null || { tail -30 $W/out/red.log; echo "the new tests fail on the original code, but not on an assertion"; exit 1; }
! grep -E "^E +(ImportError|ModuleNotFoundError|NameError|SchemaError|SyntaxError)" $W/out/red.log || { tail -30 $W/out/red.log; echo "the red run failed for a reason other than the assertions"; exit 1; }
timeout 900 $PY -m pytest -q -p no:cacheprovider -n 6 tests/test_draft_*.py tests/test_door_request.py tests/test_beat_where_runtime.py --durations=5 > $W/out/draft.log 2>&1 || { tail -40 $W/out/draft.log; exit 1; }
tail -3 $W/out/draft.log
'''
key = "m8makes"
allowed = r"^(storygame/runtime/draft_(reply|wire|request)\.py|tests/[a-z_0-9]+\.py|tests/shard_durations\.json)$"
names = ["test_attempt_makes_is_parsed", "test_attempt_without_makes_reads_as_empty", "test_attempt_makes_rejects_bad_shapes", "test_request_asks_for_makes_and_new_made_from_text"]
check = (CHECK_HEAD % {"key": key}) + CHECK_BODY + need_tests(names) + (LIGHT_TAIL % {"key": key, "allowed": allowed})
m = manifest(key, SPEC, CHECK_BODY, allowed, "attempt.makes parsed and requested; nothing acts on it yet", names, timeout=2700)
m["tasks"][0]["check"] = check
m["tasks"][0]["check_timeout_s"] = 1500
write(key, m)
