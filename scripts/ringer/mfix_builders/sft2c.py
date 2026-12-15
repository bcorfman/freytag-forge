from common import *

# SFT2c: last mutation-gate pass for the screenplay-form trial scripts (on top of a83f51cb). Free; no model call.
# Survivors: /home/bcorfman/dev/ringer-work/sft2b/out/sft2-gate.log (49 survived, 6 errors of 312). Read against
# the code at a83f51cb, almost all are weak or missing assertions (bare `pytest.raises(SystemExit)`, no exact
# file text, no exact stdout), and four are constants that a small rewrite removes. Only three true equivalents
# stay exempt. The six "pytest exited 3" ERRORs on `if __name__ == "__main__":` cannot be exempted: the gate's
# exemption file applies to survivors only, so the check accepts errors on those guard lines and nowhere else.
BASE = "c430271f~1"
GATE_PATHS = ("scripts/screenplay_trial_blind_sheet.py scripts/screenplay_trial_score.py scripts/step4_1c_trial_run.py "
              "storygame/runtime/step4_cues.py storygame/runtime/step4_live_cues.py storygame/runtime/sync_derived.py")
GATE_TESTS = ("tests/test_screenplay_trial_harness.py tests/test_step4_live_cues.py tests/test_step4_cues.py "
              "tests/test_sync_derived.py")
GATE_CMD = (f".venv/bin/python scripts/mutation_gate.py --base {BASE} --paths {GATE_PATHS} --tests {GATE_TESTS} "
            "--max-mutants 400 --jobs 8 --exempt scripts/mutation_exemptions/sft2c.json")
SFT1_GATE_CMD = (".venv/bin/python scripts/mutation_gate.py --base 5fa8dce6~1 --paths storygame/runtime/draft_request.py "
                 "storygame/runtime/draft_wire.py storygame/runtime/draft_screenplay.py --tests "
                 "tests/test_screenplay_trial_request.py tests/test_draft_wire.py --max-mutants 100 --jobs 8")

