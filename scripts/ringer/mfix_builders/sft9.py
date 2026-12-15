import hashlib

from common import *

# SFT9 (all-scenes screenplay design, step 4): proof ids, cases and driver arms for the paid runs. Runs after SFT8.
#   m7-sfg = A2 on 1C (the nine trial cases, C6 first, 6 samples)   m7-sfh = B2 on 1C (same, screenplay form)
#   m7-sfi = A2 sweep (the gate S second command of each first visit, plus Lighthouse 1B; 3 samples)
#   m7-sfj = B2 sweep (same, screenplay form; NOT KNOWN YET only in 1C, owner decision 2026-12-15)
# Caps (design): g/h 243 requests / $0.24, i/j 149 / $0.15, plus a shared ceiling of 813 / $0.96 over every m7-sf ledger.
#
# Approval text for the owner's file (the driver looks for each proof id as a word):
APPROVAL_TEXT = ("Owner approval for the screenplay-form all-scenes paid runs (2026-12-15): proofs m7-sfg and m7-sfh "
                 "(1C rerun, arms A2 and B2, 108 lines, cap 243 requests / $0.24) and m7-sfi and m7-sfj (one command "
                 "per scene in 11 scenes, arms A2 and B2, 66 lines, cap 149 requests / $0.15), all inside the shared "
                 "ceiling of 813 requests / $0.96 across every m7-sf proof.")
REPO_RUN = REPO + "/.plans/new-game-plan/step4-run"
ORDER = ["C6", "C1", "C2", "C3", "C4", "C5", "C7", "C8", "C9"]
NK_1C = ["The number under the hooded woman's hood."]


def rerun_cases(arm, source):
    data = json.load(open(f"{REPO_RUN}/cases-m7-sf{source}.json", encoding="utf-8"))
    by_case = {g["id"].rsplit("-", 1)[1]: g for g in data["groups"]}
    groups = []
    for case in ORDER:
        group = dict(by_case[case])
        group["id"] = f"M7-sf{arm}-{case}"
        group["commands"] = [{"id": f"M7-sf{arm}-{case}-command", "text": by_case[case]["commands"][0]["text"]}]
        groups.append(group)
    return json.dumps({"version": 1, "proof": f"m7-sf{arm}", "groups": groups}, indent=1, ensure_ascii=False) + "\n"


def sweep_cases(arm, screenplay):
    gate = json.load(open(f"{REPO_RUN}/cases.json", encoding="utf-8"))["gate_s"]
    groups = []
    for source in gate:
        if source["visit"] != "first":
            continue
        tag = ("LH" if source["story"] == "lighthouse-keeper-discovery" else "") + source["scene"]
        group = {key: value for key, value in source.items() if key not in {"commands", "samples", "id"}}
        group.update({
            "id": f"M7-sf{arm}-{tag}",
            "cue": "nudge_follow",
            "prelude": [*source["prelude"], source["commands"][0]["text"]],
            "expect_lines": [],
            "samples": 3,
            "line_rule": "own_line",
            "commands": [{"id": f"M7-sf{arm}-{tag}-command", "text": source["commands"][1]["text"]}],
        })
        groups.append(group)
    groups.append({"id": f"M7-sf{arm}-LH1B", "story": "lighthouse-keeper-discovery", "scene": "1B", "visit": "first",
                   "cue": "nudge_follow", "prelude": [], "expect_lines": [], "samples": 3, "line_rule": "own_line",
                   "commands": [{"id": f"M7-sf{arm}-LH1B-command", "text": "Look around the lamp room."}]})
    if screenplay:
        for group in groups:
            group["request_form"] = "screenplay"
            group["not_known_yet"] = list(NK_1C) if group["id"].endswith("-1C") else []
    return json.dumps({"version": 1, "proof": f"m7-sf{arm}", "groups": groups}, indent=1, ensure_ascii=False) + "\n"


CASES = {"g": rerun_cases("g", "a"), "h": rerun_cases("h", "b"), "i": sweep_cases("i", False), "j": sweep_cases("j", True)}
SHA = {arm: hashlib.sha256(text.encode()).hexdigest() for arm, text in CASES.items()}
SWEEP_TAGS = [g["id"].rsplit("-", 1)[1] for g in json.loads(CASES["i"])["groups"]]
assert len(SWEEP_TAGS) == 11, SWEEP_TAGS

