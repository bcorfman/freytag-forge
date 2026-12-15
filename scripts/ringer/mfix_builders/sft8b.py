from common import *

# SFT8b: kill the 10 mutation survivors left in scripts/screenplay_replay_audit.py by SFT8 (WIP commit 1d877c4b).
# Survivors (from the SFT8 run's check tail): line 36 `exact.exists()` (dead: for every existing proof name the
# fallback path is the same file), lines 71-73 the discovery_denied allowance in classify (7 mutants: untested),
# line 93 `group and any(...)` (2 mutants: untested). The gate runs on EVERY mutant of the file against the commit
# before SFT8 (15c34386); 41 mutants today.
BASE = "15c34386"
GATE_CMD = (f".venv/bin/python scripts/mutation_gate.py --base {BASE} --paths scripts/screenplay_replay_audit.py "
            "--tests tests/test_screenplay_replay_audit.py --max-mutants 400 --jobs 8 "
            "--exempt scripts/mutation_exemptions/sft8b.json")
OUT = ".plans/new-game-plan/step4-run/screenplay-allscenes/replay.md"

SPEC = r'''TASK SFT8B (follow-up to SFT8; free, no model or network call). scripts/screenplay_replay_audit.py works (replay: 1393 rows, 695 same, 18 improved, 0 changed) but its mutation gate left 10 survivors. Kill every one with exact assertions, and remove one piece of dead code. Behaviour and the committed replay report must not change. Only this one Ringer run is going; `-n 0` for targeted runs. Do NOT touch storygame/ or packages/.

THE GATE (one command line; it mutates EVERY line SFT8 added to the script, not a sample):
''' + GATE_CMD + r'''
Today it reports these survivors (line numbers are HEAD's):
- 36 condition-false `exact.exists()`: dead code. For every proof name in the live folder the fallback path names the same file (or a "-before"/"-1-" name has no exact file). Simplify `_cases_path` so cue proofs always use `STEP4 / f"cases-{base}.json"` where base strips "-1-..." and "-before..." as today; keep the gate_s/m3/m4/m8 branch. Replay results must not change.
- 71, 72, 73 (7 mutants): the allowance in `classify` that lets an on-record keep a "discovery_denied" refusal when the off-record at the same index has it too. It is untested.
- 93 (2 mutants): `group and any(...)` in `_find_case` for gate_s/m3/m4/m8. Untested for a missing group and for a group that lacks the command.

EXACT NEW TESTS (names exact) in the EXISTING file tests/test_screenplay_replay_audit.py (no shard row change). Write them first; run the gate after; every assertion exact.
- test_classify_discovery_denied_allowance: built summaries, each record {"outcome", "stop", "refusals", "dropped_moves", "changes", "committed_facts", "text"}:
  - off [rejected, refusals ["name_not_available", "discovery_denied"]], on [committed, refusals ["discovery_denied"], one dropped move] -> "improved";
  - the same but off without "discovery_denied" (refusals ["name_not_available"]) -> "changed";
  - the same but on's refusals ["out_of_reach"] -> "changed";
  - off with one record and on with two records, the dropped move in on[0] committed with no refusals, on[1] committed with refusals ["discovery_denied"] -> "changed" (no off-record at index 1);
  - the same with off given a second record carrying "discovery_denied" -> "improved";
  - on [committed, refusals [], one dropped move] with off [rejected, ["move_refused"]] -> "improved" (no allowance needed).
- test_cases_path_mapping: _cases_path("gate_s"), ("m3"), ("m4"), ("m8") -> STEP4 / "cases.json"; ("m7-sfa") -> STEP4 / "cases-m7-sfa.json"; ("m7-before-rename") -> STEP4 / "cases-m7.json"; ("m6-1-before-audit") -> STEP4 / "cases-m6.json"; ("m6-cuemove") -> STEP4 / "cases-m6-cuemove.json".
- test_find_case_group_checks: monkeypatch `_cases_path` to a tmp cases.json holding {"gate_s": [{"id": "G1", "commands": [{"id": "x-1", "text": "a"}]}, {"id": "G2", "commands": [{"id": "y-1", "text": "b"}]}], "m3": {"id": "M3", "commands": [{"id": "z-1", "text": "c"}]}, "m8": null}: _find_case("gate_s", {"case": "y-1"}) returns the G2 group and its command {"id": "y-1", "text": "b"}; _find_case("gate_s", {"case": "nope"}) is None; _find_case("m3", {"case": "z-1"}) returns the M3 group and its command; _find_case("m8", {"case": "z-1"}) is None (no m8 group); _find_case("m4", {"case": "z-1"}) is None (no m4 key).
Also make sure the existing tests keep passing, and re-run the script to confirm the committed report ''' + OUT + r''' is byte-identical (it must not change).
Create scripts/mutation_exemptions/sft8b.json as `[]`. An entry is allowed ONLY for the launcher guard: {"file": "scripts/screenplay_replay_audit.py", "text": "__name__ == \"__main__\"", "reason": "..."} or the `raise SystemExit(main())` line, keyed by file and text; nothing else may be exempt. ERRORs "pytest exited 3" on the `if __name__ == "__main__":` line are allowed; no other ERROR. The gate must report zero survivors.
Edit only: scripts/screenplay_replay_audit.py, tests/test_screenplay_replay_audit.py, scripts/mutation_exemptions/sft8b.json (new).
'''
names = ["test_classify_discovery_denied_allowance", "test_cases_path_mapping", "test_find_case_group_checks"]
CHECK = r'''bad=$(git status --porcelain --untracked-files=all -- data tests/golden docs storygame packages .plans tests/shard_durations.json || true)
[ -z "$bad" ] || { echo "only the replay script, its test file and sft8b.json may change: $bad"; exit 1; }
if grep -n "exact.exists" scripts/screenplay_replay_audit.py; then echo "the dead exists() branch is still there"; exit 1; fi
test -f scripts/mutation_exemptions/sft8b.json || { echo "scripts/mutation_exemptions/sft8b.json is missing"; exit 1; }
$PY - <<'EOF'
import json
entries = json.load(open("scripts/mutation_exemptions/sft8b.json"))
allowed = {'__name__ == "__main__"', "raise SystemExit(main())"}
assert isinstance(entries, list) and len(entries) <= 2, entries
for entry in entries:
    assert set(entry) == {"file", "text", "reason"} and entry["reason"].strip(), entry
    assert entry["file"] == "scripts/screenplay_replay_audit.py" and entry["text"] in allowed, entry
print(len(entries), "launcher-only exemptions")
EOF
timeout 1500 $PY scripts/screenplay_replay_audit.py --out $W/out/replay.md > $W/out/replay.log 2>&1 || { tail -20 $W/out/replay.log; echo "the replay found a changed result or failed"; exit 1; }
cmp $W/out/replay.md ''' + OUT + r''' || { echo "the replay report changed: behaviour must stay the same"; exit 1; }
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 0 --durations=0 tests/test_screenplay_replay_audit.py > $W/out/durations.log 2>&1 || { tail -30 $W/out/durations.log; exit 1; }
slow=$(awk '/s call / { t=$1; sub(/s$/, "", t); if (t + 0 > 20) print }' $W/out/durations.log)
[ -z "$slow" ] || { echo "a test takes over 20 s: $slow"; exit 1; }
set +e
timeout 1500 ''' + GATE_CMD.replace(".venv/bin/python", "$PY") + r''' > $W/out/sft8b-gate.log 2>&1
gate_status=$?
set -e
grep -q "^baseline passed" $W/out/sft8b-gate.log || { tail -20 $W/out/sft8b-gate.log; echo "the gate baseline did not pass"; exit 1; }
if grep -q "^sampled " $W/out/sft8b-gate.log; then grep "^sampled " $W/out/sft8b-gate.log; echo "the gate sampled: it must cover every mutant"; exit 1; fi
if grep -E "^SURVIVED" $W/out/sft8b-gate.log; then echo "every mutant of the replay script must die"; exit 1; fi
$PY - $W/out/sft8b-gate.log <<'EOF'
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
[ "$gate_status" -le 2 ] || { tail -20 $W/out/sft8b-gate.log; echo "the gate crashed"; exit 1; }
grep -E "^mutation gate" $W/out/sft8b-gate.log
'''
allowed = "^scripts/screenplay_replay_audit\\.py$|^tests/test_screenplay_replay_audit\\.py$|^scripts/mutation_exemptions/sft8b\\.json$"
m = manifest("sft8b", SPEC, CHECK, allowed, "Every mutant of scripts/screenplay_replay_audit.py (the full file, not a sample) dies or is a launcher-guard exemption; the dead exists() branch is gone; the committed replay report is byte-identical.", names, 5400, 16)
task = m["tasks"][0]
task["check"] = task["check"].replace("-le 1100 ] || { echo \"check took $((end-start)) s, budget 1100 s\"", "-le 2700 ] || { echo \"check took $((end-start)) s, budget 2700 s\"")
assert "budget 2700 s" in task["check"]
task["check_timeout_s"] = 3000
write("sft8b", m)
