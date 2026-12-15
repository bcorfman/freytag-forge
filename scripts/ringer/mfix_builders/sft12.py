import hashlib

from common import *

# SFT12 (adjust round, owner-delegated): arm B3 (proof m7-sfm) = B2 with the NOT KNOWN YET list and its three
# briefing lines omitted, on all nine 1C cases (sfh's order, C6 first), 6 samples. Diagnostic m7-sfk showed the list
# costs the clue check (C5: B2 1/6, without the list 6/6) and protects nothing the leak guard does not (leak 0 in
# every arm). No runtime code change: the omit machinery exists (SFT3). A2 (m7-sfg) stays the baseline.
APPROVAL_TEXT = ("Owner approval for the 1C adjust round (2026-12-15): proof m7-sfm (arm B3 = B2 without the NOT KNOWN "
                 "YET list, all nine 1C cases, 6 samples each, 54 lines, cap 130 requests / $0.13), inside the shared "
                 "ceiling of 813 requests / $0.96 across every m7-sf proof.")
REPO_RUN = REPO + "/.plans/new-game-plan/step4-run"


def cases_json():
    data = json.load(open(f"{REPO_RUN}/cases-m7-sfh.json", encoding="utf-8"))
    groups = []
    for source in data["groups"]:
        case = source["id"].rsplit("-", 1)[1]
        group = dict(source)
        group["id"] = f"M7-sfm-{case}"
        group["commands"] = [{"id": f"M7-sfm-{case}-command", "text": source["commands"][0]["text"]}]
        group["omit"] = ["not_known_yet"]
        groups.append(group)
    return json.dumps({"version": 1, "proof": "m7-sfm", "groups": groups}, indent=1, ensure_ascii=False) + "\n"


CASES_M = cases_json()
SHA_M = hashlib.sha256(CASES_M.encode()).hexdigest()
GATE_CMD = (".venv/bin/python scripts/mutation_gate.py --base HEAD --paths scripts/step4_1c_trial_run.py "
            "storygame/runtime/sync_derived.py --tests tests/test_screenplay_trial_b3.py tests/test_screenplay_trial_sweep.py "
            "tests/test_screenplay_trial_briefing.py tests/test_sync_derived.py --max-mutants 400 --jobs 8 "
            "--exempt scripts/mutation_exemptions/sft12.json")
FILES = ["scripts/step4_1c_trial_run.py", "storygame/runtime/sync_derived.py"]

