import hashlib

from common import *
from sf_common import HEAD_CODE_DUMP

# SFT3: diagnostic for the 1C screenplay trial (owner-approved small diagnostic after the trial result in
# .plans/new-game-plan/screenplay-form-trial-results.md): B minus one list, on C6 only.
# Arm c = B without STANDING FACTS (proof m7-sfc); arm d = B without ALREADY SHOWN (proof m7-sfd).
#
# Cap decision (differs from the request as written, on purpose): the a/b ledgers already hold 194 requests and
# $0.189, so a cap of 40 / $0.05 that counted all four ledgers would refuse at once. The driver therefore counts
# the ledgers of the arm's own cap group: a and b count sfa+sfb (default 330 / $0.40, unchanged); c and d count
# sfc+sfd (default 40 / $0.05, the diagnostic bound, so forgetting the flags cannot overspend).
HEAD_BASE = "43e7f274"
NOT_KNOWN_YET = ["The number under the hooded woman's hood."]


def cases_json(arm, omit):
    group = {
        "id": f"M7-sf{arm}-C6",
        "cue": "nudge_follow",
        "story": "continuity-initiative",
        "scene": "1C",
        "prelude": ["Watch the ramp.", "Watch the ramp."],
        "expect_lines": [],
        "samples": 6,
        "line_rule": "own_line",
        "commands": [{"id": f"M7-sf{arm}-C6-command", "text": "Creep along the pallets to the last one."}],
        "request_form": "screenplay",
        "not_known_yet": list(NOT_KNOWN_YET),
        "omit": [omit],
    }
    return json.dumps({"version": 1, "proof": f"m7-sf{arm}", "groups": [group]}, indent=1, ensure_ascii=False) + "\n"


CASES_C = cases_json("c", "standing_facts")
CASES_D = cases_json("d", "already_shown")
SHA_C = hashlib.sha256(CASES_C.encode()).hexdigest()
SHA_D = hashlib.sha256(CASES_D.encode()).hexdigest()

CHANGED = "storygame/runtime/draft_screenplay.py storygame/runtime/draft_request.py storygame/runtime/step4_cues.py scripts/step4_1c_trial_run.py"
GATE_TESTS = "tests/test_screenplay_trial_omit.py tests/test_screenplay_trial_request.py tests/test_screenplay_trial_harness.py tests/test_step4_cues.py"
GATE_CMD = (f".venv/bin/python scripts/mutation_gate.py --base {HEAD_BASE} --paths {CHANGED} --tests {GATE_TESTS} "
            "--max-mutants 400 --jobs 8 --exempt scripts/mutation_exemptions/sft3.json")
FILES = ["storygame/runtime/draft_screenplay.py", "storygame/runtime/step4_cues.py", "scripts/step4_1c_trial_run.py"]

