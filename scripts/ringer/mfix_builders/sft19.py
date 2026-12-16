import hashlib

from common import *

# SFT19 (owner, 2026-12-15): the first adopted-form 1C paid run (m7-sfp) granted C5 in 3 of 6 lines against 6 of 6
# for today's request. Reading the real requests showed why: the engine prints the player's holding lines
# ("- Kristin has handwritten number sequence.") AFTER the NOT KNOWN YET list, so the model read them as part of
# that list. The same wire order applied to the earlier B2/B3 forms (ALREADY SHOWN was followed by those lines).
# Fix: the lists come last in the scene block. m7-sfp stays as recorded (a proof record is never rebuilt); a new proof
# m7-sfq repeats it on the fixed wire.
REPO_RUN = REPO + "/.plans/new-game-plan/step4-run"
APPROVAL_TEXT = ("Owner approval for the 1C adopted-form check (2026-12-15): proof m7-sfq (the adopted request form with "
                 "NOT KNOWN YET, holding lines before the lists, all nine 1C cases, 6 samples each, 54 lines, cap 130 "
                 "requests / $0.13). The owner approved whatever budget is needed (2026-12-15).")

CASES_P = open(f"{REPO_RUN}/cases-m7-sfp.json", encoding="utf-8").read()
assert CASES_P.count("sfp") == 19
CASES_Q = CASES_P.replace("sfp", "sfq")
SHA_Q = hashlib.sha256(CASES_Q.encode()).hexdigest()

SPEC = r'''TASK SFT19 (wire order of the request lists, and a repeat proof; free, no model or network call, NO approval file, no paid run). Only this one Ringer run is going; use `-n 0` for targeted runs.

PROBLEM. In `storygame/runtime/draft_wire.py` the SCENE block of the user text is written in this order: Place, outline lines, `- Just shown:`, the STANDING FACTS block, the `- Known:` lines, the ALREADY SHOWN block, the NOT KNOWN YET block, then the holding lines (`- <holder> has <thing>.`, one per `scene["custody"]` entry) and the `- Remembered:` line. A model reading it sees the holding lines as the last entries of NOT KNOWN YET ("- Kristin has handwritten number sequence." under NOT KNOWN YET), which tells it the things the player holds are unknown. That measurably broke a paid 1C test.

PART 1, the fix. Render the two list blocks `ALREADY SHOWN:` and `NOT KNOWN YET:` AFTER the holding lines and the `- Remembered:` line, so the scene block ends with the lists (and nothing else follows them before the blank line and `THINGS:`). New order: Place, outline lines, `- Just shown:`, STANDING FACTS block, `- Known:` lines, holding lines, `- Remembered:` line, ALREADY SHOWN block, NOT KNOWN YET block. A request with neither list is unchanged. Nothing else about the wire changes (the lists' own text, their validation, the briefing lines).
Old tests that pin the old order (look in tests/test_request_lists.py `test_lists_render_in_place_and_validate`, tests/test_draft_wire.py, tests/test_not_yet_known.py and any other test that asserts the position of a list against the holding lines) change to the new order: you may edit them; say which. New tests, exact names, in tests/test_request_lists.py: test_lists_come_after_the_holding_lines (a request with custody, ALREADY SHOWN and NOT KNOWN YET: every holding line is before both list headers, the last line before the blank line is a list entry), test_holding_lines_and_remembered_line_stay_before_the_lists_without_a_not_known_yet_list (only ALREADY SHOWN present), test_a_request_without_lists_is_unchanged (the scene block is as before: holding lines last). Each under 10 s.

PART 2, re-freeze (free): `.venv/bin/python -m storygame.runtime.sync_derived` (the write command, no flag) rebuilds the frozen requests (gate S, m6, m7) and their hashes; run it. Every changed frozen row must differ from its old row ONLY by the position of the two lists (same lines, moved). Leave every pinned proof record alone (`dry/m7-sf*`, `dry/m7-1c*`, `dry/m6/..` records other than the three rebuilt ones): sync_derived never rebuilds them.

PART 3, a repeat proof m7-sfq. m7-sfp (the first adopted-form 1C run, 54 frozen requests, its ledger and lines already recorded) is NOT touched. Add the same test as a new proof:
- Write .plans/new-game-plan/step4-run/cases-m7-sfq.json BYTE FOR BYTE from Python (`open(path, "w", encoding="utf-8").write(TEXT)`, the exact text between the markers; it is cases-m7-sfp.json with every `sfp` replaced by `sfq`, so the proof is "m7-sfq" and the case ids are M7-sfq-<case>), sha256 ''' + SHA_Q + r''':
<<<CASES_Q
''' + CASES_Q + r'''CASES_Q>>>
- Build its frozen requests AFTER part 1 (one command, nothing after it): `.venv/bin/python -m storygame.runtime.step4_cues dry-run --cases .plans/new-game-plan/step4-run/cases-m7-sfq.json --out .plans/new-game-plan/step4-run/dry/m7-sfq`. summary.json must say "lines": 54, "missing_line": [], "setup_failures": [].
- Pin it exactly as m7-sfp is pinned: append `.plans/new-game-plan/step4-run/dry/m7-sfq/payloads.jsonl` to the END of PROOF_RECORDS in storygame/runtime/sync_derived.py, add its sha256 to .plans/new-game-plan/step4-run/frozen-sha256.json (run sync_derived FIRST, then add this entry; the file is written with `json.dumps(value, indent=2, sort_keys=True) + "\n"`; no other entry may change other than the three rebuilt ones), and add it to the end of the expected tuple of tests/test_sync_derived.py::test_every_proof_record_is_pinned_in_frozen_sha256. `sync_derived --check` must end clean.
- The paid-run driver scripts/step4_1c_trial_run.py runs this proof instead of m7-sfp: change the proof to "m7-sfq" everywhere in it (constants CAP_GROUPS and the proof variable, the default proofs of `trial_remaining`, the module docstring). The docstring approval line (the owner's text, quoted; do not create the approval file) is now exactly: "''' + APPROVAL_TEXT + r'''". Update tests/test_adopted_trial_driver.py to the new proof (cases-m7-sfq.json, dry/m7-sfq, M7-sfq ids, approval text, ledger names `ledger-m7-sfq.jsonl`) and tests/test_adopted_trial_score.py or tests/test_cue_line_rule.py if they name m7-sfp as the proof under test. Nothing else about the driver changes.

Do NOT edit: data/stories, docs, scripts/ringer, .plans/new-game-plan/step4-run/live, cases-m7-sfp.json, dry/m7-sfp, or any other pinned proof record.
'''
names = ["test_lists_come_after_the_holding_lines",
         "test_holding_lines_and_remembered_line_stay_before_the_lists_without_a_not_known_yet_list",
         "test_a_request_without_lists_is_unchanged"]
