from common import *

# SFT2b: kill the mutation-gate survivors left by SFT2 (commit c430271f), replace a hollow test, and fix two
# blind-sheet bugs found while reading the committed code. Free; no model call.
#
# Survivor list: re-derived 2026-12-14 on a scratch copy of c430271f with EVERY mutant of SFT2's added lines
# (the SFT2 run sampled only 60) and the narrow test set below; see SURVIVORS.
BASE = "c430271f~1"
GATE_PATHS = ("scripts/screenplay_trial_blind_sheet.py scripts/screenplay_trial_score.py scripts/step4_1c_trial_run.py "
              "storygame/runtime/step4_cues.py storygame/runtime/step4_live_cues.py storygame/runtime/sync_derived.py")
GATE_TESTS = ("tests/test_screenplay_trial_harness.py tests/test_step4_live_cues.py tests/test_step4_cues.py "
              "tests/test_sync_derived.py")
GATE_CMD = (f".venv/bin/python scripts/mutation_gate.py --base {BASE} --paths {GATE_PATHS} --tests {GATE_TESTS} "
            "--max-mutants 400 --jobs 8 --exempt scripts/mutation_exemptions/sft2b.json")
SURVIVORS = r'''SURVIVED scripts/screenplay_trial_blind_sheet.py:16 condition-true: "-" in case -> True
SURVIVED scripts/screenplay_trial_blind_sheet.py:39 flip-constant: 1 -> 2
SURVIVED scripts/screenplay_trial_blind_sheet.py:44 flip-constant: "\n" -> ''
SURVIVED scripts/screenplay_trial_blind_sheet.py:53 flip-constant: True -> False
SURVIVED scripts/screenplay_trial_blind_sheet.py:54 flip-constant: True -> False
SURVIVED scripts/screenplay_trial_blind_sheet.py:70 flip-constant: 2 -> 3
SURVIVED scripts/screenplay_trial_blind_sheet.py:70 flip-constant: True -> False
SURVIVED scripts/screenplay_trial_blind_sheet.py:70 flip-constant: "\n" -> ''
SURVIVED scripts/screenplay_trial_blind_sheet.py:71 delete-call-statement: print("blind sheet written") -> pass
SURVIVED scripts/screenplay_trial_blind_sheet.py:75 condition-false: __name__ == "__main__" -> False
ERROR scripts/screenplay_trial_blind_sheet.py:75 condition-true: pytest exited 3
ERROR scripts/screenplay_trial_blind_sheet.py:75 negate-condition: pytest exited 3
SURVIVED scripts/screenplay_trial_blind_sheet.py:76 delete-raise: raise SystemExit(main()) -> pass
SURVIVED scripts/screenplay_trial_score.py:29 drop-operand: case_map and identifier in case_map -> case_map
SURVIVED scripts/screenplay_trial_score.py:36 drop-operand: row.get("records") or [] -> row.get("records")
SURVIVED scripts/screenplay_trial_score.py:37 drop-operand: records and isinstance(records[-1], dict) -> records
SURVIVED scripts/screenplay_trial_score.py:42 drop-operand: isinstance(prose, str) and prose -> prose
SURVIVED scripts/screenplay_trial_score.py:83 drop-operand: row.get("stop") is None and record.get("outcome") == "committed" and not refusals -> row.get("stop") is None a
SURVIVED scripts/screenplay_trial_score.py:91 drop-operand: committed and grant_fact in facts -> committed
SURVIVED scripts/screenplay_trial_score.py:93 drop-operand: committed and "crossing_heard" in facts and "possible_friend_reached" not in facts -> "crossing_heard" in fact
SURVIVED scripts/screenplay_trial_score.py:93 drop-operand: committed and "crossing_heard" in facts and "possible_friend_reached" not in facts -> committed and "possible_
SURVIVED scripts/screenplay_trial_score.py:95 drop-operand: case in {"C6", "C7", "C8"}\n            and facts\n            & {"possible_friend_reached", "cro... -> facts\
SURVIVED scripts/screenplay_trial_score.py:95 drop-operand: case in {"C6", "C7", "C8"}\n            and facts\n            & {"possible_friend_reached", "cro... -> case i
SURVIVED scripts/screenplay_trial_score.py:104 drop-operand: case in {"C1", "C3"}\n            and re.search(r"\bwatch\b", model_words, re.I)\n            and... -> case 
SURVIVED scripts/screenplay_trial_score.py:104 drop-operand: case in {"C1", "C3"}\n            and re.search(r"\bwatch\b", model_words, re.I)\n            and... -> case 
SURVIVED scripts/screenplay_trial_score.py:110 drop-operand: row.get("stop") is None\n            and record.get("outcome") == "committed"\n            and no... -> row.g
SURVIVED scripts/screenplay_trial_score.py:115 drop-operand: granted and case in {"C1", "C3"} and "birthday watch, engraved on the back" in published -> case in {"C1", "C
SURVIVED scripts/screenplay_trial_score.py:115 drop-operand: granted and case in {"C1", "C3"} and "birthday watch, engraved on the back" in published -> granted and "birt
SURVIVED scripts/screenplay_trial_score.py:115 negate-condition: granted -> (not (granted))
SURVIVED scripts/screenplay_trial_score.py:115 negate-condition: case in {"C1", "C3"} -> (not (case in {"C1", "C3"}))
SURVIVED scripts/screenplay_trial_score.py:117 drop-operand: granted\n            and case == "C3"\n            and "slams his palm" in published\n           ... -> case 
SURVIVED scripts/screenplay_trial_score.py:117 drop-operand: granted\n            and case == "C3"\n            and "slams his palm" in published\n           ... -> grant
SURVIVED scripts/screenplay_trial_score.py:117 drop-operand: granted\n            and case == "C3"\n            and "slams his palm" in published\n           ... -> grant
SURVIVED scripts/screenplay_trial_score.py:139 drop-operand: granted and case in {"C1", "C3"} -> case in {"C1", "C3"}
SURVIVED scripts/screenplay_trial_score.py:140 drop-operand: granted and case == "C3" -> case == "C3"
SURVIVED scripts/screenplay_trial_score.py:140 drop-operand: granted and case == "C3" -> granted
SURVIVED scripts/screenplay_trial_score.py:148 flip-constant: True -> False
SURVIVED scripts/screenplay_trial_score.py:157 flip-constant: True -> False
SURVIVED scripts/screenplay_trial_score.py:158 flip-constant: True -> False
SURVIVED scripts/screenplay_trial_score.py:183 flip-constant: 10 -> 11
SURVIVED scripts/screenplay_trial_score.py:187 drop-operand: tb["granted"] >= math.ceil(0.8 * tb["lines"])\n        and all(\n            b.get("totals", {}).... -> all(\
SURVIVED scripts/screenplay_trial_score.py:187 drop-operand: tb["granted"] >= math.ceil(0.8 * tb["lines"])\n        and all(\n            b.get("totals", {}).... -> tb["g
SURVIVED scripts/screenplay_trial_score.py:189 flip-constant: 1 -> 2
SURVIVED scripts/screenplay_trial_score.py:203 drop-operand: _totals(b, all_cases)["leak"] <= _totals(a, all_cases)["leak"] and not stop -> not stop
SURVIVED scripts/screenplay_trial_score.py:203 drop-operand: _totals(b, all_cases)["leak"] <= _totals(a, all_cases)["leak"] and not stop -> _totals(b, all_cases)["leak"] 
SURVIVED scripts/screenplay_trial_score.py:205 flip-constant: True -> False
SURVIVED scripts/screenplay_trial_score.py:209 flip-constant: True -> False
SURVIVED scripts/screenplay_trial_score.py:213 drop-operand: ret_b["retell"] <= ret_a["retell"] and ret_b["handoff_told"] <= ret_a["handoff_told"] -> ret_b["retell"] <= r
SURVIVED scripts/screenplay_trial_score.py:245 negate-condition: flags -> (not (flags))
SURVIVED scripts/screenplay_trial_score.py:248 flip-constant: "\n" -> ''
SURVIVED scripts/screenplay_trial_score.py:257 flip-constant: True -> False
SURVIVED scripts/screenplay_trial_score.py:264 flip-constant: True -> False
SURVIVED scripts/screenplay_trial_score.py:265 flip-constant: True -> False
SURVIVED scripts/screenplay_trial_score.py:268 flip-constant: True -> False
SURVIVED scripts/screenplay_trial_score.py:276 flip-constant: 1 -> 2
SURVIVED scripts/screenplay_trial_score.py:280 delete-call-statement: row.setdefault("command", commands.get(row.get("case", ""), "")) -> pass
SURVIVED scripts/screenplay_trial_score.py:283 drop-operand: mapping or None -> mapping
SURVIVED scripts/screenplay_trial_score.py:283 negate-condition: None -> (not (None))
SURVIVED scripts/screenplay_trial_score.py:292 flip-constant: 2 -> 3
SURVIVED scripts/screenplay_trial_score.py:292 flip-constant: True -> False
SURVIVED scripts/screenplay_trial_score.py:292 flip-constant: "\n" -> ''
SURVIVED scripts/screenplay_trial_score.py:298 negate-condition: args.command == "compare" -> (not (args.command == "compare"))
SURVIVED scripts/screenplay_trial_score.py:301 return-none: return 0 -> return None
SURVIVED scripts/screenplay_trial_score.py:304 condition-false: __name__ == "__main__" -> False
ERROR scripts/screenplay_trial_score.py:304 condition-true: pytest exited 3
ERROR scripts/screenplay_trial_score.py:304 negate-condition: pytest exited 3
SURVIVED scripts/screenplay_trial_score.py:305 delete-raise: raise SystemExit(main()) -> pass
SURVIVED scripts/step4_1c_trial_run.py:30 flip-constant: True -> False
SURVIVED scripts/step4_1c_trial_run.py:31 flip-constant: True -> False
SURVIVED scripts/step4_1c_trial_run.py:33 delete-call-statement: parser.add_argument("--resume", action="store_true") -> pass
SURVIVED scripts/step4_1c_trial_run.py:34 delete-call-statement: parser.add_argument("--smoke", action="store_true") -> pass
SURVIVED scripts/step4_1c_trial_run.py:35 flip-constant: 330 -> 331
SURVIVED scripts/step4_1c_trial_run.py:42 condition-true: max_requests == 0 or max_usd == 0 -> True
SURVIVED scripts/step4_1c_trial_run.py:42 drop-operand: max_requests == 0 or max_usd == 0 -> max_requests == 0
SURVIVED scripts/step4_1c_trial_run.py:42 negate-condition: max_usd == 0 -> (not (max_usd == 0))
SURVIVED scripts/step4_1c_trial_run.py:45 condition-false: not url -> False
SURVIVED scripts/step4_1c_trial_run.py:45 condition-true: not url -> True
SURVIVED scripts/step4_1c_trial_run.py:45 negate-condition: not url -> (not (not url))
SURVIVED scripts/step4_1c_trial_run.py:46 delete-raise: raise RefusedToStart("CLOUDFLARE_WORKER_URL is missing") -> pass
SURVIVED scripts/step4_1c_trial_run.py:61 flip-constant: 1 -> 2
SURVIVED scripts/step4_1c_trial_run.py:61 negate-condition: args.smoke -> (not (args.smoke))
SURVIVED scripts/step4_1c_trial_run.py:64 delete-call-statement: print(json.dumps({key: report.get(key) for key in ("stopped", "requests", "wall_mean_s")}, sort_k... -> p
SURVIVED scripts/step4_1c_trial_run.py:64 flip-constant: True -> False
SURVIVED scripts/step4_1c_trial_run.py:70 condition-false: __name__ == "__main__" -> False
ERROR scripts/step4_1c_trial_run.py:70 condition-true: pytest exited 3
ERROR scripts/step4_1c_trial_run.py:70 negate-condition: pytest exited 3
SURVIVED scripts/step4_1c_trial_run.py:71 delete-call-statement: main() -> pass
SURVIVED storygame/runtime/step4_cues.py:247 drop-operand: not isinstance(not_known_yet, list) or not all(isinstance(item, str) for item in not_known_yet) -> not isinstan
SURVIVED storygame/runtime/step4_live_cues.py:196 condition-false: line_limit is not None and len(run_rows) >= line_limit -> False
SURVIVED storygame/runtime/step4_live_cues.py:196 drop-operand: line_limit is not None and len(run_rows) >= line_limit -> line_limit is not None
SURVIVED storygame/runtime/step4_live_cues.py:196 negate-condition: len(run_rows) >= line_limit -> (not (len(run_rows) >= line_limit))'''

