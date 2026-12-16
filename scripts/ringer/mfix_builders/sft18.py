import hashlib

from common import *

# SFT18 (owner, 2026-12-15): the paid-run driver for the ADOPTED request form. SFT14 deleted the trial driver, scorer
# and the cue harness options (line_rule own_line, groups, line_limit, caps) together with the switch. The adopted
# form needs the same measurement (1C, nine cases, 6 samples each, every test command on its own line), so those
# pieces come back WITHOUT the switch: no request_form, omit, briefing_omit, not_known_yet group keys. The old code
# is in git at TRIAL = c9006777^.
REPO_RUN = REPO + "/.plans/new-game-plan/step4-run"
APPROVAL_TEXT = ("Owner approval for the 1C adopted-form check (2026-12-15): proof m7-sfp (the adopted request form with "
                 "NOT KNOWN YET, all nine 1C cases, 6 samples each, 54 lines, cap 130 requests / $0.13). The owner "
                 "approved whatever budget is needed (2026-12-15).")


def cases_json():
    data = json.load(open(f"{REPO_RUN}/cases-m7-sfm.json", encoding="utf-8"))
    groups = []
    for source in data["groups"]:
        case = source["id"].rsplit("-", 1)[1]
        group = {k: v for k, v in source.items() if k not in ("omit", "request_form", "not_known_yet", "briefing_omit")}
        group["id"] = f"M7-sfp-{case}"
        group["commands"] = [{"id": f"M7-sfp-{case}-command", "text": source["commands"][0]["text"]}]
        groups.append(group)
    return json.dumps({"version": 1, "proof": "m7-sfp", "groups": groups}, indent=1, ensure_ascii=False) + "\n"


CASES_P = cases_json()
SHA_P = hashlib.sha256(CASES_P.encode()).hexdigest()