SPEC = r'''TASK SFT3 (owner-approved diagnostic for the 1C screenplay-form trial; free, no model or network call, NO approval file, no paid run). The trial's arm B (all three lists) failed the pallet command C6. To see which list causes it, add two diagnostic arms that send B minus one list on C6 only: arm c = B without STANDING FACTS (proof m7-sfc), arm d = B without ALREADY SHOWN (proof m7-sfd). Only this one Ringer run is going; any parallel pytest uses at most `-n 16` (PYTEST_XDIST_AUTO_NUM_WORKERS=16); use `-n 0` for targeted runs.

PART 1, the switch (storygame/runtime/draft_screenplay.py and storygame/runtime/draft_request.py):
- `ScreenplayForm` gains a second named field `omit: frozenset[str]` with default `frozenset()`.
- `screenplay_form(not_known_yet: Sequence[str], omit: Collection[str] = ())`: every item of omit must be one of "standing_facts", "already_shown", "not_known_yet", else raise ValueError(f"unknown screenplay list: {item!r}") BEFORE setting the context variable.
- In `_build_draft_payload`, a list whose key is in `form.omit` is not added to the payload, so its briefing lines are not sent either. Everything else is unchanged: the blocked-term checks still run on every standing fact and every not_known_yet line even when that list is omitted. With omit empty the payload is byte-identical to today.

PART 2, the cue harness (storygame/runtime/step4_cues.py `line_settings`): a screenplay group may hold an optional "omit" key, a list of strings, passed to `screenplay_form(not_known_yet, omit=...)`. Absent means (). A non-list, or an item that is not a string, raises ValueError("screenplay omit must be a list of strings"); an unknown name raises the ValueError from screenplay_form. omit is read only for screenplay groups; a group without request_form keeps today's behaviour.

PART 3, the cases. Write these two files BYTE FOR BYTE from Python (`open(path, "w", encoding="utf-8").write(TEXT)`, the exact text between the markers, which ends with one newline):
.plans/new-game-plan/step4-run/cases-m7-sfc.json, sha256 ''' + SHA_C + r''':
<<<CASES_C
''' + CASES_C + r'''CASES_C>>>
.plans/new-game-plan/step4-run/cases-m7-sfd.json, sha256 ''' + SHA_D + r''':
<<<CASES_D
''' + CASES_D + r'''CASES_D>>>
Then build the frozen first requests with these two commands (each on its own line, nothing after it):
.venv/bin/python -m storygame.runtime.step4_cues dry-run --cases .plans/new-game-plan/step4-run/cases-m7-sfc.json --out .plans/new-game-plan/step4-run/dry/m7-sfc
.venv/bin/python -m storygame.runtime.step4_cues dry-run --cases .plans/new-game-plan/step4-run/cases-m7-sfd.json --out .plans/new-game-plan/step4-run/dry/m7-sfd
Each summary.json must show "lines": 6, "missing_line": [] and "setup_failures": []. Pin both payload files exactly as the m7-sfa and m7-sfb records were pinned: append ".plans/new-game-plan/step4-run/dry/m7-sfc/payloads.jsonl" and ".plans/new-game-plan/step4-run/dry/m7-sfd/payloads.jsonl" to the END of `PROOF_RECORDS` in storygame/runtime/sync_derived.py, add both with their sha256 to .plans/new-game-plan/step4-run/frozen-sha256.json (`json.dumps(value, indent=2, sort_keys=True) + "\n"`; no other entry changes), and append both to the `expected` tuple of tests/test_sync_derived.py::test_every_proof_record_is_pinned_in_frozen_sha256. `.venv/bin/python -m storygame.runtime.sync_derived --check` must be clean.

PART 4, the driver (scripts/step4_1c_trial_run.py):
- `--arm` accepts a, b, c, d (proof "m7-sf" + arm; cases and dry payloads by the same name, as today).
- Cap groups: a module constant `CAP_GROUPS = {"a": ("m7-sfa", "m7-sfb"), "b": ("m7-sfa", "m7-sfb"), "c": ("m7-sfc", "m7-sfd"), "d": ("m7-sfc", "m7-sfd")}` and `CAP_DEFAULTS = {"a": (330, 0.40), "b": (330, 0.40), "c": (40, 0.05), "d": (40, 0.05)}`. `trial_remaining(live_dir, cap_requests, cap_usd, proofs=("m7-sfa", "m7-sfb"))` counts the ledgers of the given proofs only (the a/b ledgers already hold 194 requests, so counting them against the diagnostic's 40 would refuse at once). `--cap-requests` and `--cap-usd` default to None, meaning the arm's CAP_DEFAULTS; given values override them. The driver calls trial_remaining with the arm's CAP_GROUPS proofs. Everything else (approval first, then cap, then CLOUDFLARE_WORKER_URL; smoke = line_limit 1; resume) is unchanged.
- Update the docstring: the diagnostic commands are `--arm c --smoke --cap-requests 40 --cap-usd 0.05`, `--arm d --smoke ...`, then `--arm c --resume ...`, `--arm d --resume ...`; the owner's approval file must name m7-sfc and m7-sfd (the existing one names only m7-sfa and m7-sfb; do not create or edit any approval file).

OLD TESTS you may change: tests/test_screenplay_trial_harness.py line ~310 uses `--arm c` as the invalid arm; change it to `--arm e` (still exit code 2). tests/test_sync_derived.py's proof tuple (above). No other existing test changes.

EXACT NEW TESTS (names exact) in a NEW file tests/test_screenplay_trial_omit.py; add its row to tests/shard_durations.json with its measured seconds. Build 1C states with storygame.runtime.step4_cues._prepare on a group with prelude ["Watch the ramp.", "Watch the ramp."], then run_draft_line with no line_index and a model returning `_final_reply(request, group)` (copy the `_request` helper pattern of tests/test_screenplay_trial_request.py). Write the tests FIRST, see each fail on its assertion, then run the gate below and make sure every mutant of the lines you changed dies; say which test kills which mutant group. Each test under 10 s.
- test_omit_drops_exactly_one_list_and_its_briefing: for each name in ("standing_facts", "already_shown", "not_known_yet"): the payload built inside screenplay_form(NK, omit=[name]) equals the full B payload (screenplay_form(NK)) with that key removed and with exactly that key's BRIEFING_LINES removed from "instructions"; the other two keys and their briefing lines are present and equal; rendered user text equals B's user text minus exactly the heading line and its "- " item lines; the rendered system equals B's minus exactly those briefing lines. With omit=["standing_facts", "already_shown", "not_known_yet"] none of the three keys and none of the six briefing lines is present, and the payload equals the switch-off payload exactly.
- test_omit_default_is_byte_identical: the payload inside screenplay_form(NK) equals the payload inside screenplay_form(NK, omit=()) and inside screenplay_form(NK, omit=frozenset()); SCREENPLAY_FORM.get().omit == frozenset() inside screenplay_form(NK); the dataclass is frozen (assigning omit raises FrozenInstanceError).
- test_omit_rejects_unknown_names_and_keeps_blocked_checks: screenplay_form(NK, omit=["outline"]) raises ValueError == "unknown screenplay list: 'outline'" and SCREENPLAY_FORM.get() is None afterwards (nothing was set); building inside screenplay_form(["Whether the blanket numbers run in order."], omit=["not_known_yet"]) still raises ValueError containing "numbers run in order"; with monkeypatch making `storygame.runtime.draft_request.blocked_terms_for_scene` return frozenset({"water pallets"}) and omit=["standing_facts"] it still raises ValueError == "standing fact contains a blocked term: 'water pallets'".
- test_line_settings_passes_omit_through: line_settings on a screenplay group with "omit": ["standing_facts"] yields a context inside which SCREENPLAY_FORM.get().omit == frozenset({"standing_facts"}) and not_known_yet == tuple(NK); with no "omit" key, omit == frozenset(); "omit": "standing_facts" (a string) and "omit": [3] each raise ValueError == "screenplay omit must be a list of strings"; "omit": ["x"] raises ValueError == "unknown screenplay list: 'x'"; a group without request_form but with "omit" gives contextlib.nullcontext-like behaviour (SCREENPLAY_FORM.get() is None inside).
- test_diagnostic_requests_are_b_minus_one_list: read dry/m7-sfb/payloads.jsonl (the row with case "M7-sfb-C6", sample 1) and dry/m7-sfc and dry/m7-sfd (case "M7-sfc-C6"/"M7-sfd-C6", samples 1..6, 6 rows each): every sfc row's user lines == sfb's user lines minus the "STANDING FACTS:" heading and its item lines (the "- " lines right after it, stopping before the first "- Known: " line or the first line not starting with "- "), and its system lines == sfb's minus exactly the one standing-facts briefing line; every sfd row's user lines == sfb's minus the "ALREADY SHOWN:" heading and its item lines, and its system == sfb's minus exactly the two already-shown briefing lines; the cases files have the sha256 given above; both payload paths are in sync_derived.PROOF_RECORDS and their frozen-sha256 entries match.
- test_driver_diagnostic_arms_and_cap_groups: with run_cue_proof and live_transport monkeypatched to fakes that record arguments (return {"stopped": None, "requests": 0, "wall_mean_s": 0.0}), CLOUDFLARE_WORKER_URL set to a dummy, an approval file holding "m7-sfa m7-sfb m7-sfc m7-sfd", and a tmp live dir with ledger-m7-sfa.jsonl of 100 rows at 0.001, ledger-m7-sfb.jsonl of 94 rows at 0.001 and ledger-m7-sfc.jsonl of 5 rows at 0.002: main(["--arm", "c", "--smoke", "--approval", A, "--live-dir", L]) calls run_cue_proof with proof "m7-sfc", line_limit 1, max_requests == 35, max_usd == pytest.approx(0.04), cases_path ending "cases-m7-sfc.json"; main with "--arm", "d", "--resume", "--cap-requests", "6", "--cap-usd", "0.02" gives proof "m7-sfd", resume True, line_limit None, max_requests == 1, max_usd == pytest.approx(0.01); main with "--arm", "a" gives max_requests == 136 and max_usd == pytest.approx(0.206) (330/0.40 minus the a/b ledgers only); with --arm d and --cap-requests 5 it exits 2 printing exactly "trial cap reached" and run_cue_proof is not called; trial_remaining(L, 40, 0.05, ("m7-sfc", "m7-sfd")) == (35, pytest.approx(0.04)); trial_remaining(L, 330, 0.4) counts only sfa and sfb; an approval file naming only "m7-sfa m7-sfb" makes --arm c exit 2 with a message containing "m7-sfc".

THE GATE (one command line; mutates every line you change against SFT3's base commit):
''' + GATE_CMD + r'''
Create scripts/mutation_exemptions/sft3.json as `[]`. The goal is zero survivors with NO exemption; add an entry ({"file", "text", "reason"}) only for a mutant that truly cannot change behaviour, at most 3, and name each in your final message. ERRORs "pytest exited 3" on an `if __name__ == "__main__":` line are expected and allowed; no other ERROR.
Edit only: storygame/runtime/draft_screenplay.py, storygame/runtime/draft_request.py, storygame/runtime/step4_cues.py, storygame/runtime/sync_derived.py, scripts/step4_1c_trial_run.py, tests/test_screenplay_trial_omit.py (new), tests/shard_durations.json, tests/test_screenplay_trial_harness.py (the one --arm line), tests/test_sync_derived.py (the tuple), scripts/mutation_exemptions/sft3.json (new), .plans/new-game-plan/step4-run/cases-m7-sfc.json and cases-m7-sfd.json (new, byte for byte), .plans/new-game-plan/step4-run/dry/m7-sfc/ and dry/m7-sfd/ (payloads.jsonl and summary.json from the dry run) and .plans/new-game-plan/step4-run/frozen-sha256.json (two new entries only). No story, doc, approval, live-run or other .plans file.
''' + "\n" + impact(FILES, ["screenplay_form", "line_settings", "trial_remaining", "PROOF_RECORDS"])
names = [
    "test_omit_drops_exactly_one_list_and_its_briefing",
    "test_omit_default_is_byte_identical",
    "test_omit_rejects_unknown_names_and_keeps_blocked_checks",
    "test_line_settings_passes_omit_through",
    "test_diagnostic_requests_are_b_minus_one_list",
    "test_driver_diagnostic_arms_and_cap_groups",
]
CHECK = r'''bad=$(git status --porcelain -- data tests/golden docs .plans/new-game-plan/step4-run/live .plans/new-game-plan/step4-run/approval-m7-sf.txt || true)
[ -z "$bad" ] || { echo "no story, golden, doc, live-run or approval file may change: $bad"; exit 1; }
approvals=$(git status --porcelain --untracked-files=all | awk '{print $NF}' | grep -i approval || true)
[ -z "$approvals" ] || { echo "no approval file may be created: $approvals"; exit 1; }
grep -q '"tests/test_screenplay_trial_omit.py"' tests/shard_durations.json || { echo "the new test file needs its shard_durations row"; exit 1; }
echo "''' + SHA_C + r'''  .plans/new-game-plan/step4-run/cases-m7-sfc.json" > $W/out/cases.sha
echo "''' + SHA_D + r'''  .plans/new-game-plan/step4-run/cases-m7-sfd.json" >> $W/out/cases.sha
sha256sum -c $W/out/cases.sha || { echo "the cases files must be written byte for byte as given"; exit 1; }
for p in m7-sfa m7-sfb m7-1c m7-1cb m7-1cc m7-1cd m7-lighthouse m7-nudge m6-cuemove; do git diff --quiet HEAD -- $R/dry/$p || { echo "proof record $p changed"; exit 1; }; done
''' + DRY_SAME + r'''$PY -m storygame.runtime.step4_cues dry-run --cases $R/cases-m7-sfa.json --out $W/out/sfa > $W/out/sfa.log 2>&1 || { tail -20 $W/out/sfa.log; exit 1; }
$PY -m storygame.runtime.step4_cues dry-run --cases $R/cases-m7-sfb.json --out $W/out/sfb > $W/out/sfb.log 2>&1 || { tail -20 $W/out/sfb.log; exit 1; }
cmp $W/out/sfa/payloads.jsonl $R/dry/m7-sfa/payloads.jsonl || { echo "arm A requests changed: the default switch must stay byte-identical"; exit 1; }
cmp $W/out/sfb/payloads.jsonl $R/dry/m7-sfb/payloads.jsonl || { echo "arm B requests changed: omit=() must stay byte-identical"; exit 1; }
$PY -m storygame.runtime.step4_cues dry-run --cases $R/cases-m7-sfc.json --out $W/out/sfc > $W/out/sfc.log 2>&1 || { tail -20 $W/out/sfc.log; exit 1; }
$PY -m storygame.runtime.step4_cues dry-run --cases $R/cases-m7-sfd.json --out $W/out/sfd > $W/out/sfd.log 2>&1 || { tail -20 $W/out/sfd.log; exit 1; }
cmp $W/out/sfc/payloads.jsonl $R/dry/m7-sfc/payloads.jsonl || { echo "committed m7-sfc requests differ from a rebuild"; exit 1; }
cmp $W/out/sfd/payloads.jsonl $R/dry/m7-sfd/payloads.jsonl || { echo "committed m7-sfd requests differ from a rebuild"; exit 1; }
$PY - <<'EOF'
import hashlib
import json
from pathlib import Path

R = Path(".plans/new-game-plan/step4-run")
BRIEF = {
    "STANDING FACTS:": ["STANDING FACTS are true in this scene now. Use them as background."],
    "ALREADY SHOWN:": ["ALREADY SHOWN is what the player has already read. Do not tell it again.", "Do not retell it in other words."],
}


def rows(proof):
    return [json.loads(x) for x in (R / f"dry/{proof}/payloads.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]


def without_block(lines, heading):
    assert heading in lines, heading
    start = lines.index(heading)
    end = start + 1
    while end < len(lines) and lines[end].startswith("- ") and not lines[end].startswith("- Known: "):
        end += 1
    assert end > start + 1, f"{heading} had no items"
    return lines[:start] + lines[end:]


b = next(r for r in rows("m7-sfb") if r["case"] == "M7-sfb-C6" and r["sample"] == 1)
for proof, heading in (("m7-sfc", "STANDING FACTS:"), ("m7-sfd", "ALREADY SHOWN:")):
    got = rows(proof)
    assert len(got) == 6 and {r["sample"] for r in got} == set(range(1, 7)), (proof, len(got))
    for row in got:
        assert row["user"].split("\n") == without_block(b["user"].split("\n"), heading), (proof, row["sample"])
        system = b["system"].split("\n")
        for line in BRIEF[heading]:
            system.remove(line)
        assert row["system"].split("\n") == system, (proof, row["sample"])
        assert heading not in row["user"]
    frozen = json.loads((R / "frozen-sha256.json").read_text(encoding="utf-8"))
    path = f".plans/new-game-plan/step4-run/dry/{proof}/payloads.jsonl"
    assert frozen[path] == hashlib.sha256(Path(path).read_bytes()).hexdigest(), path
print("each diagnostic request is B's C6 request minus exactly one list and its briefing lines")
EOF
timeout 400 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { cat $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
''' + HEAD_CODE_DUMP + r'''timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 --durations=0 tests/test_screenplay_trial_omit.py > $W/out/durations.log 2>&1 || { tail -30 $W/out/durations.log; exit 1; }
slow=$(awk '/s call / { t=$1; sub(/s$/, "", t); if (t + 0 > 20) print }' $W/out/durations.log)
[ -z "$slow" ] || { echo "a new test takes over 20 s: $slow"; exit 1; }
test -f scripts/mutation_exemptions/sft3.json || { echo "scripts/mutation_exemptions/sft3.json is missing"; exit 1; }
$PY - <<'EOF'
import json
entries = json.load(open("scripts/mutation_exemptions/sft3.json"))
assert isinstance(entries, list) and len(entries) <= 3, "at most 3 exemptions"
for entry in entries:
    assert set(entry) == {"file", "text", "reason"} and entry["reason"].strip(), entry
    for word in ("omit", "cap", "max_", "smoke", "proof"):
        assert word not in entry["text"], (word, entry)
    print("EXEMPTION", entry["file"], repr(entry["text"]), "-", entry["reason"])
print(f"{len(entries)} exemptions")
EOF
set +e
timeout 1500 ''' + GATE_CMD.replace(".venv/bin/python", "$PY") + r''' > $W/out/sft3-gate.log 2>&1
gate_status=$?
set -e
grep -q "^baseline passed" $W/out/sft3-gate.log || { tail -20 $W/out/sft3-gate.log; echo "the gate baseline did not pass"; exit 1; }
if grep -E "^SURVIVED" $W/out/sft3-gate.log; then echo "every mutant of the changed lines must be killed"; exit 1; fi
$PY - $W/out/sft3-gate.log <<'EOF'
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
[ "$gate_status" -le 2 ] || { tail -20 $W/out/sft3-gate.log; echo "the gate crashed"; exit 1; }
grep -E "^mutation gate" $W/out/sft3-gate.log
'''
allowed = ("^storygame/runtime/draft_screenplay\\.py$|^storygame/runtime/draft_request\\.py$|^storygame/runtime/step4_cues\\.py$"
           "|^storygame/runtime/sync_derived\\.py$|^scripts/step4_1c_trial_run\\.py$|^tests/test_screenplay_trial_omit\\.py$"
           "|^tests/shard_durations\\.json$|^tests/test_screenplay_trial_harness\\.py$|^tests/test_sync_derived\\.py$"
           "|^scripts/mutation_exemptions/sft3\\.json$|^\\.plans/new-game-plan/step4-run/cases-m7-sf[cd]\\.json$"
           "|^\\.plans/new-game-plan/step4-run/dry/m7-sf[cd]/(payloads\\.jsonl|summary\\.json)$"
           "|^\\.plans/new-game-plan/step4-run/frozen-sha256\\.json$")
m = manifest("sft3", SPEC, CHECK, allowed, "screenplay_form can omit named lists (default byte-identical: arms A and B rebuild unchanged), the harness passes a cases-file omit through, arms c and d (B minus STANDING FACTS, B minus ALREADY SHOWN) have byte-for-byte cases and pinned frozen C6 requests that equal B's minus exactly one list and its briefing lines, the driver runs c and d under their own capped ledger group, and every mutant of the changed lines dies.", names, 5400, 16)
task = m["tasks"][0]
task["check"] = task["check"].replace("-le 1100 ] || { echo \"check took $((end-start)) s, budget 1100 s\"", "-le 2700 ] || { echo \"check took $((end-start)) s, budget 2700 s\"")
assert "budget 2700 s" in task["check"]
task["check_timeout_s"] = 3000
write("sft3", m)
