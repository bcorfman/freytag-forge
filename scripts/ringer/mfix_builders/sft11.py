import hashlib

from common import *

# SFT11 (1C diagnostic after the rerun): B2 grants C5 in 1 of 6 against A2's 6 of 6 (first trial B: 4 of 6).
# Free reading of the recorded replies (step4-run/live/lines-m7-sf{g,h}.jsonl): all 6 A2 first drafts carry out the
# comparison and request the discovery; the 5 failing B2 first drafts hold it back ("glances", "tries to commit the
# number to memory for comparison later", "notices the sequence starts with a 'C'") and the reviewer answers "does not
# answer the command". The only request difference is B's three lists and six briefing lines, and the only NOT KNOWN
# YET line is about a number, so the NOT KNOWN YET briefing ("Do not let any character guess it.", "If the player
# asks, the answer stays unclear.") is the likely cause; the recorded data cannot separate it from ALREADY SHOWN.
# These two arms separate it, on 1C only:
#   k (m7-sfk) = B2 without the NOT KNOWN YET list and its three briefing lines (existing omit machinery)
#   l (m7-sfl) = B2 with the list kept and only its first briefing line ("... Do not say it.")
APPROVAL_TEXT = ("Owner approval for the 1C NOT KNOWN YET diagnostic (2026-12-15): proofs m7-sfk and m7-sfl "
                 "(cases C5, C8, C1 and C2, 6 samples each, 48 lines, cap 100 requests / $0.10), inside the shared "
                 "ceiling of 813 requests / $0.96 across every m7-sf proof.")
REPO_RUN = REPO + "/.plans/new-game-plan/step4-run"
ORDER = ["C5", "C8", "C1", "C2"]
DROP = ["Do not let any character guess it.", "If the player asks, the answer stays unclear."]


def cases_json(arm):
    data = json.load(open(f"{REPO_RUN}/cases-m7-sfh.json", encoding="utf-8"))
    by_case = {g["id"].rsplit("-", 1)[1]: g for g in data["groups"]}
    groups = []
    for case in ORDER:
        group = dict(by_case[case])
        group["id"] = f"M7-sf{arm}-{case}"
        group["commands"] = [{"id": f"M7-sf{arm}-{case}-command", "text": by_case[case]["commands"][0]["text"]}]
        if arm == "k":
            group["omit"] = ["not_known_yet"]
        else:
            group["briefing_omit"] = list(DROP)
        groups.append(group)
    return json.dumps({"version": 1, "proof": f"m7-sf{arm}", "groups": groups}, indent=1, ensure_ascii=False) + "\n"


CASES = {"k": cases_json("k"), "l": cases_json("l")}
SHA = {arm: hashlib.sha256(text.encode()).hexdigest() for arm, text in CASES.items()}
CHANGED = ("storygame/runtime/draft_screenplay.py storygame/runtime/draft_request.py storygame/runtime/step4_cues.py "
           "scripts/step4_1c_trial_run.py storygame/runtime/sync_derived.py")
GATE_TESTS = ("tests/test_screenplay_trial_briefing.py tests/test_screenplay_trial_omit.py "
              "tests/test_screenplay_trial_request.py tests/test_screenplay_trial_sweep.py tests/test_sync_derived.py")
GATE_CMD = (f".venv/bin/python scripts/mutation_gate.py --base HEAD --paths {CHANGED} --tests {GATE_TESTS} "
            "--max-mutants 400 --jobs 8 --exempt scripts/mutation_exemptions/sft11.json")
FILES = ["storygame/runtime/draft_screenplay.py", "storygame/runtime/step4_cues.py", "scripts/step4_1c_trial_run.py"]
blocks = "".join(f".plans/new-game-plan/step4-run/cases-m7-sf{a}.json, sha256 {SHA[a]}:\n<<<CASES_{a.upper()}\n"
                 + CASES[a] + f"CASES_{a.upper()}>>>\n" for a in "kl")