SPEC = r'''TASK SFT12 (1C adjust round: arm B3; free, no model or network call, NO approval file, no paid run). Only this one Ringer run is going; `-n 0` for targeted runs. No change to storygame/runtime/draft_*.py or step4_cues.py: the "omit" cases field already exists.

PART 1, the cases. Write .plans/new-game-plan/step4-run/cases-m7-sfm.json BYTE FOR BYTE from Python (`open(path, "w", encoding="utf-8").write(TEXT)`, the exact text between the markers, which ends with one newline), sha256 ''' + SHA_M + r''':
<<<CASES_M
''' + CASES_M + r'''CASES_M>>>
Build the frozen first requests (one command, on its own line, nothing after it):
.venv/bin/python -m storygame.runtime.step4_cues dry-run --cases .plans/new-game-plan/step4-run/cases-m7-sfm.json --out .plans/new-game-plan/step4-run/dry/m7-sfm
summary.json: "lines": 54, "missing_line": [], "setup_failures": []. Pin the payload file as m7-sfk and m7-sfl were pinned: append it to the END of PROOF_RECORDS (storygame/runtime/sync_derived.py), add its sha256 to frozen-sha256.json (`json.dumps(value, indent=2, sort_keys=True) + "\n"`, no other entry changes) and to the expected tuple of tests/test_sync_derived.py::test_every_proof_record_is_pinned_in_frozen_sha256. `sync_derived --check` must be clean.

PART 2, the driver (scripts/step4_1c_trial_run.py): `--arm` also accepts "m"; CAP_GROUPS["m"] = ("m7-sfm",); CAP_DEFAULTS["m"] = (130, 0.13); "m7-sfm" appended to the END of TRIAL_PROOFS (the shared 813 / $0.96 ceiling counts it). Docstring: the B3 commands `--arm m --smoke`, `--arm m --resume --groups C6`, `--arm m --resume`; the approval file must contain this line (do not create it): "''' + APPROVAL_TEXT + r'''"

EXACT NEW TESTS (names exact) in a NEW file tests/test_screenplay_trial_b3.py; add its row to tests/shard_durations.json with its measured seconds. Write them FIRST and see each fail on its assertion; then run the gate; every assertion exact so every mutant dies on the first run.
- test_b3_requests_are_b2_minus_not_known_yet: the cases file has the sha256 above; its group ids end, in order, with C6, C1, C2, C3, C4, C5, C7, C8, C9 and each has "omit": ["not_known_yet"]; dry/m7-sfm/payloads.jsonl has 54 rows; for each row and the dry/m7-sfh row of the same case suffix and sample: system lines == sfh's minus exactly the three lines of BRIEFING_LINES["not_known_yet"]; user lines == sfh's with the "NOT KNOWN YET:" line and the next len(sfh payload["not_known_yet"]) lines removed (count them; the custody lines that follow also start with "- ", so do not scan); payload has no "not_known_yet" key and its "standing_facts" and "already_shown" equal sfh's; the payload path is in sync_derived.PROOF_RECORDS and its frozen-sha256 entry matches.
- test_driver_arm_m: with run_cue_proof and live_transport faked as in tests/test_screenplay_trial_sweep.py, an approval file holding the approval text above, and ledger-m7-sfm.jsonl of 10 rows at estimated_usd 0.001: `--arm m` gives proof "m7-sfm", cases_path ending "cases-m7-sfm.json", max_requests == 120 and max_usd == pytest.approx(0.12); `--arm m --smoke` gives line_limit == 1; `--arm m --resume --groups C6` gives groups == ["C6"] and resume True; with ledger-m7-sfg.jsonl of 803 rows at 0.001 as well, `--arm m` exits 2 printing exactly "trial cap reached" (813 - 813 left); "m7-sfm" is the last item of TRIAL_PROOFS.

THE GATE (one command line; mutates every line you change against HEAD):
''' + GATE_CMD + r'''
Create scripts/mutation_exemptions/sft12.json as `[]`. Zero survivors; an entry is allowed only for a launcher-guard line (`__name__ == "__main__"` or `raise SystemExit(main())`), keyed by file and text. ERRORs "pytest exited 3" on an `if __name__ == "__main__":` line are allowed; no other ERROR.
OLD TESTS you may change: tests/test_sync_derived.py's tuple, and a driver test that pins TRIAL_PROOFS or the arm list (name each).
Edit only: storygame/runtime/sync_derived.py, scripts/step4_1c_trial_run.py, tests/test_screenplay_trial_b3.py (new), tests/shard_durations.json, tests/test_sync_derived.py, tests/test_screenplay_trial_sweep.py and tests/test_screenplay_trial_briefing.py (pinned arms only), scripts/mutation_exemptions/sft12.json (new), .plans/new-game-plan/step4-run/cases-m7-sfm.json (new, byte for byte), .plans/new-game-plan/step4-run/dry/m7-sfm/ (payloads.jsonl, summary.json) and .plans/new-game-plan/step4-run/frozen-sha256.json (one new entry only).
''' + "\n" + impact(FILES, ["TRIAL_PROOFS", "CAP_GROUPS", "PROOF_RECORDS"])
names = ["test_b3_requests_are_b2_minus_not_known_yet", "test_driver_arm_m"]
CHECK = r'''bad=$(git status --porcelain -- data tests/golden docs storygame/runtime/draft_request.py storygame/runtime/draft_screenplay.py storygame/runtime/step4_cues.py .plans/new-game-plan/step4-run/live || true)
[ -z "$bad" ] || { echo "no story, doc, request, harness or live-run file may change: $bad"; exit 1; }
approvals=$(git status --porcelain --untracked-files=all | awk '{print $NF}' | grep -i approval || true)
[ -z "$approvals" ] || { echo "no approval file may be created: $approvals"; exit 1; }
grep -q '"tests/test_screenplay_trial_b3.py"' tests/shard_durations.json || { echo "the new test file needs its shard_durations row"; exit 1; }
echo "''' + SHA_M + r'''  .plans/new-game-plan/step4-run/cases-m7-sfm.json" > $W/out/cases.sha
sha256sum -c $W/out/cases.sha || { echo "the cases file must be written byte for byte as given"; exit 1; }
for p in m7-sfa m7-sfb m7-sfc m7-sfd m7-sfg m7-sfh m7-sfi m7-sfj m7-sfk m7-sfl m7-1c m7-1cb m7-1cc m7-1cd m7-lighthouse m7-nudge m6-cuemove; do git diff --quiet HEAD -- $R/dry/$p || { echo "proof record $p changed"; exit 1; }; done
''' + DRY_SAME + r'''$PY -m storygame.runtime.step4_cues dry-run --cases $R/cases-m7-sfm.json --out $W/out/sfm > $W/out/sfm.log 2>&1 || { tail -20 $W/out/sfm.log; exit 1; }
cmp $W/out/sfm/payloads.jsonl $R/dry/m7-sfm/payloads.jsonl || { echo "committed m7-sfm requests differ from a rebuild"; exit 1; }
$PY - <<'EOF'
import hashlib
import json
from pathlib import Path

R = Path(".plans/new-game-plan/step4-run")
NK_BRIEF = ["NOT KNOWN YET is what nobody here knows yet. Do not say it.", "Do not let any character guess it.", "If the player asks, the answer stays unclear."]


def rows(proof):
    return [json.loads(x) for x in (R / f"dry/{proof}/payloads.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]


h = {(r["case"].rsplit("-", 1)[1], r["sample"]): r for r in rows("m7-sfh")}
got = rows("m7-sfm")
assert len(got) == 54, len(got)
for row in got:
    ref = h[(row["case"].rsplit("-", 1)[1], row["sample"])]
    user = ref["user"].split("\n")
    start = user.index("NOT KNOWN YET:")
    items = len(ref["payload"]["not_known_yet"])
    assert user[start + 1] == "- " + ref["payload"]["not_known_yet"][0]
    assert row["user"].split("\n") == user[:start] + user[start + 1 + items:], (row["case"], row["sample"])
    assert row["system"].split("\n") == [line for line in ref["system"].split("\n") if line not in NK_BRIEF], (row["case"], row["sample"])
    assert "not_known_yet" not in row["payload"]
path = ".plans/new-game-plan/step4-run/dry/m7-sfm/payloads.jsonl"
frozen = json.loads((R / "frozen-sha256.json").read_text(encoding="utf-8"))
assert frozen[path] == hashlib.sha256(Path(path).read_bytes()).hexdigest()
print("every B3 request is B2's minus the NOT KNOWN YET block and its three briefing lines")
EOF
timeout 400 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { cat $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 --durations=0 tests/test_screenplay_trial_b3.py > $W/out/durations.log 2>&1 || { tail -30 $W/out/durations.log; exit 1; }
slow=$(awk '/s call / { t=$1; sub(/s$/, "", t); if (t + 0 > 20) print }' $W/out/durations.log)
[ -z "$slow" ] || { echo "a new test takes over 20 s: $slow"; exit 1; }
test -f scripts/mutation_exemptions/sft12.json || { echo "scripts/mutation_exemptions/sft12.json is missing"; exit 1; }
$PY -c "import json; e = json.load(open('scripts/mutation_exemptions/sft12.json')); assert isinstance(e, list) and all(set(x) == {'file', 'text', 'reason'} and x['reason'].strip() and x['text'] in ('__name__ == \"__main__\"', 'raise SystemExit(main())') for x in e), e; print(len(e), 'launcher-only exemptions')"
set +e
timeout 1500 ''' + GATE_CMD.replace(".venv/bin/python", "$PY") + r''' > $W/out/sft12-gate.log 2>&1
gate_status=$?
set -e
grep -q "^baseline passed" $W/out/sft12-gate.log || { tail -20 $W/out/sft12-gate.log; echo "the gate baseline did not pass"; exit 1; }
if grep -q "^sampled " $W/out/sft12-gate.log; then grep "^sampled " $W/out/sft12-gate.log; echo "the gate sampled: it must cover every mutant"; exit 1; fi
if grep -E "^SURVIVED" $W/out/sft12-gate.log; then echo "every mutant of the changed lines must die"; exit 1; fi
$PY - $W/out/sft12-gate.log <<'EOF'
import re
import sys
from pathlib import Path

bad = []
for line in Path(sys.argv[1]).read_text().splitlines():
    match = re.match(r"ERROR (\S+):(\d+) ", line)
    if match is None:
        continue
    source = Path(match.group(1)).read_text().splitlines()[int(match.group(2)) - 1].strip()
    if source != 'if __name__ == "__main__":':
        bad.append(line)
assert not bad, f"errors outside the __main__ guard: {bad}"
print("only __main__-guard errors")
EOF
[ "$gate_status" -le 2 ] || { tail -20 $W/out/sft12-gate.log; echo "the gate crashed"; exit 1; }
grep -E "^mutation gate" $W/out/sft12-gate.log
'''
allowed = ("^storygame/runtime/sync_derived\\.py$|^scripts/step4_1c_trial_run\\.py$|^tests/test_screenplay_trial_b3\\.py$"
           "|^tests/shard_durations\\.json$|^tests/test_sync_derived\\.py$|^tests/test_screenplay_trial_sweep\\.py$"
           "|^tests/test_screenplay_trial_briefing\\.py$|^scripts/mutation_exemptions/sft12\\.json$"
           "|^\\.plans/new-game-plan/step4-run/cases-m7-sfm\\.json$|^\\.plans/new-game-plan/step4-run/dry/m7-sfm/(payloads\\.jsonl|summary\\.json)$"
           "|^\\.plans/new-game-plan/step4-run/frozen-sha256\\.json$")
m = manifest("sft12", SPEC, CHECK, allowed, "Arm B3 (m7-sfm) on all nine 1C cases has a byte-for-byte cases file and pinned requests equal to B2's minus the NOT KNOWN YET block and its three briefing lines; the driver runs it under 130 / $0.13 inside the shared ceiling; every mutant of the changed lines dies.", names, 5400, 16)
task = m["tasks"][0]
task["check"] = task["check"].replace("-le 1100 ] || { echo \"check took $((end-start)) s, budget 1100 s\"", "-le 2700 ] || { echo \"check took $((end-start)) s, budget 2700 s\"")
assert "budget 2700 s" in task["check"]
task["check_timeout_s"] = 3000
write("sft12", m)
print(APPROVAL_TEXT)
