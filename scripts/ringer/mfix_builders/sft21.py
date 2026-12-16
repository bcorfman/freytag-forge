import hashlib

from common import *

# SFT21 (owner, 2026-12-15): the m7-sfq run (the adopted form on 1C, lists last) matched the earlier B3 run in every
# case except C2 ("Call to the hooded woman."): the model asked for the listed "calls out to the hooded woman"
# opportunity in 3 of 6 lines, against 6 of 6 in every earlier arm. The third NOT KNOWN YET briefing line says an
# opportunity "can still let you reveal it. Then follow the opportunity." Reworded so it speaks of the discovery field.
REPO_RUN = REPO + "/.plans/new-game-plan/step4-run"
OLD_LINE = "An opportunity below can still let you reveal it. Then follow the opportunity."
NEW_LINE = "A listed opportunity can still reveal it. When the command fits one, put its handle in the discovery field."
APPROVAL_TEXT = ("Owner approval for the 1C adopted-form check (2026-12-15): proof m7-sfr (the adopted request form with "
                 "NOT KNOWN YET, the discovery-field wording, all nine 1C cases, 6 samples each, 54 lines, cap 130 "
                 "requests / $0.13). The owner approved whatever budget is needed (2026-12-15).")
CASES_Q = open(f"{REPO_RUN}/cases-m7-sfq.json", encoding="utf-8").read()
assert CASES_Q.count("sfq") == 19
CASES_R = CASES_Q.replace("sfq", "sfr")
SHA_R = hashlib.sha256(CASES_R.encode()).hexdigest()

SPEC = r'''TASK SFT21 (one briefing line reworded; a repeat proof m7-sfr; the paid-run driver takes the proof as an argument; free, no model or network call, NO approval file, no paid run). Only this one Ringer run is going; use `-n 0` for targeted runs.

PART 1, the line. In `storygame/runtime/draft_screenplay.py` the NOT KNOWN YET briefing (BRIEFING_LINES["not_known_yet"]) ends with the line
  "''' + OLD_LINE + r'''"
Replace exactly that line (the other two lines stay) with
  "''' + NEW_LINE + r'''"
Update every test that pins the old line (tests/test_not_yet_known.py has it) to the new one; you may edit those assertions. Then re-freeze: `.venv/bin/python -m storygame.runtime.sync_derived` (write command, no flag) rebuilds the frozen requests (gate S, m6, m7) and their hashes. Every changed frozen row must differ from its old row ONLY by that one system line (rows without a NOT KNOWN YET list are unchanged). Pinned proof records (`dry/m7-sf*`, `dry/m7-1c*`, ...) are never rebuilt and must stay byte-identical.

PART 2, a repeat proof m7-sfr (m7-sfq stays exactly as recorded).
- Write .plans/new-game-plan/step4-run/cases-m7-sfr.json BYTE FOR BYTE from Python (`open(path, "w", encoding="utf-8").write(TEXT)`, the exact text between the markers; it is cases-m7-sfq.json with every `sfq` replaced by `sfr`), sha256 ''' + SHA_R + r''':
<<<CASES_R
''' + CASES_R + r'''CASES_R>>>
- Build its frozen requests AFTER part 1: `.venv/bin/python -m storygame.runtime.step4_cues dry-run --cases .plans/new-game-plan/step4-run/cases-m7-sfr.json --out .plans/new-game-plan/step4-run/dry/m7-sfr` ("lines": 54, "missing_line": [], "setup_failures": []). Pin it as m7-sfq is pinned: append `.plans/new-game-plan/step4-run/dry/m7-sfr/payloads.jsonl` to the END of PROOF_RECORDS (storygame/runtime/sync_derived.py), add its sha256 to frozen-sha256.json (run sync_derived FIRST, then add this entry; `json.dumps(value, indent=2, sort_keys=True) + "\n"`), and add it to the end of the expected tuple in tests/test_sync_derived.py::test_every_proof_record_is_pinned_in_frozen_sha256. `sync_derived --check` must end clean.

PART 3, the driver takes the proof. In scripts/step4_1c_trial_run.py replace `--arm` (choices only "p") by a required `--proof` argument: its value must match the regular expression `^m7-sf[a-z]$` and `cases-<proof>.json` must exist under .plans/new-game-plan/step4-run, otherwise RefusedToStart(f"unknown proof: {proof}") (exit code 2, as every refusal). Everything keyed by the proof (the approval check, the cap ledger in `trial_remaining`, cases, frozen payloads, hash) uses it; the default cap per proof stays 130 requests / $0.13; make the proofs argument of `trial_remaining` required. Docstring: owner commands `--proof m7-sfr --smoke`, `--proof m7-sfr --resume --groups C5`, `--proof m7-sfr --resume`, and the approval file text (do not create it): "''' + APPROVAL_TEXT + r'''". Update tests/test_adopted_trial_driver.py to the new interface: every old `--arm p` becomes `--proof m7-sfq` or `--proof m7-sfr` as the test needs; add tests, exact names, in tests/test_adopted_trial_driver.py: test_an_unknown_proof_is_refused (`--proof m7-sfz`, no cases file: exit code 2, message "unknown proof: m7-sfz"), test_a_proof_name_that_is_not_a_trial_proof_is_refused (`--proof m6`, `--proof m7-sf`, `--proof ../m7-sfq`: each refused), test_the_default_cap_is_per_proof (a ledger of another proof does not count against m7-sfr). Each under 10 s. Mutation gate: zero survivors on the changed lines.

Do NOT edit: data/stories, docs, scripts/ringer, .plans/new-game-plan/step4-run/live, cases-m7-sfq.json, dry/m7-sfq, or any other pinned proof record.
'''
names = ["test_an_unknown_proof_is_refused", "test_a_proof_name_that_is_not_a_trial_proof_is_refused",
         "test_the_default_cap_is_per_proof"]
