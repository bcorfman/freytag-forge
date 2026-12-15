import hashlib

from common import *

# SFT13 (settle 1C rule 6 on more samples): B3 told the handoff in its own words in 12/12 lines against A2's 9/12
# (C1 6 vs 5, C3 6 vs 4; Fisher p about 0.2). Proofs m7-sfn (A2, today's request on the fixed rules) and m7-sfo (B3),
# cases C1 then C3, 8 NEW samples each (2 arms x 2 cases x 8 = 32 lines, about 51 requests at B3's 1.6 per line; 12
# samples would be about 77, over the 70 limit). Sample ids 1..8 are new because the proof ids are new; with the
# own-line rule the line index is len(prelude) + 1 for every sample, so the sample id changes nothing in the request:
# every sample's request equals sample 1's, and equals the matching sfg / sfm request.
APPROVAL_TEXT = ("Owner approval for the 1C handoff-telling check (2026-12-15): proofs m7-sfn (A2) and m7-sfo (B3), "
                 "cases C1 and C3, 8 samples each, 32 lines, cap 60 requests / $0.06 per proof, inside the shared "
                 "ceiling of 813 requests / $0.96 across every m7-sf proof.")
REPO_RUN = REPO + "/.plans/new-game-plan/step4-run"


def cases_json(arm, source):
    data = json.load(open(f"{REPO_RUN}/cases-m7-sf{source}.json", encoding="utf-8"))
    by_case = {g["id"].rsplit("-", 1)[1]: g for g in data["groups"]}
    groups = []
    for case in ("C1", "C3"):
        group = dict(by_case[case])
        group["id"] = f"M7-sf{arm}-{case}"
        group["samples"] = 8
        group["commands"] = [{"id": f"M7-sf{arm}-{case}-command", "text": by_case[case]["commands"][0]["text"]}]
        groups.append(group)
    return json.dumps({"version": 1, "proof": f"m7-sf{arm}", "groups": groups}, indent=1, ensure_ascii=False) + "\n"


CASES = {"n": cases_json("n", "g"), "o": cases_json("o", "m")}
SHA = {arm: hashlib.sha256(text.encode()).hexdigest() for arm, text in CASES.items()}
GATE_CMD = (".venv/bin/python scripts/mutation_gate.py --base HEAD --paths scripts/step4_1c_trial_run.py "
            "storygame/runtime/sync_derived.py --tests tests/test_screenplay_trial_n_o.py tests/test_screenplay_trial_b3.py "
            "tests/test_screenplay_trial_sweep.py tests/test_sync_derived.py --max-mutants 400 --jobs 8 "
            "--exempt scripts/mutation_exemptions/sft13.json")
FILES = ["scripts/step4_1c_trial_run.py", "storygame/runtime/sync_derived.py"]
blocks = "".join(f".plans/new-game-plan/step4-run/cases-m7-sf{a}.json, sha256 {SHA[a]}:\n<<<CASES_{a.upper()}\n"
                 + CASES[a] + f"CASES_{a.upper()}>>>\n" for a in "no")