CHECK = r'''bad=$(git status --porcelain --untracked-files=all -- data docs scripts/ringer .plans/new-game-plan/step4-run/live .plans/new-game-plan/step4-run/cases-m7-sfp.json .plans/new-game-plan/step4-run/dry/m7-sfp || true)
[ -z "$bad" ] || { echo "no story, doc, ringer, live-run or m7-sfp file may change: $bad"; exit 1; }
approvals=$(git status --porcelain --untracked-files=all | awk '{print $NF}' | grep -i approval || true)
[ -z "$approvals" ] || { echo "no approval file may be created: $approvals"; exit 1; }
echo "''' + SHA_Q + r'''  .plans/new-game-plan/step4-run/cases-m7-sfq.json" > $W/out/cases.sha
sha256sum -c $W/out/cases.sha || { echo "cases-m7-sfq.json must be written byte for byte as given"; exit 1; }
for p in m7-sfa m7-sfb m7-sfc m7-sfd m7-sfg m7-sfh m7-sfi m7-sfj m7-sfk m7-sfl m7-sfm m7-sfn m7-sfo m7-sfp m7-1c m7-1cb m7-1cc m7-1cd m7-lighthouse m7-nudge m6-cuemove; do git diff --quiet HEAD -- $R/dry/$p || { echo "proof record $p changed"; exit 1; }; done
''' + DRY_FROZEN + r'''$PY -m storygame.runtime.step4_cues dry-run --cases $R/cases-m7-sfq.json --out $W/out/sfq > $W/out/sfq.log 2>&1 || { tail -20 $W/out/sfq.log; exit 1; }
cmp $W/out/sfq/payloads.jsonl $R/dry/m7-sfq/payloads.jsonl || { echo "committed m7-sfq requests differ from a rebuild"; exit 1; }
# the lists must come last in the scene block, after every holding line, in every frozen request
$PY - <<'EOF'
import json
R = ".plans/new-game-plan/step4-run/"
files = [R + "dry/payloads.jsonl", R + "dry/m6/payloads.jsonl", R + "dry/m7/payloads.jsonl", R + "dry/m7-sfq/payloads.jsonl"]
checked = lists_seen = 0
for path in files:
    for line in open(path, encoding="utf-8"):
        if not line.strip():
            continue
        row = json.loads(line)
        user = row["user"]
        scene_block = user.split("SCENE:", 1)[1].split("\n\nTHINGS:", 1)[0].split("\n")
        headers = [i for i, text in enumerate(scene_block) if text in ("ALREADY SHOWN:", "NOT KNOWN YET:")]
        for custody in row["payload"]["scene"]["custody"]:
            wanted = f"- {custody['holder']} has {custody['thing']}."
            assert wanted in scene_block, (path, row.get("case"), wanted)
            if headers:
                assert scene_block.index(wanted) < min(headers), (path, row.get("case"), wanted, "holding line after a list")
        if headers:
            lists_seen += 1
            for i, text in enumerate(scene_block):
                if i > min(headers) and text.startswith(("- Known:", "- Remembered:", "- Just shown:", "- Place:")):
                    raise AssertionError((path, row.get("case"), "non-list line after a list", text[:60]))
        checked += 1
assert checked > 200 and lists_seen > 40, (checked, lists_seen)
print(f"lists come last in {lists_seen} of {checked} requests")
EOF
rows=$(wc -l < $R/dry/m7-sfq/payloads.jsonl)
[ "$rows" -eq 54 ] || { echo "m7-sfq must hold 54 requests, has $rows"; exit 1; }
timeout 600 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { tail -20 $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
grep -q "m7-sfq" scripts/step4_1c_trial_run.py || { echo "the driver must run m7-sfq"; exit 1; }
if grep -q "m7-sfp" scripts/step4_1c_trial_run.py; then echo "the driver must not name m7-sfp any more"; exit 1; fi
'''
allowed = ("^storygame/runtime/draft_wire\\.py$|^storygame/runtime/sync_derived\\.py$|^scripts/step4_1c_trial_run\\.py$"
           "|^tests/test_request_lists\\.py$|^tests/test_draft_wire\\.py$|^tests/test_not_yet_known\\.py$"
           "|^tests/test_adopted_trial_driver\\.py$|^tests/test_adopted_trial_score\\.py$|^tests/test_cue_line_rule\\.py$"
           "|^tests/test_sync_derived\\.py$|^tests/test_draft_request\\.py$|^tests/shard_durations\\.json$"
           "|^tests/golden/|^data/stories/continuity-initiative/entry/|^tests/test_package_view_scope\\.py$"
           "|^\\.plans/new-game-plan/step4-run/cases-m7-sfq\\.json$"
           "|^\\.plans/new-game-plan/step4-run/dry/(payloads\\.jsonl|summary\\.json|dry-run\\.md)$"
           "|^\\.plans/new-game-plan/step4-run/dry/m6/|^\\.plans/new-game-plan/step4-run/dry/m7/"
           "|^\\.plans/new-game-plan/step4-run/dry/m7-sfq/(payloads\\.jsonl|summary\\.json)$"
           "|^\\.plans/new-game-plan/step4-run/frozen-sha256\\.json$|^\\.plans/qualification/")
m = manifest("sft19", SPEC, CHECK, allowed, "The scene block ends with ALREADY SHOWN and NOT KNOWN YET, after the holding lines, in every request; the three rebuilt frozen files are rebuilt and re-pinned; m7-sfp is untouched; m7-sfq (54 requests) is frozen and pinned; the driver runs m7-sfq.", names, 3600, 8)
task = m["tasks"][0]
task["check"] = task["check"].replace("-le 1100 ] || { echo \"check took $((end-start)) s, budget 1100 s\"", "-le 3000 ] || { echo \"check took $((end-start)) s, budget 3000 s\"")
assert "budget 3000 s" in task["check"]
task["check_timeout_s"] = 3300
write("sft19", m)
