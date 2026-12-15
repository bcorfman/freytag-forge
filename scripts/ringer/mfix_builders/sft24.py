from common import *

# SFT24 (replaces the failed SFT22 run). The quick suite after authoring the not_yet_known lines showed three more
# things: (1) tests pin which real claims carry a line (SFT22's three tests), (2) two more tests pin facts that moved
# (the discovery briefing line, the 2B entry gating), (3) two real engine faults: the NOT KNOWN YET list repeats a line
# when two claims share one (1A: k_sl_1a_b_r0 and k_sl_1a_b_r0w), and the briefing sentence about the discovery field
# is sent even when no opportunity is listed (it is meaningless there and contradicts the empty discovery field).
SPEC = r'''TASK SFT24 (free, no model or network call; one small engine fix, its tests, and a re-freeze). Only this one Ringer run is going; use `-n 0` for targeted runs.

PART 1, the engine (storygame/runtime/draft_request.py and storygame/runtime/draft_screenplay.py).
(a) The NOT KNOWN YET list is built in draft_request.py (the `not_known_yet = [item.not_yet_known for item in ... ]` comprehension). Two claims may share one line word for word (1A: k_sl_1a_b_r0 and k_sl_1a_b_r0w), which prints the same entry twice. Drop a repeated entry; keep the first occurrence and the scene order of the rest. The validation loop that rejects a blocked term runs on the same list.
(b) `BRIEFING_LINES["not_known_yet"]` in draft_screenplay.py holds three lines; the third ("A listed opportunity can still reveal it. When the command fits one, put its handle in the discovery field.") is meaningful only when the request lists opportunities (the payload has an `opportunities` key). Move the third line, word for word, into its own entry `BRIEFING_LINES["not_known_yet_opportunity"]` (a one-line tuple) and leave `BRIEFING_LINES["not_known_yet"]` with the first two lines. In draft_request.py, when the NOT KNOWN YET list is present, send the first two lines, and send the opportunity line right after them ONLY when the payload lists opportunities; with no opportunity listed the instructions carry no word about the discovery field. Read how the payload gets its `opportunities` key before the instruction lines are inserted so the test is made at the right moment. Every request that lists opportunities stays byte-identical (same lines, same order); every request without them loses only that one sentence.

PART 2, tests. You may edit: tests/test_not_yet_known.py, tests/test_draft_request.py, tests/test_draft_discovery.py, tests/test_2b_delivery_repeat.py, tests/test_request_lists.py. Production code beyond PART 1 and story data do not change. Keep every existing test name.
2.1 tests/test_not_yet_known.py pins which REAL story claims carry a `not_yet_known` line; the story now has lines on more claims (1A, 1B, 1C, 2B, 3C), so three tests fail: test_a_claim_without_the_field_adds_no_list (asserts the exact real 1C list), test_the_list_holds_this_scenes_unknown_claims_in_scene_order (asserts the real list after its two edited lines), test_the_field_survives_source_compile_and_the_package_round_trip (asserts claim k_sl_1a_a_r1 has no field; it has one now). Fix them so they do not depend on the real story's lines: add a helper `_bare_package()` that returns PACKAGE with every claim's `not_yet_known` set to None (same claims, same order), built with `_package_with_claims`; test_a_claim_without_the_field_adds_no_list uses it (via _use_package with monkeypatch as the other tests do; the payload has NO `not_known_yet` key; add the `monkeypatch` argument); test_the_list_holds_this_scenes_unknown_claims_in_scene_order starts from it, gives k_sl_1c_b_r1 and k_sl_1c_b_r2 their two lines as now, and expects exactly those two in scene order; in test_the_field_survives_source_compile_and_the_package_round_trip pick the claim with no line dynamically: `absent = next(item for item in compiled.knowledge.knowledge if item.not_yet_known is None)` and keep every other assertion. Any other test there that starts from the real PACKAGE and depends on real lines starts from the bare package.
2.2 tests/test_draft_request.py::test_discovery_instruction_and_reply_format_follow_offered_opportunity expects exactly three discovery lines; the request now also carries the NOT KNOWN YET opportunity sentence (it mentions the discovery field) because the real story has lines in that scene. Expect it as the fourth line, compared to `BRIEFING_LINES["not_known_yet_opportunity"][0]` (import it there; do not retype the sentence).
2.3 tests/test_2b_delivery_repeat.py::test_the_gating_of_the_two_entries_is_unchanged compares a live claim with its frozen twin and the live claim now has a `not_yet_known` field the frozen twin lacks: add "not_yet_known" to the `excluded` set (it is a request-list line, not gating).
2.4 tests/test_draft_discovery.py::test_no_offer_sends_nothing_about_discovery must pass UNCHANGED with the new engine (this is the proof PART 1(b) is right); do not edit it.
2.5 New tests, exact names, written FIRST and seen to fail on their assertion before PART 1, each under 10 s:
- in tests/test_not_yet_known.py: test_a_line_two_claims_share_is_listed_once (two uncommitted claims in one scene with the same line, plus a third with another line: the list has the shared line once, then the other, in scene order; a bare package plus `_package_with_claims`).
- in tests/test_not_yet_known.py: test_the_opportunity_sentence_is_sent_only_with_a_listed_opportunity (the same list of one line twice: with an opportunity listed, the instructions hold the sentence `BRIEFING_LINES["not_known_yet_opportunity"][0]`; with none listed they do not, and the two other briefing lines are still there). Build the with-opportunity request like tests/test_draft_request.py does for the offered opportunity.
- in tests/test_request_lists.py: test_every_briefing_line_has_a_job (every line in BRIEFING_LINES is a non-empty single-line string; "not_known_yet_opportunity" has exactly one line that mentions the discovery field; "not_known_yet" has exactly two lines and none mentions the discovery field).

PART 3, re-freeze (free): run `.venv/bin/python -m storygame.runtime.sync_derived` (write command, no flag). It rebuilds the frozen request files for gate S, m6 and m7 and their hashes. Every row it changes must differ from its old row ONLY by the removed repeated entries of the NOT KNOWN YET list (in the payload list and as the repeated bullet line in the user text) or by the dropped opportunity sentence; every other row is byte-identical. Leave every pinned proof record alone (`dry/m7-sf*`, `dry/m7-1c*`, other `dry/m6*` records): sync_derived never rebuilds them.
'''
names = [
    "test_a_line_two_claims_share_is_listed_once",
    "test_the_opportunity_sentence_is_sent_only_with_a_listed_opportunity",
    "test_every_briefing_line_has_a_job",
]
CHECK = r'''bad=$(git status --porcelain --untracked-files=all -- data docs scripts/ringer .plans/new-game-plan/step4-run/live || true)
[ -z "$bad" ] || { echo "no story, doc, ringer or live-run file may change: $bad"; exit 1; }
for p in m7-sfa m7-sfb m7-sfc m7-sfd m7-sfg m7-sfh m7-sfi m7-sfj m7-sfk m7-sfl m7-sfm m7-sfn m7-sfo m7-sfp m7-sfq m7-sfr m7-1c m7-1cb m7-1cc m7-1cd m7-lighthouse m7-nudge m6-cuemove; do git diff --quiet HEAD -- $R/dry/$p || { echo "proof record $p changed"; exit 1; }; done
grep -q "not_known_yet_opportunity" storygame/runtime/draft_screenplay.py || { echo "BRIEFING_LINES needs the not_known_yet_opportunity entry"; exit 1; }
''' + DRY_FROZEN + r'''$PY - <<'PYEND'
import json
import subprocess

R = ".plans/new-game-plan/step4-run/dry/"
SENTENCE = "A listed opportunity can still reveal it. When the command fits one, put its handle in the discovery field."


def rows(text):
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def dedupe(items):
    seen = []
    for item in items:
        if item not in seen:
            seen.append(item)
    return seen


changed = untouched = 0
for name in ("payloads.jsonl", "m6/payloads.jsonl", "m7/payloads.jsonl"):
    old = rows(subprocess.run(["git", "show", "HEAD:" + R + name], capture_output=True, text=True, check=True).stdout)
    new = rows(open(R + name, encoding="utf-8").read())
    assert len(old) == len(new), (name, "row count changed")
    for a, b in zip(old, new):
        assert a["case"] == b["case"] and a.get("sample") == b.get("sample"), (name, "case order changed")
        if a == b:
            untouched += 1
            continue
        changed += 1
        expect = json.loads(json.dumps(a))
        lines = expect["payload"].get("not_known_yet")
        if lines:
            expect["payload"]["not_known_yet"] = dedupe(lines)
        user = expect["user"]
        if lines and len(lines) != len(dedupe(lines)):
            out, seen = [], set()
            for text in user.split("\n"):
                if text.startswith("- ") and text[2:] in lines:
                    if text in seen:
                        continue
                    seen.add(text)
                out.append(text)
            expect["user"] = "\n".join(out)
        if "opportunities" not in expect["payload"]:
            expect["system"] = "\n".join(x for x in expect["system"].split("\n") if SENTENCE not in x)
        assert expect == b, (name, a["case"], "a changed row differs by more than the repeated list entries or the opportunity sentence")
print(f"re-freeze: {changed} rows changed only as allowed, {untouched} rows byte-identical")
assert changed > 0, "the duplicates in the gate S requests must be gone"
for name in ("payloads.jsonl", "m6/payloads.jsonl", "m7/payloads.jsonl"):
    for row in rows(open(R + name, encoding="utf-8").read()):
        lines = row["payload"].get("not_known_yet") or []
        assert len(lines) == len(set(lines)), (name, row["case"], "repeated list entry left")
PYEND
timeout 600 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { tail -20 $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 6 tests/test_not_yet_known.py tests/test_request_lists.py tests/test_draft_request.py tests/test_draft_discovery.py tests/test_2b_delivery_repeat.py tests/test_richer_1c.py > $W/out/focused.log 2>&1 || { tail -30 $W/out/focused.log; exit 1; }
'''
allowed = (
    "^storygame/runtime/draft_request\\.py$|^storygame/runtime/draft_screenplay\\.py$"
    "|^tests/test_not_yet_known\\.py$|^tests/test_draft_request\\.py$|^tests/test_draft_discovery\\.py$"
    "|^tests/test_2b_delivery_repeat\\.py$|^tests/test_request_lists\\.py$|^tests/shard_durations\\.json$"
    "|^data/stories/continuity-initiative/entry/"
    "|^\\.plans/new-game-plan/step4-run/dry/(payloads\\.jsonl|summary\\.json|dry-run\\.md)$"
    "|^\\.plans/new-game-plan/step4-run/dry/m6/|^\\.plans/new-game-plan/step4-run/dry/m7/"
    "|^\\.plans/new-game-plan/step4-run/frozen-sha256\\.json$|^tests/golden/"
)
m = manifest("sft24", SPEC, CHECK, allowed, "A shared line is listed once; the discovery sentence is sent only with a listed opportunity; the four stale tests are fixed; frozen requests change only as allowed.", names, 3600, 8)
task = m["tasks"][0]
task["check"] = task["check"].replace("-le 1100 ] || { echo \"check took $((end-start)) s, budget 1100 s\"", "-le 3000 ] || { echo \"check took $((end-start)) s, budget 3000 s\"")
assert "budget 3000 s" in task["check"]
task["check_timeout_s"] = 3300
write("sft24", m)