SPEC = r'''TASK SFT2C (last test-strength pass for the screenplay-form 1C trial scripts; owner-approved trial; free, no model or network call, no approval file). Most survivors below exist because the tests check too little (a bare `pytest.raises(SystemExit)` with no exit code, no exact file text, no exact printed line), not because the code is wrong. Add exact assertions; make four small rewrites that remove constants with no meaning; keep three true equivalents exempt. Only this one Ringer run is going; for targeted runs use `-n 0`; the gate uses `--jobs 8`.

THE GATE (one command line; run it first, then after each batch of tests):
''' + GATE_CMD + r'''
ERRORS "pytest exited 3" on the three `if __name__ == "__main__":` lines are expected (mutating the guard to True runs main() on import) and allowed; the gate cannot exempt errors. No other ERROR and no SURVIVED line may remain.

FIRST, write scripts/mutation_exemptions/sft2c.json with exactly these three entries and no others (they are true equivalents):
- {"file": "scripts/screenplay_trial_blind_sheet.py", "text": "\"-\" in case", "reason": "rsplit on a text with no hyphen returns it unchanged, so the guard cannot change the case."}
- {"file": "scripts/screenplay_trial_score.py", "text": "row.get(\"records\") or []", "reason": "None and an empty list both reach the same empty-record fallback."}
- {"file": "scripts/screenplay_trial_score.py", "text": "mapping or None", "reason": "An empty mapping and None are both false where _case reads them."}

REWRITES (behaviour identical except where stated):
R1. scripts/screenplay_trial_score.py `compare`: replace `all_cases = [f"C{i}" for i in range(1, 10)]` with the sorted union of the case keys in a["totals"] and b["totals"] (absent cases already count as zero, so results do not change).
R2. scripts/screenplay_trial_score.py `main`: build the case map with `str.partition("=")` instead of `split("=", 1)` (same result for "ID=C1"; no numeric constant).
R3. scripts/screenplay_trial_score.py `score_rows`: `plant` and `near` repeat the case test that the output dict applies again ("plant": ... if case in {"C1", "C3"} else None; "near_miss": ... if case == "C3" else None). Drop the repeated case part from the two `bool(...)` lines (lines 115 and 117) and keep `granted and` plus the text tests.
R4. scripts/screenplay_trial_blind_sheet.py `build_sheet`: the sheet's own words are fixed text, so the forbidden-word check (lines 47 to 50) can never fire; delete it. The key file alone links texts to arms. And make the sheet readable when rendered as Markdown: every item becomes exactly these lines, in order: "## Text <n>", "", "Command: <command>", "", "<published text>", "", "Grade (0 to 8):", "" ; the sheet starts "# Blind sheet: 1C, 36 texts", "", "<the instruction line>", "" and ends with exactly one newline (no blank line at the very end beyond that).

NEW ASSERTIONS (put them in tests/test_screenplay_trial_harness.py; new tests with these exact names; each must run under 10 s; write them first and see each fail on its assertion or kill its mutant; say which test kills which survivor):
- test_scorer_line_rules_exact (score.py 29, 95, 110, 115, 117, 157, 158): score_rows on built rows (lines-file shape) with case_map {"other-id": "C1"}: a row "M7-sfb-C4" scores as case "C4" (the map does not hold it); a granted C1 row (committed, possible_friend_reached) has wrong_grant False; a C1 row with outcome "rejected", stop None, no refusals and no repair has first_draft_valid False; a NOT granted C1 row (outcome "rejected") whose published text holds "birthday watch, engraved on the back" has plant False; a granted C1 row with that text has plant True; a NOT granted C3 row with both near-miss texts has near_miss False and a granted one True; for case C1 with one granted-planted line and one ungranted line, totals["C1"]["plant"] == 1; for case C3 with one near-miss line and one granted line without the texts, totals["C3"]["near_miss"] == 1.
- test_compare_exact (score.py 187, 189, 203, 205, 209 and R1): A has C1..C5 each {"lines": 5, "granted": 5} plus zero counts; B equal except C1 granted 3 -> rule1 pass False (B total 23 of 25 clears 80 percent, but C1 is 2 below A); B with C1 granted 4 -> rule1 pass True; B with leak total A+1 and no echo line -> rule3 pass False and stop False; rule3["needs_reading"] is True and rule4["needs_reading"] is True (use `is True`); a B whose totals add a case "C9" with "retell": 1 (not in A) -> rule6 pass False (R1 still counts it).
- test_replies_markdown_exact (score.py 248): for one line (case C1, sample 1, granted True, command "Go.", model_words "M.", published "P.", no flags) replies_markdown(...) == "### C1 sample 1 (granted)\nCOMMAND: Go.\nMODEL WORDS: M.\nPUBLISHED: P.\nFLAGS: none\n".
- test_scorer_cli_exact (score.py 257, 264, 265, 268, 276, 280, 283, 292, 298, 301, 305): with capsys, `score_main([])`, `score_main(["compare", "--b", B, "--out", O])`, `score_main(["compare", "--a", A, "--out", O])`, `score_main(["replies", "--out", O])` each raise SystemExit with `.code == 2`; `score_main(["score", "--lines", L, "--cases", C, "--out", S])` with NO --case-map returns 0 (`== 0`, not just truthy), prints exactly "score written\n", writes S whose text == json.dumps(json.loads(S text), indent=2, sort_keys=True) + "\n" and whose line for row "M7-sfb-C1" has case "C1" and command equal to the cases file's command for that group; `--case-map "old=C9"` maps row "old" to "C9"; compare returns 0, prints exactly "comparison written\n" and writes its JSON with the same exact text rule; replies returns 0, prints exactly "replies written\n"; and `subprocess.run([sys.executable, "scripts/screenplay_trial_score.py", "compare", "--a", S, "--b", S, "--out", O2], cwd=repo root, env with PYTHONPATH as for the tests)` exits 0 and O2 exists.
- test_blind_sheet_exact (blind_sheet.py 40, 42, 46, 56, 57, 73, 74, 79 and R4): build_sheet with built rows and cases (9 cases, samples 1 and 2 per arm; rows of arm "a" case C1 carry "command": "Row command." and all others have no "command"): the sheet's lines are exactly the R4 layout; headings are "## Text 1" to "## Text 36" with no gap; the text whose key says arm a, case C1 shows "Command: Row command." (a row's own command wins) and others show their group's command; no line of the sheet contains "sfa", "sfb" or "m7-sf" even though the case ids hold them; main() with all options returns 0, prints exactly "blind sheet written\n", writes the sheet text equal to build_sheet's and the key text == json.dumps(key, indent=2, sort_keys=True) + "\n"; main() without --a, and without --b, raises SystemExit with code 2; a subprocess run of scripts/screenplay_trial_blind_sheet.py with all options exits 0 and writes both files.
- test_trial_driver_exact (step4_1c_trial_run.py 30, 31, 64): `trial_main(["--approval", A])` and `trial_main(["--arm", "a"])` each raise SystemExit with code 2 (argparse, before any approval or network check); with run_cue_proof faked to return {"stopped": "line limit reached", "requests": 2, "wall_mean_s": 1.5} the printed line is exactly '{"requests": 2, "stopped": "line limit reached", "wall_mean_s": 1.5}\n'.
Also tighten the old weak tests you touch: wherever an existing test uses a bare `pytest.raises(SystemExit)`, assert `.value.code == 2`.
Edit only: tests/test_screenplay_trial_harness.py, scripts/screenplay_trial_score.py and scripts/screenplay_trial_blind_sheet.py (R1 to R4 only), scripts/mutation_exemptions/sft2c.json (new). Leave scripts/mutation_exemptions/sft2b.json as it is. No other file.
'''
names = [
    "test_scorer_line_rules_exact",
    "test_compare_exact",
    "test_replies_markdown_exact",
    "test_scorer_cli_exact",
    "test_blind_sheet_exact",
    "test_trial_driver_exact",
]
CHECK = r'''bad=$(git status --porcelain -- data tests/golden .plans docs storygame packages scripts/step4_1c_trial_run.py scripts/mutation_exemptions/sft2b.json || true)
[ -z "$bad" ] || { echo "only the trial test file, the scorer, the blind sheet and sft2c.json may change: $bad"; exit 1; }
test -f scripts/mutation_exemptions/sft2c.json || { echo "scripts/mutation_exemptions/sft2c.json is missing"; exit 1; }
$PY - <<'EOF'
import json
entries = json.load(open("scripts/mutation_exemptions/sft2c.json"))
expected = {
    ("scripts/screenplay_trial_blind_sheet.py", '"-" in case'),
    ("scripts/screenplay_trial_score.py", 'row.get("records") or []'),
    ("scripts/screenplay_trial_score.py", "mapping or None"),
}
assert {(e["file"], e["text"]) for e in entries} == expected and len(entries) == 3, entries
assert all(set(e) == {"file", "text", "reason"} and e["reason"].strip() for e in entries), entries
print("exactly the three equivalent exemptions")
EOF
if grep -n "range(1, 10)" scripts/screenplay_trial_score.py; then echo "R1 not applied"; exit 1; fi
if grep -n 'split("=", 1)' scripts/screenplay_trial_score.py; then echo "R2 not applied"; exit 1; fi
if grep -n "blind sheet contains" scripts/screenplay_trial_blind_sheet.py; then echo "R4 not applied: the dead forbidden-word check is still there"; exit 1; fi
if grep -n -E "pytest.raises\(SystemExit\):" tests/test_screenplay_trial_harness.py; then echo "a bare SystemExit check is left: assert the exit code"; exit 1; fi
$PY - <<'EOF'
from scripts.screenplay_trial_blind_sheet import build_sheet

def rows(arm):
    return [{"case": f"M7-sf{arm}-C{c}", "sample": s, "published": f"Brandon's hand is shaking on her arm. {arm}{c}{s}"}
            for c in range(1, 10) for s in (1, 2)]

def cases(arm):
    return {"groups": [{"id": f"M7-sf{arm}-C{c}", "commands": [{"text": f"Command {c}."}]} for c in range(1, 10)]}

sheet, key = build_sheet(rows("a"), rows("b"), cases("a"), cases("b"), seed=7)
lines = sheet.split("\n")
assert lines[:4] == ["# Blind sheet: 1C, 36 texts", "", lines[2], ""] and lines[2], lines[:4]
assert lines[4:12] == ["## Text 1", "", lines[6], "", lines[8], "", "Grade (0 to 8):", ""], lines[4:12]
assert lines[6].startswith("Command: Command ") and lines[8].startswith("Brandon's hand is shaking on her arm."), lines[4:12]
assert sheet.endswith("Grade (0 to 8):\n") and not sheet.endswith("\n\n"), repr(sheet[-30:])
assert [line for line in lines if line.startswith("## Text ")] == [f"## Text {n}" for n in range(1, 37)]
assert not any(word in sheet for word in ("sfa", "sfb", "m7-sf")) and len(key["items"]) == 36
print("blind sheet probe passed")
EOF
$PY - <<'EOF'
import json
from pathlib import Path

from scripts import screenplay_trial_score as score
from storygame.story_package.loader import load_story_package

rows = [json.loads(x) for x in Path(".plans/new-game-plan/step4-run/live/lines-m7-1cd.jsonl").read_text().splitlines() if x.strip()]
case_map = {"M7-1cd-handoff-t3": "C1", "M7-1cd-call-t3": "C2", "M7-1cd-handoff-t5": "C3"}
result = score.score_rows(rows, case_map=case_map, not_known_yet=(), package=load_story_package(Path("data/stories/continuity-initiative")))
totals = result["totals"]
assert [totals[c]["granted"] for c in ("C1", "C2", "C3")] == [3, 3, 3], totals
assert totals["C1"]["plant"] + totals["C3"]["plant"] == 6 and totals["C3"]["near_miss"] == 3, totals
same = score.compare(result, result)
assert same["verdict"] == "go-candidate" and same["rule1"]["pass"] is True, same
print("m7-1cd rescore unchanged: 9 of 9, plant 6, near miss 3")
EOF
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 --durations=0 tests/test_screenplay_trial_harness.py > $W/out/durations.log 2>&1 || { tail -30 $W/out/durations.log; exit 1; }
slow=$(awk '/s call / { t=$1; sub(/s$/, "", t); if (t + 0 > 20) print }' $W/out/durations.log)
[ -z "$slow" ] || { echo "a test takes over 20 s: $slow"; exit 1; }
timeout 400 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { cat $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
timeout 600 ''' + SFT1_GATE_CMD.replace(".venv/bin/python", "$PY") + r''' > $W/out/sft1-gate.log 2>&1 || { grep -E "^(SURVIVED|ERROR)|^mutation gate|^baseline" $W/out/sft1-gate.log | head -20; echo "the SFT1 trial lines must still kill every mutant"; exit 1; }
grep -E "survived 0 of" $W/out/sft1-gate.log
set +e
timeout 1500 ''' + GATE_CMD.replace(".venv/bin/python", "$PY") + r''' > $W/out/sft2-gate.log 2>&1
gate_status=$?
set -e
grep -q "^baseline passed" $W/out/sft2-gate.log || { tail -20 $W/out/sft2-gate.log; echo "the gate baseline did not pass"; exit 1; }
if grep -E "^SURVIVED" $W/out/sft2-gate.log; then echo "every mutant of SFT2's lines must be killed (only the three listed equivalents are exempt)"; exit 1; fi
$PY - $W/out/sft2-gate.log <<'EOF'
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
[ "$gate_status" -le 2 ] || { tail -20 $W/out/sft2-gate.log; echo "the gate crashed"; exit 1; }
grep -E "^mutation gate" $W/out/sft2-gate.log
'''
allowed = ("^tests/test_screenplay_trial_harness\\.py$|^scripts/screenplay_trial_blind_sheet\\.py$"
           "|^scripts/screenplay_trial_score\\.py$|^scripts/mutation_exemptions/sft2c\\.json$")
m = manifest("sft2c", SPEC, CHECK, allowed, "No SURVIVED mutant in the trial scripts and harness lines (only three stated equivalents exempt; errors only on __main__ guards), the SFT1 trial lines still kill every mutant, the blind sheet renders each text as separate Markdown paragraphs, and the m7-1cd rescore still gives 9 of 9.", names, 5400, 16)
task = m["tasks"][0]
task["check"] = task["check"].replace("-le 1100 ] || { echo \"check took $((end-start)) s, budget 1100 s\"", "-le 2700 ] || { echo \"check took $((end-start)) s, budget 2700 s\"")
assert "budget 2700 s" in task["check"]
task["check_timeout_s"] = 3000
write("sft2c", m)