SPEC = r'''TASK SFT18 (the paid-run driver, scorer and cue-harness options for the adopted request form; free, no model or network call, NO approval file, no paid run). Only this one Ringer run is going; `-n 0` for targeted runs.

BACKGROUND. The request now always carries STANDING FACTS, ALREADY SHOWN and NOT KNOWN YET (HEAD). To measure it on scene 1C the old trial machinery is needed again, without its switch. It lives in git at the commit before it was retired: read files with `git show c9006777^:<path>`, and the retirement itself with `git diff c9006777 c9006777^ -- <path>` (read backwards it is the old code).

PART 1, cue harness options (storygame/runtime/step4_cues.py and storygame/runtime/step4_live_cues.py): restore from the retirement diff, with NO request-form part:
- `line_settings(group, sample) -> int` in step4_cues.py: `line_rule` absent -> `sample`; "own_line" -> `len(group.get("prelude", ())) + 1`; any other value -> ValueError(f"unknown line_rule: {rule!r}"). Both `_run_line` functions call it for `line_index=`.
- `run_cue_proof` in step4_live_cues.py again takes `max_requests`, `max_usd`, `line_limit`, `groups` (the group-name filter with RefusedToStart(f"unknown group: {name}") for an unknown name), exactly as the retired code did.
Group keys `request_form`, `omit`, `briefing_omit`, `not_known_yet` do not exist any more: an unknown group key is ignored as it is today.

PART 2, the cases. Write .plans/new-game-plan/step4-run/cases-m7-sfp.json BYTE FOR BYTE from Python (`open(path, "w", encoding="utf-8").write(TEXT)`, the exact text between the markers, which ends with one newline), sha256 ''' + SHA_P + r''':
<<<CASES_P
''' + CASES_P + r'''CASES_P>>>
Build the frozen first requests (one command, on its own line, nothing after it):
.venv/bin/python -m storygame.runtime.step4_cues dry-run --cases .plans/new-game-plan/step4-run/cases-m7-sfp.json --out .plans/new-game-plan/step4-run/dry/m7-sfp
summary.json must say "lines": 54, "missing_line": [], "setup_failures": []. Pin the payload file as the other m7-sf proofs are pinned: append it to the END of PROOF_RECORDS (storygame/runtime/sync_derived.py), add its sha256 to frozen-sha256.json (`json.dumps(value, indent=2, sort_keys=True) + "\n"`, no other entry changes) and to the expected tuple of tests/test_sync_derived.py::test_every_proof_record_is_pinned_in_frozen_sha256. `sync_derived --check` must be clean. Every row must carry `not_known_yet` (nobody knows the three 1C lines at the scene's first command... check that each row's payload holds "standing_facts" and "not_known_yet" lists; report which cases lack "already_shown").

PART 3, the driver (scripts/step4_1c_trial_run.py): restore it from `c9006777^` and trim it to ONE arm: `--arm` accepts only "p"; proof "m7-sfp"; cap default (130, 0.13); keep `--approval`, `--live-dir`, `--resume`, `--smoke` (line_limit 1), `--cap-requests`, `--cap-usd`, `--groups`; keep `trial_remaining`; remove the shared TRIAL_CEILING and TRIAL_PROOFS (the owner lifted the ceiling; each proof has its own cap only) and every other arm. "cap reached" prints exactly "trial cap reached". Docstring: the commands `--arm p --smoke`, `--arm p --resume --groups C5`, `--arm p --resume`, and the approval file text (do not create it): "''' + APPROVAL_TEXT + r'''".

PART 4, the scorer: restore scripts/screenplay_trial_score.py from `c9006777^` UNCHANGED except what no longer exists (it imports blocked_terms_for_scene and contains_blocked from draft_screenplay: they exist again; keep its `score`, `compare` and `replies` commands). The blind sheet script and the sweep scorer are NOT restored.

PART 5, tests. Port, do not invent: read `git show c9006777^:tests/test_screenplay_trial_harness.py` and `git show c9006777^:tests/test_screenplay_trial_sweep.py` and write three files with these EXACT test names, each ported from the old test of the same meaning (drop every use of SCREENPLAY_FORM, request_form, omit and the shared ceiling; the arm is "p"):
- tests/test_cue_line_rule.py: test_own_line_rule_puts_every_sample_on_a_fresh_line, test_default_line_rule_is_the_sample_number, test_an_unknown_line_rule_is_refused, test_run_cue_proof_honours_line_limit_cap_groups_and_resume
- tests/test_adopted_trial_score.py: test_scorer_committed_needs_outcome_stop_and_no_refusals, test_scorer_case_and_record_fallbacks, test_scorer_handoff_plant_and_near_miss_need_every_part, test_compare_rules_each_need_every_part, test_replies_markdown_lists_flags_or_none, test_scorer_flags_each_rule_on_built_lines, test_scorer_cli_writes_each_output_and_exits_cleanly, test_compare_applies_rules_one_to_six, test_scorer_line_rules_exact, test_compare_exact, test_replies_markdown_exact, test_scorer_cli_exact
- tests/test_adopted_trial_driver.py: test_driver_passes_smoke_resume_groups_and_the_cap, test_driver_refuses_without_approval_and_counts_the_cap, test_cases_and_frozen_requests_carry_the_three_lists, test_driver_exact
The old scorer test that rescored the recorded m7-1cd lines (`test_scorer_rescores_m7_1cd_to_nine_grants`) is not ported. Add the three files' rows to tests/shard_durations.json with measured seconds. Each test under 10 s (report any over).

THE GATE: run it once, as the check does, against the files you changed (mutation gate on `scripts/step4_1c_trial_run.py scripts/screenplay_trial_score.py storygame/runtime/step4_cues.py storygame/runtime/step4_live_cues.py storygame/runtime/sync_derived.py`). Zero survivors; an exemption is allowed only for a launcher-guard line (`__name__ == "__main__"` or `raise SystemExit(main())`), keyed by file and text, with a reason, in scripts/mutation_exemptions/sft18.json (create it as `[]` if none needed).
Edit only the files named here. Never touch data/stories, docs or scripts/ringer.
'''
names = ["test_own_line_rule_puts_every_sample_on_a_fresh_line", "test_default_line_rule_is_the_sample_number",
         "test_an_unknown_line_rule_is_refused", "test_run_cue_proof_honours_line_limit_cap_groups_and_resume",
         "test_scorer_committed_needs_outcome_stop_and_no_refusals", "test_scorer_case_and_record_fallbacks",
         "test_scorer_handoff_plant_and_near_miss_need_every_part", "test_compare_rules_each_need_every_part",
         "test_replies_markdown_lists_flags_or_none", "test_scorer_flags_each_rule_on_built_lines",
         "test_scorer_cli_writes_each_output_and_exits_cleanly", "test_compare_applies_rules_one_to_six",
         "test_scorer_line_rules_exact", "test_compare_exact", "test_replies_markdown_exact", "test_scorer_cli_exact",
         "test_driver_passes_smoke_resume_groups_and_the_cap", "test_driver_refuses_without_approval_and_counts_the_cap",
         "test_cases_and_frozen_requests_carry_the_three_lists", "test_driver_exact"]