SPEC = r'''TASK SFT11 (1C diagnostic for the C5 regression; free, no model or network call, NO approval file, no paid run). Only this one Ringer run is going; parallel pytest at most `-n 16`; `-n 0` for targeted runs.

WHY. On the fixed engine, arm B2 grants the number comparison (C5) in 1 of 6 against A2's 6 of 6. B2's first drafts hold the comparison back, and the likely cause is the NOT KNOWN YET briefing lines "Do not let any character guess it." and "If the player asks, the answer stays unclear.". Two diagnostic arms separate it: arm k drops the NOT KNOWN YET list and all three of its briefing lines (the existing omit machinery); arm l keeps the list and only its first briefing line. The new switch is general and story-agnostic.

PART 1, a briefing-line switch (storygame/runtime/draft_screenplay.py and storygame/runtime/draft_request.py):
- `ScreenplayForm` gains `briefing_omit: frozenset[str] = frozenset()`. `screenplay_form(not_known_yet, omit=(), briefing_omit=())`: each item must equal one of the lines in BRIEFING_LINES' values, else ValueError(f"unknown briefing line: {item!r}"), raised BEFORE the context variable is set.
- In `_build_draft_payload`, a briefing line in form.briefing_omit is not inserted; every other line, every list and their order stay as today. Default empty = byte-identical.
PART 2, the harness (storygame/runtime/step4_cues.py `line_settings`): a screenplay group may hold "briefing_omit", a list of strings, passed through. A non-list or a non-string item raises ValueError("screenplay briefing_omit must be a list of strings"); an unknown line raises screenplay_form's ValueError.
PART 3, the cases. Write these two files BYTE FOR BYTE from Python (`open(path, "w", encoding="utf-8").write(TEXT)`, the exact text between the markers, which ends with one newline):
''' + blocks + r'''Build the frozen first requests (each command on its own line, nothing after it):
.venv/bin/python -m storygame.runtime.step4_cues dry-run --cases .plans/new-game-plan/step4-run/cases-m7-sfk.json --out .plans/new-game-plan/step4-run/dry/m7-sfk
.venv/bin/python -m storygame.runtime.step4_cues dry-run --cases .plans/new-game-plan/step4-run/cases-m7-sfl.json --out .plans/new-game-plan/step4-run/dry/m7-sfl
Each summary: "lines": 24, "missing_line": [], "setup_failures": []. Pin both payload files as the m7-sfg to m7-sfj records were pinned: append k then l to the END of PROOF_RECORDS (storygame/runtime/sync_derived.py), add their sha256 to frozen-sha256.json (`json.dumps(value, indent=2, sort_keys=True) + "\n"`, no other entry changes) and to the expected tuple of tests/test_sync_derived.py::test_every_proof_record_is_pinned_in_frozen_sha256. `sync_derived --check` must be clean.
PART 4, the driver (scripts/step4_1c_trial_run.py): `--arm` also accepts k and l; CAP_GROUPS k and l -> ("m7-sfk", "m7-sfl"); CAP_DEFAULTS k and l -> (100, 0.10); TRIAL_PROOFS gains "m7-sfk" and "m7-sfl" at its end (the shared 813 / $0.96 ceiling now counts them). Docstring: the commands `--arm k --smoke`, `--arm l --smoke`, `--arm k --resume --groups C5`, `--arm l --resume --groups C5`, then `--arm k --resume`, `--arm l --resume`; the approval file must contain this line (do not create it): "''' + APPROVAL_TEXT + r'''"

EXACT NEW TESTS (names exact) in a NEW file tests/test_screenplay_trial_briefing.py; add its row to tests/shard_durations.json with its measured seconds. Use the 1C turn-3 state of tests/test_screenplay_trial_omit.py (prelude 2 x "Watch the ramp."), NK = ["The number under the hooded woman's hood."]. Write them FIRST and see each fail on its assertion; then run the gate; every assertion exact so every mutant dies on the first run.
- test_briefing_omit_drops_only_named_lines: for the command "Compare the number on the blanket with Michelle's number sequence.", the payload inside screenplay_form(NK, briefing_omit=[the two lines]) equals the payload inside screenplay_form(NK) except that "instructions" lacks exactly those two lines (same order otherwise); "not_known_yet", "standing_facts" and "already_shown" are equal; with briefing_omit=[] it equals B exactly; with briefing_omit = every line of BRIEFING_LINES the lists are all still sent and no briefing line is.
- test_briefing_omit_validation: screenplay_form(NK, briefing_omit=["Say nothing."]) raises ValueError == "unknown briefing line: 'Say nothing.'" and SCREENPLAY_FORM.get() is None afterwards; inside screenplay_form(NK) SCREENPLAY_FORM.get().briefing_omit == frozenset(); assigning briefing_omit raises FrozenInstanceError; line_settings with "briefing_omit": [the first dropped line] gives SCREENPLAY_FORM.get().briefing_omit == frozenset({that line}); "briefing_omit": "x" and [3] each raise ValueError == "screenplay briefing_omit must be a list of strings"; ["Say nothing."] raises the unknown-line ValueError.
- test_diagnostic_requests_are_b2_minus_the_named_lines: for every row of dry/m7-sfk and dry/m7-sfl (24 each) and the dry/m7-sfh row of the same case suffix and sample: sfk user == sfh user minus the "NOT KNOWN YET:" heading and the next len(payload["not_known_yet"]) lines (its items; the custody lines that follow also start with "- ", so count, do not scan), sfk system == sfh system minus the three NOT KNOWN YET briefing lines; sfl user == sfh user; sfl system == sfh system minus exactly the two dropped lines; both cases files have the sha256 above and their groups run in the order C5, C8, C1, C2.
- test_driver_arms_k_and_l: with run_cue_proof and live_transport faked (as in tests/test_screenplay_trial_sweep.py), an approval file holding the approval text above, and ledger-m7-sfk.jsonl of 10 rows at 0.001: `--arm k` gives proof "m7-sfk", max_requests == 90, max_usd == pytest.approx(0.09); `--arm l --groups C5 --resume` gives proof "m7-sfl", groups == ["C5"], resume True; with ledger-m7-sfg.jsonl of 803 rows at 0.001 as well, `--arm k` gives max_requests == 0 and so exits 2 printing exactly "trial cap reached" (813 - 813).

THE GATE (one command line; mutates every line you change against HEAD):
''' + GATE_CMD + r'''
Create scripts/mutation_exemptions/sft11.json as `[]`. Zero survivors with no exemption is the goal; an entry is allowed only for a launcher-guard line (`__name__ == "__main__"` or `raise SystemExit(main())`), keyed by file and text. ERRORs "pytest exited 3" on an `if __name__ == "__main__":` line are allowed; no other ERROR.
OLD TESTS you may change: tests/test_sync_derived.py's tuple, and a driver test that pins TRIAL_PROOFS or the arm list (name each).
Edit only: storygame/runtime/draft_screenplay.py, storygame/runtime/draft_request.py, storygame/runtime/step4_cues.py, storygame/runtime/sync_derived.py, scripts/step4_1c_trial_run.py, tests/test_screenplay_trial_briefing.py (new), tests/shard_durations.json, tests/test_sync_derived.py, tests/test_screenplay_trial_sweep.py and tests/test_screenplay_trial_omit.py (pinned arms only), scripts/mutation_exemptions/sft11.json (new), the two cases files (new, byte for byte), .plans/new-game-plan/step4-run/dry/m7-sf{k,l}/ (payloads.jsonl, summary.json) and .plans/new-game-plan/step4-run/frozen-sha256.json (two new entries only).
''' + "\n" + impact(FILES, ["screenplay_form", "line_settings", "TRIAL_PROOFS", "CAP_GROUPS"])
names = ["test_briefing_omit_drops_only_named_lines", "test_briefing_omit_validation",
         "test_diagnostic_requests_are_b2_minus_the_named_lines", "test_driver_arms_k_and_l"]