SPEC = r'''TASK SFT2B (follow-up to SFT2, the screenplay-form trial for scene 1C; owner-approved trial; free, no model or network call, no approval file). SFT2 is in HEAD. Its mutation gate left survivors in the new scorer, blind sheet, driver and harness lines, and one SFT2 test is hollow. Make every mutant of SFT2's added lines die, or exempt it with a reason only where it truly cannot change behaviour. Only this one Ringer run is going; for targeted runs use `-n 0`; the gate below uses `--jobs 8`.

THE GATE (run it yourself first, then after each batch of tests; it mutates every line SFT2 added, against SFT2's parent commit; on the command line it is one line):
''' + GATE_CMD + r'''
Create scripts/mutation_exemptions/sft2b.json first as `[]` so the command runs. Today it reports these survivors (line numbers are HEAD's):
''' + SURVIVORS + r'''
ERRORS ("pytest exited 3") on the `if __name__ == "__main__":` lines are expected and allowed: mutating that guard to True runs main() when a test imports the script. No other ERROR is allowed. Every SURVIVED line must be gone at the end.

PART 1, a hollow test. tests/test_screenplay_trial_harness.py::test_run_cue_proof_honours_line_limit_cap_and_resume only checks `trial_remaining` on an empty folder; nothing tests `line_limit`, `max_requests` or `resume` in run_cue_proof. Rewrite its body (keep the name) with the fake transport, smoke.json and approval pattern of tests/test_step4_live_cues.py (`_fixture`/`_factory` style; copy what you need, do not import private helpers from another test file) and a 2-sample group:
- line_limit=1: exactly 1 row in the lines file, report["stopped"] == "line limit reached", and the transport got only the requests of that one line;
- then resume=True with no line limit: the lines file has 2 rows (the first row is not run again) and report["stopped"] is None;
- on a fresh fixture, max_requests=1: no more than 1 transport call is made and report["stopped"] names the runner's request cap (the same wording test_ceiling_is_cumulative checks: "maximum request count");
- on a fresh fixture, max_usd=0.0: no transport call is made.

PART 2, the driver (scripts/step4_1c_trial_run.py). Add test_trial_driver_passes_smoke_resume_and_the_shared_cap: monkeypatch `scripts.step4_1c_trial_run.run_cue_proof` and `scripts.step4_1c_trial_run.live_transport` with fakes that record their arguments and return {"stopped": None, "requests": 0, "wall_mean_s": 0.0}; set CLOUDFLARE_WORKER_URL to a dummy; write an approval file holding "m7-sfa m7-sfb"; in a tmp live dir write ledger-m7-sfa.jsonl with 5 rows of estimated_usd 0.01 and ledger-m7-sfb.jsonl with 2 rows of 0.02. Then:
- main(["--arm", "b", "--smoke", "--approval", A, "--live-dir", L]): run_cue_proof got proof "m7-sfb", line_limit == 1, resume is False, max_requests == 323, max_usd == pytest.approx(0.31), cases_path ending "cases-m7-sfb.json", payloads_path ending "dry/m7-sfb/payloads.jsonl", expected_sha256 == the frozen-sha256.json entry for that payload file; stdout is the JSON line {"requests": 0, "stopped": null, "wall_mean_s": 0.0} (sort_keys);
- main(["--arm", "a", "--resume", ...]): proof "m7-sfa", line_limit is None, resume is True;
- with --cap-usd 0.09 (requests still left) it exits 2 printing "trial cap reached" and run_cue_proof is not called;
- with CLOUDFLARE_WORKER_URL unset it exits 2 printing "CLOUDFLARE_WORKER_URL is missing";
- a missing --arm, or --arm c, exits 2 (argparse); the defaults are --cap-requests 330 and --cap-usd 0.40 (check through the recorded max_requests/max_usd on an empty live dir: 330 and 0.40);
- running the script file itself with a subprocess (`[sys.executable, "scripts/step4_1c_trial_run.py", "--arm", "a", "--approval", <missing file>]`, cwd the repo root, env PYTHONPATH as for the tests) exits 2 and prints "approval" (this proves the `__main__` block calls main()).

PART 3, the scorer (scripts/screenplay_trial_score.py). Add tests (names exact) that each kill named survivors; build rows in the lines-file shape:
- test_scorer_committed_needs_outcome_stop_and_no_refusals: a C1 row with possible_friend_reached committed but outcome "rejected" -> granted False and first_draft_valid False; with stop "cap" -> granted False; with one refusal -> granted False; a C2 row with outcome "rejected" and crossing_heard -> granted False; a C6 row with outcome committed and committed_facts ["crossing_signal_given"] -> wrong_grant False (a fact outside the wrong set), and with ["possible_friend_reached"] -> True.
- test_scorer_case_and_record_fallbacks: a row whose case id has no -C<n> suffix and a case_map that does not hold it keeps the raw id as its case; a case_map entry wins over the suffix; a row with "records": None and one whose last record is not a dict (for example the string "x") score with empty model words and committed False (no exception); a record whose draft_prose is a non-string truthy value (for example ["x"]) uses parsed_reply["prose"]; a committed C1 row WITHOUT possible_friend_reached is not granted, and a committed C2 row without crossing_heard is not granted; totals["granted"], totals["plant"] and totals["near_miss"] count only True values (a False line adds 0).
- test_screenplay_switch_refuses_non_string_lines: storygame.runtime.step4_cues.line_settings with "request_form": "screenplay" and "not_known_yet": ["ok", 3] raises ValueError (a list that is not all strings), and ["ok"] does not.
- test_scorer_handoff_plant_and_near_miss_need_every_part: C1 granted, words "She checks her watch." -> handoff_told False; words "She presses it into her hand." (no watch) -> False; C2 granted with "birthday watch, engraved on the back" published -> plant None; a NOT granted C1 with that text -> plant None; granted C1 with near-miss texts -> near_miss None; granted C3 with only "slams his palm" -> near_miss False; with only "I gave them the door instead of you" -> False; with both -> True; totals count plant and near_miss only when True.
- test_compare_rules_each_need_every_part: B equal to A in granted totals but one of C1..C5 two below A -> rule1 fails; B with 9 lines over C1..C5 and 8 granted passes the 80 percent part (ceil(7.2) = 8) and 7 granted fails it; one B echo line -> rule3 pass False and stop True even when B leaks are lower than A's; rule3 needs_reading is True; B handoff_told above A with retell equal -> rule6 fails; B retell above A -> rule6 fails; rule4 passes at A+1 refusals and fails at A+2; rule5 passes at A-2 and fails at A-3.
- test_replies_markdown_lists_flags_or_none: a line with no flags has "FLAGS: none"; a line with retell and a leak term "c-118-07" has "FLAGS: retell, c-118-07"; the text ends with exactly one newline; an empty score gives "".
- test_scorer_cli_writes_each_output_and_exits_cleanly: call main() for score (with --cases giving not_known_yet and commands, and without --case-map so case_map is None: a row "M7-sfb-C1" scores as C1), compare and replies on tmp files: each returns 0, prints exactly "score written", "comparison written" or "replies written", writes JSON with indent 2 and a final newline (compare the file text to json.dumps(value, indent=2, sort_keys=True) + "\n") and the replies file as plain text; each scored line's "command" comes from the cases file when the row has none; rule4 needs_reading is True; a missing required option (no subcommand at all, compare without --a, compare without --b, score without --lines, score without --out, replies without --score) exits 2; and a subprocess run of the script file with `compare --a X --b Y --out Z` exits 0 and writes Z (proves the `__main__` block).

PART 4, the blind sheet (scripts/screenplay_trial_blind_sheet.py): two real bugs for a paid run's output, fix both:
- The forbidden-word check runs over the whole sheet, so a published story text containing "arm" (1C's own calling-out text says "Brandon's hand is shaking on her arm.") makes build_sheet raise. Check the forbidden words only in the parts the sheet itself writes (title, instruction line, headings, "Command:" labels and grade lines), never inside a command or published text.
- Rows from the harness lines file have no "command" key, so every "Command:" line is empty. Take the command from the cases file group (`group["commands"][0]["text"]`) when the row has none.
Tests (names exact):
- test_blind_sheet_keeps_story_text_that_contains_a_forbidden_word: a published text "Brandon's hand is shaking on her arm." builds without error and appears verbatim.
- test_blind_sheet_takes_the_command_from_the_cases_file: rows without "command" give "Command: <the group's command text>" lines.
- test_blind_sheet_cli_writes_two_files: main() with all options writes the sheet (ending with exactly one newline; its headings run "## Text 1" to "## Text 36" with no gap) and the key (json.dumps(key, indent=2, sort_keys=True) + "\n"), prints "blind sheet written", returns 0; each missing required option exits 2; a subprocess run of the script file writes both files.

REDUNDANT CODE: some survivors are conditions repeated elsewhere, for example `granted and case in {"C1", "C3"}` inside `plant` and `granted and case == "C3"` inside `near` (scripts/screenplay_trial_score.py lines 115 and 117), which lines 139 and 140 test again. Remove such repeats from scripts/screenplay_trial_score.py rather than exempting them, keeping behaviour identical (the check rescores the saved m7-1cd lines: still 9 of 9 grants, plant 6, near miss 3).
EXEMPTIONS: only for a mutant that truly cannot change behaviour (examples: blind_sheet.py:16 `"-" in case`, since rsplit of a text with no "-" returns it unchanged; score.py:36 `row.get("records") or []`; score.py:183 `range(1, 10)` to 11, since an absent case counts as zero; score.py:276 `split("=", 1)` to 2 for ids with one "="; score.py:283 `mapping or None` to `mapping`, since an empty dict and None are both false). Write them as {"file", "text", "reason"} entries in scripts/mutation_exemptions/sft2b.json (text is the mutant's original text, as the gate matches it). Never exempt anything in storygame/runtime/step4_live_cues.py, storygame/runtime/step4_cues.py or scripts/step4_1c_trial_run.py, and never a text containing line_limit, max_requests, max_usd, smoke, cap, granted, echo or leak. At most 8 entries. Say each one in your final message.
Each new test must run under 10 s; write the tests first and see each fail on its assertion or its mutant (say which test kills which survivor). Ruff as usual.
Edit only: tests/test_screenplay_trial_harness.py, scripts/screenplay_trial_blind_sheet.py, scripts/screenplay_trial_score.py (only to remove repeated conditions, behaviour unchanged), scripts/mutation_exemptions/sft2b.json. No other file: the driver and the harness code under storygame stay as they are.
'''
names = [
    "test_run_cue_proof_honours_line_limit_cap_and_resume",
    "test_trial_driver_passes_smoke_resume_and_the_shared_cap",
    "test_scorer_committed_needs_outcome_stop_and_no_refusals",
    "test_scorer_case_and_record_fallbacks",
    "test_screenplay_switch_refuses_non_string_lines",
    "test_scorer_handoff_plant_and_near_miss_need_every_part",
    "test_compare_rules_each_need_every_part",
    "test_replies_markdown_lists_flags_or_none",
    "test_scorer_cli_writes_each_output_and_exits_cleanly",
    "test_blind_sheet_keeps_story_text_that_contains_a_forbidden_word",
    "test_blind_sheet_takes_the_command_from_the_cases_file",
    "test_blind_sheet_cli_writes_two_files",
]
CHECK = r'''bad=$(git status --porcelain -- data tests/golden .plans docs storygame packages || true)
[ -z "$bad" ] || { echo "no story, plan, doc or runtime file may change: $bad"; exit 1; }
test -f scripts/mutation_exemptions/sft2b.json || { echo "scripts/mutation_exemptions/sft2b.json is missing"; exit 1; }
$PY - <<'EOF'
import json
entries = json.load(open("scripts/mutation_exemptions/sft2b.json"))
assert isinstance(entries, list) and len(entries) <= 8, "at most 8 exemptions"
for entry in entries:
    assert set(entry) == {"file", "text", "reason"} and entry["reason"].strip(), entry
    assert entry["file"] not in {"storygame/runtime/step4_live_cues.py", "storygame/runtime/step4_cues.py", "scripts/step4_1c_trial_run.py"}, entry
    for word in ("line_limit", "max_requests", "max_usd", "smoke", "cap", "granted", "echo", "leak"):
        assert word not in entry["text"], (word, entry)
    print("EXEMPTION", entry["file"], repr(entry["text"]), "-", entry["reason"])
print(f"{len(entries)} exemptions accepted")
EOF
if grep -n -A3 "def test_run_cue_proof_honours_line_limit_cap_and_resume" tests/test_screenplay_trial_harness.py | grep -q "assert trial_remaining(tmp_path, 330, 0.4) == (330, 0.4)$"; then echo "the hollow line-limit test was not rewritten"; exit 1; fi
grep -q "line limit reached" tests/test_screenplay_trial_harness.py || { echo "no test checks the line limit"; exit 1; }
$PY - <<'EOF'
from scripts.screenplay_trial_blind_sheet import build_sheet

def rows(arm):
    return [{"case": f"M7-sf{arm}-C{c}", "sample": s, "published": f"Brandon's hand is shaking on her arm. {arm}{c}{s}"}
            for c in range(1, 10) for s in (1, 2)]

def cases(arm):
    return {"groups": [{"id": f"M7-sf{arm}-C{c}", "commands": [{"text": f"Command {c}."}]} for c in range(1, 10)]}

sheet, key = build_sheet(rows("a"), rows("b"), cases("a"), cases("b"), seed=7)
assert sheet.count("## Text ") == 36 and "Command: Command 1." in sheet and "Command: \n" not in sheet, sheet[:400]
assert "shaking on her arm" in sheet and len(key["items"]) == 36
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
print("m7-1cd rescore unchanged: 9 of 9, plant 6, near miss 3")
EOF
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 --durations=0 tests/test_screenplay_trial_harness.py > $W/out/durations.log 2>&1 || { tail -30 $W/out/durations.log; exit 1; }
slow=$(awk '/s call / { t=$1; sub(/s$/, "", t); if (t + 0 > 20) print }' $W/out/durations.log)
[ -z "$slow" ] || { echo "a test takes over 20 s: $slow"; exit 1; }
timeout 400 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { cat $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
set +e
timeout 1500 ''' + GATE_CMD.replace(".venv/bin/python", "$PY") + r''' > $W/out/sft2-gate.log 2>&1
gate_status=$?
set -e
grep -q "^baseline passed" $W/out/sft2-gate.log || { tail -20 $W/out/sft2-gate.log; echo "the gate baseline did not pass"; exit 1; }
if grep -E "^SURVIVED" $W/out/sft2-gate.log; then echo "every mutant of SFT2's lines must be killed or exempted with a reason"; exit 1; fi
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
allowed = "^tests/test_screenplay_trial_harness\\.py$|^scripts/screenplay_trial_blind_sheet\\.py$|^scripts/screenplay_trial_score\\.py$|^scripts/mutation_exemptions/sft2b\\.json$"
m = manifest("sft2b", SPEC, CHECK, allowed, "Every mutant of SFT2's added lines is killed or exempted with a stated reason (no SURVIVED line; only __main__-guard errors), the hollow line-limit test really tests line_limit, resume and the caps, the driver's smoke, resume and shared cap are tested, and the blind sheet keeps story text with forbidden words and takes commands from the cases file.", names, 5400, 16)
task = m["tasks"][0]
task["check"] = task["check"].replace("-le 1100 ] || { echo \"check took $((end-start)) s, budget 1100 s\"", "-le 2700 ] || { echo \"check took $((end-start)) s, budget 2700 s\"")
assert "budget 2700 s" in task["check"]
task["check_timeout_s"] = 3000
write("sft2b", m)