GATE_CMD = (".venv/bin/python scripts/mutation_gate.py --base HEAD --paths storygame/runtime/step4_live_cues.py "
            "scripts/step4_1c_trial_run.py storygame/runtime/sync_derived.py --tests tests/test_screenplay_trial_sweep.py "
            "tests/test_screenplay_trial_harness.py tests/test_screenplay_trial_omit.py tests/test_step4_live_cues.py "
            "tests/test_sync_derived.py --max-mutants 400 --jobs 8 --exempt scripts/mutation_exemptions/sft9.json")
FILES = ["storygame/runtime/step4_live_cues.py", "scripts/step4_1c_trial_run.py", "storygame/runtime/sync_derived.py"]

blocks = ""
for arm in "ghij":
    blocks += (f".plans/new-game-plan/step4-run/cases-m7-sf{arm}.json, sha256 {SHA[arm]}:\n<<<CASES_{arm.upper()}\n"
               + CASES[arm] + f"CASES_{arm.upper()}>>>\n")

SPEC = r'''TASK SFT9 (screenplay form in every scene, step 4: the paid-run plumbing; free, no model or network call, NO approval file, no paid run). Only this one Ringer run is going; parallel pytest at most `-n 16`; `-n 0` for targeted runs.

PART 1, four cases files. Write each BYTE FOR BYTE from Python (`open(path, "w", encoding="utf-8").write(TEXT)`, the exact text between its markers, which ends with one newline):
''' + blocks + r'''- m7-sfg and m7-sfh are the trial's arms A and B on 1C again (the same nine groups, C6 first so the smoke line is a C6 line), under new proof ids because a finished proof is never rerun into its old ledger.
- m7-sfi and m7-sfj are the one-command sweep: the gate S first visit of each scene (its first command played as a fake warm-up, its second command tested on its own line) plus Lighthouse 1B at its entry; 11 groups, 3 samples each.
Build the frozen first requests, each command on its own line with nothing after it:
.venv/bin/python -m storygame.runtime.step4_cues dry-run --cases .plans/new-game-plan/step4-run/cases-m7-sfg.json --out .plans/new-game-plan/step4-run/dry/m7-sfg
.venv/bin/python -m storygame.runtime.step4_cues dry-run --cases .plans/new-game-plan/step4-run/cases-m7-sfh.json --out .plans/new-game-plan/step4-run/dry/m7-sfh
.venv/bin/python -m storygame.runtime.step4_cues dry-run --cases .plans/new-game-plan/step4-run/cases-m7-sfi.json --out .plans/new-game-plan/step4-run/dry/m7-sfi
.venv/bin/python -m storygame.runtime.step4_cues dry-run --cases .plans/new-game-plan/step4-run/cases-m7-sfj.json --out .plans/new-game-plan/step4-run/dry/m7-sfj
Summaries: g and h "lines": 54, i and j "lines": 33, each with "missing_line": [] and "setup_failures": []. Pin all four payload files as the m7-sfc and m7-sfd records were pinned: append them in the order g, h, i, j to the END of PROOF_RECORDS in storygame/runtime/sync_derived.py, add their sha256 to .plans/new-game-plan/step4-run/frozen-sha256.json (`json.dumps(value, indent=2, sort_keys=True) + "\n"`; no other entry changes) and to the expected tuple of tests/test_sync_derived.py::test_every_proof_record_is_pinned_in_frozen_sha256. `sync_derived --check` must be clean.

PART 2, a group filter (storygame/runtime/step4_live_cues.py `run_cue_proof`): keyword-only `groups: Collection[str] | None = None`. When given, only groups whose id ends with "-" + one of the names run; the others are skipped as if absent. Every name must match at least one group, else RefusedToStart(f"unknown group: {name}") before any request. None keeps today's behaviour exactly.

PART 3, the driver (scripts/step4_1c_trial_run.py):
- `--arm` also accepts g, h, i, j. CAP_GROUPS: g and h -> ("m7-sfg", "m7-sfh"); i and j -> ("m7-sfi", "m7-sfj"). CAP_DEFAULTS: g and h (243, 0.24); i and j (149, 0.15). Arms a to d keep their groups and defaults.
- A shared ceiling: `TRIAL_CEILING = (813, 0.96)` and `TRIAL_PROOFS = ("m7-sfa", "m7-sfb", "m7-sfc", "m7-sfd", "m7-sfg", "m7-sfh", "m7-sfi", "m7-sfj")`. For every arm, max_requests = min(the arm's group remaining, `trial_remaining(live_dir, 813, 0.96, TRIAL_PROOFS)` requests) and max_usd likewise. When either is 0 the driver refuses with "trial cap reached".
- `--groups NAME [NAME ...]` passes `groups=` to run_cue_proof (None when absent).
- Docstring: the commands, in order: `--arm g --smoke`, `--arm h --smoke`, `--arm g --resume --groups C6`, `--arm h --resume --groups C6`, `--arm g --resume`, `--arm h --resume`, then `--arm i --smoke`, `--arm j --smoke`, `--arm i --resume`, `--arm j --resume`; and the approval file must contain this line (do not create it): "''' + APPROVAL_TEXT + r'''"

EXACT NEW TESTS (names exact) in a NEW file tests/test_screenplay_trial_sweep.py; add its row to tests/shard_durations.json with its measured seconds. Write them FIRST and see each fail on its assertion; then run the gate below; make every assertion exact so every mutant dies on the first run.
- test_rerun_requests_equal_the_trial_requests: for every row of dry/m7-sfg/payloads.jsonl, the dry/m7-sfa row with the same case suffix and sample has equal "system" and "user"; the same for m7-sfh against m7-sfb; each file has 54 rows (the dry run sorts rows by case, so file order is not the run order); the FIRST group of cases-m7-sfg.json and of cases-m7-sfh.json is the C6 group (the run order, so the smoke line is a C6 line).
- test_sweep_cases_cover_every_scene: cases-m7-sfi.json and cases-m7-sfj.json have 11 groups each, with id suffixes ''' + json.dumps(SWEEP_TAGS) + r''' in that order, 3 samples, "line_rule": "own_line"; only sfj groups have "request_form": "screenplay"; sfj's not_known_yet is ["The number under the hooded woman's hood."] for the -1C group and [] for every other; every sfj request's user text equals the sfi request's user text with the STANDING FACTS, ALREADY SHOWN and NOT KNOWN YET blocks removed (each heading line and its "- " item lines). Every cases file has the sha256 given above.
- test_run_cue_proof_groups_filter: with the fake transport, smoke.json and approval pattern of tests/test_step4_live_cues.py and a cases file of two groups ids "X-C6" then "X-C4": groups=["C4"] writes only C4 rows; groups=["C9"] raises RefusedToStart == "unknown group: C9" and the transport is never called; groups=["C6", "C4"] and groups=None each write both groups' rows.
- test_driver_new_arms_caps_and_ceiling: run_cue_proof and live_transport faked (recording arguments; returning {"stopped": None, "requests": 0, "wall_mean_s": 0.0}), CLOUDFLARE_WORKER_URL set, an approval file holding the approval text above, a tmp live dir. With ledger-m7-sfa.jsonl of 194 rows and ledger-m7-sfc.jsonl of 21 rows, each row's estimated_usd 0.001, and ledger-m7-sfg.jsonl of 10 rows at 0.001: `--arm g` gives max_requests == 233 and max_usd == pytest.approx(0.23); `--arm i` gives max_requests == 149 and max_usd == pytest.approx(0.15); `--arm h --groups C6 --resume` gives proof "m7-sfh", groups == ["C6"], resume True, line_limit None; `--arm j --smoke` gives line_limit == 1 and groups None. With ledger-m7-sfa.jsonl of 700 rows instead: `--arm g` gives max_requests == 82 (813 - 731, the ceiling binds) and max_usd == pytest.approx(0.229). With 813 rows in ledger-m7-sfb.jsonl: `--arm i` exits 2 printing exactly "trial cap reached". `--arm c` with the first ledgers still gives max_requests == 19 (its own group: 40 - 21) and max_usd == pytest.approx(0.029).

THE GATE (one command line; mutates every line you change against HEAD):
''' + GATE_CMD + r'''
Create scripts/mutation_exemptions/sft9.json as `[]`. Zero survivors is the goal; at most 2 entries, only for the `if __name__ == "__main__":` block or a mutant that cannot change behaviour, named in your final message. ERRORs "pytest exited 3" on an `if __name__ == "__main__":` line are allowed; no other ERROR.
OLD TESTS you may change: tests/test_sync_derived.py's proof tuple, and a driver test that pins the old list of arms or the old cap arithmetic only where the shared ceiling changes it (name each).
Edit only: storygame/runtime/step4_live_cues.py, storygame/runtime/sync_derived.py, scripts/step4_1c_trial_run.py, tests/test_screenplay_trial_sweep.py (new), tests/shard_durations.json, tests/test_sync_derived.py, tests/test_screenplay_trial_harness.py and tests/test_screenplay_trial_omit.py (pinned arms or caps only), scripts/mutation_exemptions/sft9.json (new), the four cases files (new, byte for byte), .plans/new-game-plan/step4-run/dry/m7-sf{g,h,i,j}/ (payloads.jsonl, summary.json) and .plans/new-game-plan/step4-run/frozen-sha256.json (four new entries only). No story, doc, approval, live-run or other file.
''' + "\n" + impact(FILES, ["run_cue_proof", "CAP_GROUPS", "trial_remaining", "PROOF_RECORDS"])
names = ["test_rerun_requests_equal_the_trial_requests", "test_sweep_cases_cover_every_scene",
         "test_run_cue_proof_groups_filter", "test_driver_new_arms_caps_and_ceiling"]