CHECK = r'''bad=$(git status --porcelain --untracked-files=all -- data docs scripts/ringer .plans/new-game-plan/step4-run/live .plans/new-game-plan/step4-run/cases-m7-sfq.json .plans/new-game-plan/step4-run/dry/m7-sfq || true)
[ -z "$bad" ] || { echo "no story, doc, ringer, live-run or m7-sfq file may change: $bad"; exit 1; }
approvals=$(git status --porcelain --untracked-files=all | awk '{print $NF}' | grep -i approval || true)
[ -z "$approvals" ] || { echo "no approval file may be created: $approvals"; exit 1; }
echo "''' + SHA_R + r'''  .plans/new-game-plan/step4-run/cases-m7-sfr.json" > $W/out/cases.sha
sha256sum -c $W/out/cases.sha || { echo "cases-m7-sfr.json must be written byte for byte as given"; exit 1; }
for p in m7-sfa m7-sfb m7-sfc m7-sfd m7-sfg m7-sfh m7-sfi m7-sfj m7-sfk m7-sfl m7-sfm m7-sfn m7-sfo m7-sfp m7-sfq m7-1c m7-1cb m7-1cc m7-1cd m7-lighthouse m7-nudge m6-cuemove; do git diff --quiet HEAD -- $R/dry/$p || { echo "proof record $p changed"; exit 1; }; done
grep -q "''' + NEW_LINE + r'''" storygame/runtime/draft_screenplay.py || { echo "the new briefing line is missing"; exit 1; }
if grep -q "Then follow the opportunity" storygame/runtime/draft_screenplay.py; then echo "the old briefing line must be gone"; exit 1; fi
''' + DRY_FROZEN + r'''$PY -m storygame.runtime.step4_cues dry-run --cases $R/cases-m7-sfr.json --out $W/out/sfr > $W/out/sfr.log 2>&1 || { tail -20 $W/out/sfr.log; exit 1; }
cmp $W/out/sfr/payloads.jsonl $R/dry/m7-sfr/payloads.jsonl || { echo "committed m7-sfr requests differ from a rebuild"; exit 1; }
git show HEAD:$R/dry/payloads.jsonl > $W/out/old-gs.jsonl
git show HEAD:$R/dry/m6/payloads.jsonl > $W/out/old-m6.jsonl
git show HEAD:$R/dry/m7/payloads.jsonl > $W/out/old-m7.jsonl
W="$W" $PY - <<'PYEOF'
import json, os
W = os.environ["W"]
R = ".plans/new-game-plan/step4-run/dry/"
OLD = "''' + OLD_LINE + r'''"
NEW = "''' + NEW_LINE + r'''"
changed = 0
for old_name, new_path in (("old-gs.jsonl", R + "payloads.jsonl"), ("old-m6.jsonl", R + "m6/payloads.jsonl"), ("old-m7.jsonl", R + "m7/payloads.jsonl")):
    old_rows = [json.loads(x) for x in open(f"{W}/out/{old_name}", encoding="utf-8") if x.strip()]
    new_rows = [json.loads(x) for x in open(new_path, encoding="utf-8") if x.strip()]
    assert len(old_rows) == len(new_rows), new_path
    for old, new in zip(old_rows, new_rows):
        if old == new:
            continue
        changed += 1
        assert old["user"] == new["user"], ("only the system line may change", new_path, new.get("case"))
        assert old["system"].replace(OLD, NEW) == new["system"], ("only the one line may change", new_path, new.get("case"))
        assert OLD in old["system"] and NEW in new["system"]
assert changed > 0
print(f"{changed} frozen rows changed by only the one briefing line")
PYEOF
timeout 600 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { tail -20 $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
if grep -q -e "--arm" scripts/step4_1c_trial_run.py; then echo "--arm must be gone from the driver"; exit 1; fi
'''
allowed = ("^storygame/runtime/draft_screenplay\\.py$|^storygame/runtime/sync_derived\\.py$|^scripts/step4_1c_trial_run\\.py$"
           "|^tests/test_not_yet_known\\.py$|^tests/test_request_lists\\.py$|^tests/test_draft_wire\\.py$"
           "|^tests/test_adopted_trial_driver\\.py$|^tests/test_adopted_trial_score\\.py$|^tests/test_cue_line_rule\\.py$"
           "|^tests/test_sync_derived\\.py$|^tests/test_draft_request\\.py$|^tests/shard_durations\\.json$"
           "|^tests/golden/|^data/stories/continuity-initiative/entry/|^tests/test_package_view_scope\\.py$"
           "|^\\.plans/new-game-plan/step4-run/cases-m7-sfr\\.json$"
           "|^\\.plans/new-game-plan/step4-run/dry/(payloads\\.jsonl|summary\\.json|dry-run\\.md)$"
           "|^\\.plans/new-game-plan/step4-run/dry/m6/|^\\.plans/new-game-plan/step4-run/dry/m7/"
           "|^\\.plans/new-game-plan/step4-run/dry/m7-sfr/(payloads\\.jsonl|summary\\.json)$"
           "|^\\.plans/new-game-plan/step4-run/frozen-sha256\\.json$|^\\.plans/qualification/")
m = manifest("sft21", SPEC, CHECK, allowed, "The third NOT KNOWN YET line speaks of the discovery field; frozen rows differ only by that line; m7-sfr (54 requests) is frozen and pinned; the driver takes --proof.", names, 3600, 8)
task = m["tasks"][0]
task["check"] = task["check"].replace("-le 1100 ] || { echo \"check took $((end-start)) s, budget 1100 s\"", "-le 3000 ] || { echo \"check took $((end-start)) s, budget 3000 s\"")
assert "budget 3000 s" in task["check"]
task["check_timeout_s"] = 3300
write("sft21", m)