sha_lines = "".join(f'echo "{SHA[a]}  .plans/new-game-plan/step4-run/cases-m7-sf{a}.json" >> $W/out/cases.sha\n' for a in "kl")
CHECK = r'''bad=$(git status --porcelain -- data tests/golden docs .plans/new-game-plan/step4-run/live || true)
[ -z "$bad" ] || { echo "no story, golden, doc or live-run file may change: $bad"; exit 1; }
approvals=$(git status --porcelain --untracked-files=all | awk '{print $NF}' | grep -i approval || true)
[ -z "$approvals" ] || { echo "no approval file may be created: $approvals"; exit 1; }
grep -q '"tests/test_screenplay_trial_briefing.py"' tests/shard_durations.json || { echo "the new test file needs its shard_durations row"; exit 1; }
if grep -n -i -E 'continuity|kristin|pallet|hooded|blanket' storygame/runtime/draft_screenplay.py; then echo "draft_screenplay.py must be story-agnostic"; exit 1; fi
rm -f $W/out/cases.sha
''' + sha_lines + r'''sha256sum -c $W/out/cases.sha || { echo "the cases files must be written byte for byte as given"; exit 1; }
for p in m7-sfa m7-sfb m7-sfc m7-sfd m7-sfg m7-sfh m7-sfi m7-sfj m7-1c m7-1cb m7-1cc m7-1cd m7-lighthouse m7-nudge m6-cuemove; do git diff --quiet HEAD -- $R/dry/$p || { echo "proof record $p changed"; exit 1; }; done
''' + DRY_SAME + r'''for p in sfg sfh sfi sfj sfk sfl; do $PY -m storygame.runtime.step4_cues dry-run --cases $R/cases-m7-$p.json --out $W/out/$p > $W/out/$p.log 2>&1 || { tail -20 $W/out/$p.log; exit 1; }; done
for p in sfg sfh sfi sfj sfk sfl; do cmp $W/out/$p/payloads.jsonl $R/dry/m7-$p/payloads.jsonl || { echo "m7-$p requests differ from a rebuild (g to j must stay byte-identical)"; exit 1; }; done
$PY - <<'EOF'
import hashlib
import json
from pathlib import Path

R = Path(".plans/new-game-plan/step4-run")
NK_BRIEF = ["NOT KNOWN YET is what nobody here knows yet. Do not say it.", "Do not let any character guess it.", "If the player asks, the answer stays unclear."]


def rows(proof):
    return [json.loads(x) for x in (R / f"dry/{proof}/payloads.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]


h = {(r["case"].rsplit("-", 1)[1], r["sample"]): r for r in rows("m7-sfh")}
for proof in ("m7-sfk", "m7-sfl"):
    got = rows(proof)
    assert len(got) == 24, (proof, len(got))
    for row in got:
        ref = h[(row["case"].rsplit("-", 1)[1], row["sample"])]
        ref_user = ref["user"].split("\n")
        ref_system = ref["system"].split("\n")
        if proof == "m7-sfk":
            start = ref_user.index("NOT KNOWN YET:")
            items = len(ref["payload"]["not_known_yet"])
            assert items == 1 and ref_user[start + 1] == "- " + ref["payload"]["not_known_yet"][0], ref["case"]
            want_user = ref_user[:start] + ref_user[start + 1 + items:]
            want_system = [line for line in ref_system if line not in NK_BRIEF]
        else:
            want_user = ref_user
            want_system = [line for line in ref_system if line not in NK_BRIEF[1:]]
        assert row["user"].split("\n") == want_user, (proof, row["case"], row["sample"])
        assert row["system"].split("\n") == want_system, (proof, row["case"], row["sample"])
    path = f".plans/new-game-plan/step4-run/dry/{proof}/payloads.jsonl"
    frozen = json.loads((R / "frozen-sha256.json").read_text(encoding="utf-8"))
    assert frozen[path] == hashlib.sha256(Path(path).read_bytes()).hexdigest(), path
print("k = B2 minus NOT KNOWN YET and its 3 briefing lines; l = B2 minus 2 briefing lines")
EOF
timeout 400 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { cat $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 --durations=0 tests/test_screenplay_trial_briefing.py > $W/out/durations.log 2>&1 || { tail -30 $W/out/durations.log; exit 1; }
slow=$(awk '/s call / { t=$1; sub(/s$/, "", t); if (t + 0 > 20) print }' $W/out/durations.log)
[ -z "$slow" ] || { echo "a new test takes over 20 s: $slow"; exit 1; }
test -f scripts/mutation_exemptions/sft11.json || { echo "scripts/mutation_exemptions/sft11.json is missing"; exit 1; }
$PY -c "import json; e = json.load(open('scripts/mutation_exemptions/sft11.json')); assert isinstance(e, list) and all(set(x) == {'file', 'text', 'reason'} and x['reason'].strip() and x['text'] in ('__name__ == \"__main__\"', 'raise SystemExit(main())') for x in e), e; print(len(e), 'launcher-only exemptions')"
set +e
timeout 1500 ''' + GATE_CMD.replace(".venv/bin/python", "$PY") + r''' > $W/out/sft11-gate.log 2>&1
gate_status=$?
set -e
grep -q "^baseline passed" $W/out/sft11-gate.log || { tail -20 $W/out/sft11-gate.log; echo "the gate baseline did not pass"; exit 1; }
if grep -q "^sampled " $W/out/sft11-gate.log; then grep "^sampled " $W/out/sft11-gate.log; echo "the gate sampled: it must cover every mutant"; exit 1; fi
if grep -E "^SURVIVED" $W/out/sft11-gate.log; then echo "every mutant of the changed lines must die"; exit 1; fi
$PY - $W/out/sft11-gate.log <<'EOF'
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
[ "$gate_status" -le 2 ] || { tail -20 $W/out/sft11-gate.log; echo "the gate crashed"; exit 1; }
grep -E "^mutation gate" $W/out/sft11-gate.log
'''
allowed = ("^storygame/runtime/draft_screenplay\\.py$|^storygame/runtime/draft_request\\.py$|^storygame/runtime/step4_cues\\.py$"
           "|^storygame/runtime/sync_derived\\.py$|^scripts/step4_1c_trial_run\\.py$|^tests/test_screenplay_trial_briefing\\.py$"
           "|^tests/shard_durations\\.json$|^tests/test_sync_derived\\.py$|^tests/test_screenplay_trial_sweep\\.py$"
           "|^tests/test_screenplay_trial_omit\\.py$|^scripts/mutation_exemptions/sft11\\.json$"
           "|^\\.plans/new-game-plan/step4-run/cases-m7-sf[kl]\\.json$|^\\.plans/new-game-plan/step4-run/dry/m7-sf[kl]/(payloads\\.jsonl|summary\\.json)$"
           "|^\\.plans/new-game-plan/step4-run/frozen-sha256\\.json$")
m = manifest("sft11", SPEC, CHECK, allowed, "A general switch drops named briefing lines; diagnostic arms m7-sfk (B2 without NOT KNOWN YET and its briefing) and m7-sfl (B2 with only the first NOT KNOWN YET briefing line) on 1C C5, C8, C1, C2 have byte-for-byte cases and pinned requests that equal B2's minus exactly those lines; the driver runs them under a 100 / $0.10 cap inside the shared ceiling; every mutant of the changed lines dies.", names, 5400, 16)
task = m["tasks"][0]
task["check"] = task["check"].replace("-le 1100 ] || { echo \"check took $((end-start)) s, budget 1100 s\"", "-le 2700 ] || { echo \"check took $((end-start)) s, budget 2700 s\"")
assert "budget 2700 s" in task["check"]
task["check_timeout_s"] = 3000
write("sft11", m)
print(APPROVAL_TEXT)