CHECK = r'''bad=$(git status --porcelain -- data tests/golden docs storygame/runtime/draft_request.py storygame/runtime/draft_screenplay.py storygame/runtime/draft_wire.py .plans/new-game-plan/step4-run/live scripts/ringer || true)
[ -z "$bad" ] || { echo "no story, doc, request or live-run file may change: $bad"; exit 1; }
approvals=$(git status --porcelain --untracked-files=all | awk '{print $NF}' | grep -i approval || true)
[ -z "$approvals" ] || { echo "no approval file may be created: $approvals"; exit 1; }
for f in tests/test_cue_line_rule.py tests/test_adopted_trial_score.py tests/test_adopted_trial_driver.py; do grep -q "\"$f\"" tests/shard_durations.json || { echo "$f needs its shard_durations row"; exit 1; }; done
echo "''' + SHA_P + r'''  .plans/new-game-plan/step4-run/cases-m7-sfp.json" > $W/out/cases.sha
sha256sum -c $W/out/cases.sha || { echo "the cases file must be written byte for byte as given"; exit 1; }
for p in m7-sfa m7-sfb m7-sfc m7-sfd m7-sfg m7-sfh m7-sfi m7-sfj m7-sfk m7-sfl m7-sfm m7-sfn m7-sfo m7-1c m7-1cb m7-1cc m7-1cd m7-lighthouse m7-nudge m6-cuemove; do git diff --quiet HEAD -- $R/dry/$p || { echo "proof record $p changed"; exit 1; }; done
''' + DRY_FROZEN + r'''$PY -m storygame.runtime.step4_cues dry-run --cases $R/cases-m7-sfp.json --out $W/out/sfp > $W/out/sfp.log 2>&1 || { tail -20 $W/out/sfp.log; exit 1; }
cmp $W/out/sfp/payloads.jsonl $R/dry/m7-sfp/payloads.jsonl || { echo "committed m7-sfp requests differ from a rebuild"; exit 1; }
$PY - <<'EOF'
import json
rows = [json.loads(x) for x in open(".plans/new-game-plan/step4-run/dry/m7-sfp/payloads.jsonl", encoding="utf-8") if x.strip()]
assert len(rows) == 54, len(rows)
missing = [r["case"] for r in rows if "standing_facts" not in r["payload"] or "not_known_yet" not in r["payload"]]
assert not missing, f"rows without both lists: {missing[:5]}"
print("every m7-sfp request carries STANDING FACTS and NOT KNOWN YET")
EOF
timeout 400 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { cat $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
for f in scripts/mutation_exemptions/sft18.json; do test -f $f || { echo "$f is missing"; exit 1; }; done
set +e
timeout 1500 $PY scripts/mutation_gate.py --base HEAD --paths scripts/step4_1c_trial_run.py scripts/screenplay_trial_score.py storygame/runtime/step4_cues.py storygame/runtime/step4_live_cues.py storygame/runtime/sync_derived.py --tests tests/test_cue_line_rule.py tests/test_adopted_trial_score.py tests/test_adopted_trial_driver.py tests/test_sync_derived.py tests/test_step4_cues.py tests/test_step4_live_cues.py --max-mutants 400 --jobs 8 --exempt scripts/mutation_exemptions/sft18.json > $W/out/sft18-gate.log 2>&1
gate_status=$?
set -e
grep -q "^baseline passed" $W/out/sft18-gate.log || { tail -20 $W/out/sft18-gate.log; echo "the gate baseline did not pass"; exit 1; }
if grep -E "^SURVIVED" $W/out/sft18-gate.log; then echo "every mutant of the changed lines must die"; exit 1; fi
$PY - $W/out/sft18-gate.log <<'EOF'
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
[ "$gate_status" -le 2 ] || { tail -20 $W/out/sft18-gate.log; echo "the gate crashed"; exit 1; }
grep -E "^mutation gate" $W/out/sft18-gate.log
'''
allowed = ("^storygame/runtime/sync_derived\\.py$|^storygame/runtime/step4_cues\\.py$|^storygame/runtime/step4_live_cues\\.py$"
           "|^scripts/step4_1c_trial_run\\.py$|^scripts/screenplay_trial_score\\.py$|^tests/test_cue_line_rule\\.py$"
           "|^tests/test_adopted_trial_score\\.py$|^tests/test_adopted_trial_driver\\.py$|^tests/shard_durations\\.json$"
           "|^tests/test_sync_derived\\.py$|^tests/test_step4_cues\\.py$|^tests/test_step4_live_cues\\.py$"
           "|^scripts/mutation_exemptions/sft18\\.json$|^\\.plans/new-game-plan/step4-run/cases-m7-sfp\\.json$"
           "|^\\.plans/new-game-plan/step4-run/dry/m7-sfp/(payloads\\.jsonl|summary\\.json)$"
           "|^\\.plans/new-game-plan/step4-run/frozen-sha256\\.json$")
m = manifest("sft18", SPEC, CHECK, allowed, "The cue harness has line_rule, groups and caps again without a switch; the driver runs only arm p (m7-sfp) with its own cap; the scorer is back; m7-sfp has a byte-for-byte cases file and pinned requests that carry the lists; every mutant of the changed lines dies.", names, 5400, 16)
task = m["tasks"][0]
task["check"] = task["check"].replace("-le 1100 ] || { echo \"check took $((end-start)) s, budget 1100 s\"", "-le 2700 ] || { echo \"check took $((end-start)) s, budget 2700 s\"")
assert "budget 2700 s" in task["check"]
task["check_timeout_s"] = 3000
write("sft18", m)