SPEC = r'''TASK SFT13 (1C: settle the handoff-telling difference on more samples; free, no model or network call, NO approval file, no paid run). Only this one Ringer run is going; `-n 0` for targeted runs. No change to storygame/runtime/draft_*.py or step4_cues.py.

PART 1, the cases. Write these two files BYTE FOR BYTE from Python (`open(path, "w", encoding="utf-8").write(TEXT)`, the exact text between the markers, which ends with one newline):
''' + blocks + r'''m7-sfn is arm A2 (copied from cases-m7-sfg.json) and m7-sfo is arm B3 (copied from cases-m7-sfm.json), cases C1 then C3, 8 samples each. Under "line_rule": "own_line" the line index is len(prelude) + 1 for every sample, so all samples of a case send the same request.
Build the frozen first requests (each command on its own line, nothing after it):
.venv/bin/python -m storygame.runtime.step4_cues dry-run --cases .plans/new-game-plan/step4-run/cases-m7-sfn.json --out .plans/new-game-plan/step4-run/dry/m7-sfn
.venv/bin/python -m storygame.runtime.step4_cues dry-run --cases .plans/new-game-plan/step4-run/cases-m7-sfo.json --out .plans/new-game-plan/step4-run/dry/m7-sfo
Each summary: "lines": 16, "missing_line": [], "setup_failures": []. Pin both payload files as m7-sfm was pinned: append n then o to the END of PROOF_RECORDS (storygame/runtime/sync_derived.py), add their sha256 to frozen-sha256.json (`json.dumps(value, indent=2, sort_keys=True) + "\n"`, no other entry changes) and to the expected tuple of tests/test_sync_derived.py::test_every_proof_record_is_pinned_in_frozen_sha256. `sync_derived --check` must be clean.

PART 2, the driver (scripts/step4_1c_trial_run.py): `--arm` also accepts "n" and "o"; CAP_GROUPS["n"] = ("m7-sfn",) and CAP_GROUPS["o"] = ("m7-sfo",); CAP_DEFAULTS n and o -> (60, 0.06); "m7-sfn" and "m7-sfo" appended, in that order, to the END of TRIAL_PROOFS. Docstring: `--arm n --smoke`, `--arm o --smoke`, then `--arm n --resume`, `--arm o --resume`; the approval file must contain this line (do not create it): "''' + APPROVAL_TEXT + r'''"

EXACT NEW TESTS (names exact) in a NEW file tests/test_screenplay_trial_n_o.py; add its row to tests/shard_durations.json with its measured seconds. Write them FIRST and see each fail on its assertion; then run the gate; every assertion exact so every mutant dies on the first run.
- test_n_and_o_requests_equal_the_rerun_requests: both cases files have the sha256 above and groups C1 then C3 with "samples": 8; dry/m7-sfn and dry/m7-sfo have 16 rows each; every sfn row's "system" and "user" equal the dry/m7-sfg row of the same case suffix with sample 1, and every sfo row's equal the dry/m7-sfm row of the same case suffix with sample 1; both payload paths are in sync_derived.PROOF_RECORDS and their frozen-sha256 entries match.
- test_driver_arms_n_and_o: with run_cue_proof and live_transport faked as in tests/test_screenplay_trial_sweep.py, an approval file holding the approval text above, and ledger-m7-sfn.jsonl of 10 rows at estimated_usd 0.001: `--arm n` gives proof "m7-sfn", max_requests == 50 and max_usd == pytest.approx(0.05); `--arm o` gives proof "m7-sfo", max_requests == 60 and max_usd == pytest.approx(0.06) (its own group); `--arm o --smoke` gives line_limit == 1; with ledger-m7-sfg.jsonl of 803 rows at 0.001 as well, `--arm o` exits 2 printing exactly "trial cap reached"; TRIAL_PROOFS ends with ("m7-sfn", "m7-sfo").

THE GATE (one command line; mutates every line you change against HEAD):
''' + GATE_CMD + r'''
Create scripts/mutation_exemptions/sft13.json as `[]`. Zero survivors; an entry is allowed only for a launcher-guard line (`__name__ == "__main__"` or `raise SystemExit(main())`), keyed by file and text. ERRORs "pytest exited 3" on an `if __name__ == "__main__":` line are allowed; no other ERROR.
OLD TESTS you may change: tests/test_sync_derived.py's tuple, and a driver test that pins TRIAL_PROOFS or the arm list (name each).
Edit only: storygame/runtime/sync_derived.py, scripts/step4_1c_trial_run.py, tests/test_screenplay_trial_n_o.py (new), tests/shard_durations.json, tests/test_sync_derived.py, tests/test_screenplay_trial_b3.py and tests/test_screenplay_trial_sweep.py (pinned arms only), scripts/mutation_exemptions/sft13.json (new), the two cases files (new, byte for byte), .plans/new-game-plan/step4-run/dry/m7-sf{n,o}/ (payloads.jsonl, summary.json) and .plans/new-game-plan/step4-run/frozen-sha256.json (two new entries only).
''' + "\n" + impact(FILES, ["TRIAL_PROOFS", "CAP_GROUPS", "PROOF_RECORDS"])
names = ["test_n_and_o_requests_equal_the_rerun_requests", "test_driver_arms_n_and_o"]
sha_lines = "".join(f'echo "{SHA[a]}  .plans/new-game-plan/step4-run/cases-m7-sf{a}.json" >> $W/out/cases.sha\n' for a in "no")
CHECK = r'''bad=$(git status --porcelain -- data tests/golden docs storygame/runtime/draft_request.py storygame/runtime/draft_screenplay.py storygame/runtime/step4_cues.py .plans/new-game-plan/step4-run/live || true)
[ -z "$bad" ] || { echo "no story, doc, request, harness or live-run file may change: $bad"; exit 1; }
approvals=$(git status --porcelain --untracked-files=all | awk '{print $NF}' | grep -i approval || true)
[ -z "$approvals" ] || { echo "no approval file may be created: $approvals"; exit 1; }
grep -q '"tests/test_screenplay_trial_n_o.py"' tests/shard_durations.json || { echo "the new test file needs its shard_durations row"; exit 1; }
rm -f $W/out/cases.sha
''' + sha_lines + r'''sha256sum -c $W/out/cases.sha || { echo "the cases file must be written byte for byte as given"; exit 1; }
for p in m7-sfa m7-sfb m7-sfc m7-sfd m7-sfg m7-sfh m7-sfi m7-sfj m7-sfk m7-sfl m7-sfm m7-1c m7-1cb m7-1cc m7-1cd m7-lighthouse m7-nudge m6-cuemove; do git diff --quiet HEAD -- $R/dry/$p || { echo "proof record $p changed"; exit 1; }; done
''' + DRY_SAME + r'''for p in sfm sfn sfo; do $PY -m storygame.runtime.step4_cues dry-run --cases $R/cases-m7-$p.json --out $W/out/$p > $W/out/$p.log 2>&1 || { tail -20 $W/out/$p.log; exit 1; }; done
for p in sfm sfn sfo; do cmp $W/out/$p/payloads.jsonl $R/dry/m7-$p/payloads.jsonl || { echo "m7-$p requests differ from a rebuild"; exit 1; }; done
$PY - <<'EOF'
import hashlib
import json
from pathlib import Path

R = Path(".plans/new-game-plan/step4-run")


def rows(proof):
    return [json.loads(x) for x in (R / f"dry/{proof}/payloads.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]


frozen = json.loads((R / "frozen-sha256.json").read_text(encoding="utf-8"))
for new, old in (("m7-sfn", "m7-sfg"), ("m7-sfo", "m7-sfm")):
    ref = {r["case"].rsplit("-", 1)[1]: r for r in rows(old) if r["sample"] == 1}
    got = rows(new)
    assert len(got) == 16 and {r["case"].rsplit("-", 1)[1] for r in got} == {"C1", "C3"}, (new, len(got))
    for row in got:
        twin = ref[row["case"].rsplit("-", 1)[1]]
        assert (row["system"], row["user"]) == (twin["system"], twin["user"]), (new, row["case"], row["sample"])
    path = f".plans/new-game-plan/step4-run/dry/{new}/payloads.jsonl"
    assert frozen[path] == hashlib.sha256(Path(path).read_bytes()).hexdigest(), path
print("every n request equals the A2 rerun request and every o request equals the B3 request")
EOF
timeout 400 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { cat $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 --durations=0 tests/test_screenplay_trial_n_o.py > $W/out/durations.log 2>&1 || { tail -30 $W/out/durations.log; exit 1; }
slow=$(awk '/s call / { t=$1; sub(/s$/, "", t); if (t + 0 > 20) print }' $W/out/durations.log)
[ -z "$slow" ] || { echo "a new test takes over 20 s: $slow"; exit 1; }
test -f scripts/mutation_exemptions/sft13.json || { echo "scripts/mutation_exemptions/sft13.json is missing"; exit 1; }
$PY -c "import json; e = json.load(open('scripts/mutation_exemptions/sft13.json')); assert isinstance(e, list) and all(set(x) == {'file', 'text', 'reason'} and x['reason'].strip() and x['text'] in ('__name__ == \"__main__\"', 'raise SystemExit(main())') for x in e), e; print(len(e), 'launcher-only exemptions')"
set +e
timeout 1500 ''' + GATE_CMD.replace(".venv/bin/python", "$PY") + r''' > $W/out/sft13-gate.log 2>&1
gate_status=$?
set -e
grep -q "^baseline passed" $W/out/sft13-gate.log || { tail -20 $W/out/sft13-gate.log; echo "the gate baseline did not pass"; exit 1; }
if grep -q "^sampled " $W/out/sft13-gate.log; then grep "^sampled " $W/out/sft13-gate.log; echo "the gate sampled: it must cover every mutant"; exit 1; fi
if grep -E "^SURVIVED" $W/out/sft13-gate.log; then echo "every mutant of the changed lines must die"; exit 1; fi
$PY - $W/out/sft13-gate.log <<'EOF'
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
[ "$gate_status" -le 2 ] || { tail -20 $W/out/sft13-gate.log; echo "the gate crashed"; exit 1; }
grep -E "^mutation gate" $W/out/sft13-gate.log
'''
allowed = ("^storygame/runtime/sync_derived\\.py$|^scripts/step4_1c_trial_run\\.py$|^tests/test_screenplay_trial_n_o\\.py$"
           "|^tests/shard_durations\\.json$|^tests/test_sync_derived\\.py$|^tests/test_screenplay_trial_sweep\\.py$"
           "|^tests/test_screenplay_trial_b3\\.py$|^scripts/mutation_exemptions/sft13\\.json$"
           "|^\\.plans/new-game-plan/step4-run/cases-m7-sf[no]\\.json$|^\\.plans/new-game-plan/step4-run/dry/m7-sf[no]/(payloads\\.jsonl|summary\\.json)$"
           "|^\\.plans/new-game-plan/step4-run/frozen-sha256\\.json$")
m = manifest("sft13", SPEC, CHECK, allowed, "Proofs m7-sfn (A2) and m7-sfo (B3) on 1C C1 and C3, 8 samples each, have byte-for-byte cases and pinned requests equal to the sfg and sfm requests; the driver runs them under 60 / $0.06 each inside the shared ceiling; every mutant of the changed lines dies.", names, 5400, 16)
task = m["tasks"][0]
task["check"] = task["check"].replace("-le 1100 ] || { echo \"check took $((end-start)) s, budget 1100 s\"", "-le 2700 ] || { echo \"check took $((end-start)) s, budget 2700 s\"")
assert "budget 2700 s" in task["check"]
task["check_timeout_s"] = 3000
write("sft13", m)
print(APPROVAL_TEXT)
