from common import *

# SFT26 (owner, 2026-12-15, "fix the judge's JSON parsing"). Across every recorded judge reply (647), 8 came back as a
# markdown bullet list instead of the JSON object, for example
#   Here is the review of the draft:\n\n* answers_command: yes\n* changes_match: yes\n* discovery_met: yes\n* conflicts: []\n\nThe draft ...
# Each one is refused as bad_json and costs a retry call. The meaning is unambiguous when the three verdicts are plain
# words and conflicts is empty, so the parser should read it. The other 15 unparseable replies are JSON with a value
# outside the allowed set (for example caused_by "changes"); those stay refused. The bare unquoted yes/no case already works.
SPEC = r'''TASK SFT26 (free, no model or network call; one small parser change with tests). Only this one Ringer run is going; use `-n 0` for targeted runs.

PROBLEM. storygame/runtime/draft_reply.py `parse_review_reply` reads the judge's reply with `_review_json`, which looks for the first `{`. The judge sometimes answers with a bullet list instead of a JSON object. A real reply, word for word:

Here is the review of the draft:

* answers_command: yes
* changes_match: yes
* discovery_met: yes
* conflicts: []

The draft answers the player's command to look around ...

That raises ReplyRefused("bad_json"), the line retries the review and spends one more request. 8 of 647 recorded judge replies look like this.

FIX. In `parse_review_reply` (draft_reply.py), when the reply has NO `{` at all, try to read it as the bullet form: accept it ONLY if every one of the four lines `answers_command`, `changes_match`, `discovery_met`, `conflicts` appears exactly once as `<optional spaces>*<spaces><name>:<spaces><value>` (a leading `-` is also fine instead of `*`), where `answers_command` and `changes_match` are `yes` or `no`, `discovery_met` is `yes`, `no`, `uncertain` or `null`, and `conflicts` is exactly `[]` (also accept `none` in any case). Words may be wrapped in `**` or backticks or double quotes and the case of the value is ignored. Anything else (a missing field, a duplicate field, another value, a non-empty `conflicts`, a nested list under conflicts, text that is not one of these four lines before the first of them other than a single intro sentence ending in `:`) stays refused with the SAME refusal code it raises today (`bad_json`), never a new code. The result is the same ReviewReply a JSON reply with the same values gives (conflicts empty). A reply that contains `{` is parsed exactly as today: do not change `_review_json` or the JSON path in any way. Explanatory prose after the four lines is ignored.
Do not change the draft reply parser, the judge's request, or any frozen request.

TESTS, exact names, in tests/test_draft_reply.py (an existing file), written FIRST and seen to fail on their assertion before the fix (say what the first failure was), each under 10 s:
- test_a_bullet_list_review_with_no_conflicts_is_read (the real reply above, word for word including the trailing sentence: answers yes, changes_match yes, discovery_met yes, no conflicts; and the same reply with `null` and `uncertain` for discovery_met and with `no` verdicts, with `**` bold names, and with `-` bullets).
- test_a_bullet_list_review_is_refused_when_it_is_not_exactly_the_four_fields (each refused with bad_json: a missing field, a repeated field, `answers_command: maybe`, `conflicts: [x]`, a conflicts line followed by a nested bullet, an empty reply, a reply with the four fields but one before a stray non-intro line).
- test_a_review_with_json_is_not_read_as_bullets (a reply containing `{` that is bad JSON but also holds the four bullet lines is still refused bad_json; a valid JSON reply is read as before).
Keep every existing test passing: run tests/test_draft_reply.py, tests/test_draft_review.py and tests/test_draft_turn.py.
Edit only: storygame/runtime/draft_reply.py, tests/test_draft_reply.py, tests/shard_durations.json if sync_derived asks. No other file.
'''
names = [
    "test_a_bullet_list_review_with_no_conflicts_is_read",
    "test_a_bullet_list_review_is_refused_when_it_is_not_exactly_the_four_fields",
    "test_a_review_with_json_is_not_read_as_bullets",
]
CHECK = r'''bad=$(git status --porcelain --untracked-files=all | grep -v -E "storygame/runtime/draft_reply\.py|tests/test_draft_reply\.py|tests/shard_durations\.json|scripts/mutation_exemptions/sft26\.json" || true)
[ -z "$bad" ] || { echo "unexpected changed files: $bad"; exit 1; }
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 4 tests/test_draft_reply.py tests/test_draft_review.py tests/test_draft_turn.py > $W/out/focused.log 2>&1 || { tail -30 $W/out/focused.log; exit 1; }
tail -1 $W/out/focused.log
# every recorded judge reply: none that is a plain bullet list may still be refused
cat > $W/replay.py <<'PYEND'
import glob
import json
import re
import sys

from storygame.runtime.draft_reply import ReplyRefused, parse_review_reply

fixed = still = same = 0
for path in sorted(glob.glob(".plans/new-game-plan/step4-run/live/ledger-*.jsonl")):
    for line in open(path, encoding="utf-8"):
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if row.get("kind") != "review" or not row.get("narration"):
            continue
        text = row["narration"]
        try:
            parse_review_reply(text, fact_handles=None)
            same += 1
        except ReplyRefused:
            plain = "{" not in text and re.search(r"^\s*[*-]\s*\W*answers_command", text, re.M) and re.search(r"conflicts\W*:\W*(\[\]|none)", text, re.I | re.M)
            if plain:
                print("a plain bullet reply is still refused:", text[:200].replace("\n", " | "))
                sys.exit(1)
            still += 1
print(f"replay: {same} replies parse, {still} stay refused (all with a value outside the allowed set or no usable form)")
PYEND
$PY $W/replay.py || exit 1
'''
allowed = "^storygame/runtime/draft_reply\\.py$|^tests/test_draft_reply\\.py$|^tests/shard_durations\\.json$"
m = manifest("sft26", SPEC, CHECK, allowed, "A judge reply written as a four-line bullet list with no conflicts is read; every other reply is handled as before.", names, 2400, 8)
write("sft26", m)