sha_lines = "".join(f'echo "{SHA[a]}  .plans/new-game-plan/step4-run/cases-m7-sf{a}.json" >> $W/out/cases.sha\n' for a in "ghij")
CHECK = r'''bad=$(git status --porcelain -- data tests/golden docs .plans/new-game-plan/step4-run/live || true)
[ -z "$bad" ] || { echo "no story, golden, doc or live-run file may change: $bad"; exit 1; }
approvals=$(git status --porcelain --untracked-files=all | awk '{print $NF}' | grep -i approval || true)
[ -z "$approvals" ] || { echo "no approval file may be created: $approvals"; exit 1; }
grep -q '"tests/test_screenplay_trial_sweep.py"' tests/shard_durations.json || { echo "the new test file needs its shard_durations row"; exit 1; }
rm -f $W/out/cases.sha
''' + sha_lines + r'''sha256sum -c $W/out/cases.sha || { echo "the cases files must be written byte for byte as given"; exit 1; }
for p in m7-sfa m7-sfb m7-sfc m7-sfd m7-1c m7-1cb m7-1cc m7-1cd m7-lighthouse m7-nudge m6-cuemove; do git diff --quiet HEAD -- $R/dry/$p || { echo "proof record $p changed"; exit 1; }; done
''' + DRY_SAME + r'''for p in sfg sfh sfi sfj; do $PY -m storygame.runtime.step4_cues dry-run --cases $R/cases-m7-$p.json --out $W/out/$p > $W/out/$p.log 2>&1 || { tail -20 $W/out/$p.log; exit 1; }; done
for p in sfg sfh sfi sfj; do cmp $W/out/$p/payloads.jsonl $R/dry/m7-$p/payloads.jsonl || { echo "committed m7-$p requests differ from a rebuild"; exit 1; }; done
$PY - <<'EOF'
import hashlib
import json
from pathlib import Path

R = Path(".plans/new-game-plan/step4-run")


def rows(proof):
    return [json.loads(x) for x in (R / f"dry/{proof}/payloads.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]


for new, old in (("m7-sfg", "m7-sfa"), ("m7-sfh", "m7-sfb")):
    ref = {(r["case"].rsplit("-", 1)[1], r["sample"]): r for r in rows(old)}
    got = rows(new)
    assert len(got) == 54, (new, len(got))
    for row in got:
        twin = ref[(row["case"].rsplit("-", 1)[1], row["sample"])]
        assert row["system"] == twin["system"] and row["user"] == twin["user"], (new, row["case"], row["sample"])
for proof, count in (("m7-sfi", 33), ("m7-sfj", 33)):
    assert len(rows(proof)) == count, proof
frozen = json.loads((R / "frozen-sha256.json").read_text(encoding="utf-8"))
for proof in ("m7-sfg", "m7-sfh", "m7-sfi", "m7-sfj"):
    path = f".plans/new-game-plan/step4-run/dry/{proof}/payloads.jsonl"
    assert frozen[path] == hashlib.sha256(Path(path).read_bytes()).hexdigest(), path
print("1C rerun requests equal the trial's; sweep requests built; all four pinned")
EOF
timeout 400 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { cat $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 --durations=0 tests/test_screenplay_trial_sweep.py > $W/out/durations.log 2>&1 || { tail -30 $W/out/durations.log; exit 1; }
slow=$(awk '/s call / { t=$1; sub(/s$/, "", t); if (t + 0 > 20) print }' $W/out/durations.log)
[ -z "$slow" ] || { echo "a new test takes over 20 s: $slow"; exit 1; }
test -f scripts/mutation_exemptions/sft9.json || { echo "scripts/mutation_exemptions/sft9.json is missing"; exit 1; }
$PY -c "import json; e = json.load(open('scripts/mutation_exemptions/sft9.json')); assert isinstance(e, list) and len(e) <= 2 and all(set(x) == {'file', 'text', 'reason'} and x['reason'].strip() and not any(w in x['text'] for w in ('cap', 'ceiling', 'groups', 'max_', 'min(')) for x in e), e; print(len(e), 'exemptions')"
set +e
timeout 1500 ''' + GATE_CMD.replace(".venv/bin/python", "$PY") + r''' > $W/out/sft9-gate.log 2>&1
gate_status=$?
set -e
grep -q "^baseline passed" $W/out/sft9-gate.log || { tail -20 $W/out/sft9-gate.log; echo "the gate baseline did not pass"; exit 1; }
if grep -E "^SURVIVED" $W/out/sft9-gate.log; then echo "every mutant of the changed lines must die"; exit 1; fi
$PY - $W/out/sft9-gate.log <<'EOF'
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
[ "$gate_status" -le 2 ] || { tail -20 $W/out/sft9-gate.log; echo "the gate crashed"; exit 1; }
grep -E "^mutation gate" $W/out/sft9-gate.log
'''
allowed = ("^storygame/runtime/step4_live_cues\\.py$|^storygame/runtime/sync_derived\\.py$|^scripts/step4_1c_trial_run\\.py$"
           "|^tests/test_screenplay_trial_sweep\\.py$|^tests/shard_durations\\.json$|^tests/test_sync_derived\\.py$"
           "|^tests/test_screenplay_trial_harness\\.py$|^tests/test_screenplay_trial_omit\\.py$|^scripts/mutation_exemptions/sft9\\.json$"
           "|^\\.plans/new-game-plan/step4-run/cases-m7-sf[ghij]\\.json$|^\\.plans/new-game-plan/step4-run/dry/m7-sf[ghij]/(payloads\\.jsonl|summary\\.json)$"
           "|^\\.plans/new-game-plan/step4-run/frozen-sha256\\.json$")
m = manifest("sft9", SPEC, CHECK, allowed, "Proofs m7-sfg/sfh (1C A2/B2, C6 first, requests equal the trial's) and m7-sfi/sfj (one command in each of the 11 scenes) have byte-for-byte cases and pinned frozen requests; run_cue_proof filters by group; the driver runs the four arms under their caps and a shared 813 / $0.96 ceiling; every mutant of the changed lines dies.", names, 5400, 16)
task = m["tasks"][0]
task["check"] = task["check"].replace("-le 1100 ] || { echo \"check took $((end-start)) s, budget 1100 s\"", "-le 2700 ] || { echo \"check took $((end-start)) s, budget 2700 s\"")
assert "budget 2700 s" in task["check"]
task["check_timeout_s"] = 3000
write("sft9", m)
print(APPROVAL_TEXT)
