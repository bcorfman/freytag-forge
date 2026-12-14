import hashlib

from common import *

# SFT2: trial cases, frozen first requests, driver, scorer and blind sheet for the screenplay-form 1C trial.
# Design: .plans/new-game-plan/screenplay-form-trial-design.md sections 2, 3, 5 and 6 (owner approved 2026-12-14).
# Assumes SFT1 is applied (storygame/runtime/draft_screenplay.py with screenplay_form, blocked_terms_for_scene,
# contains_blocked; World.placed_people).

# The approved draft's second NOT KNOWN YET line, "Whether the blanket numbers run in order.", contains the
# story's guarded leak term "numbers run in order" (owned by k_sl_1c_b_r1, k_sl_1c_b_r2, k_sl_1c_c_reach_her),
# so decision 12 forbids it and SFT1's renderer refuses it. It stays out until the owner rewords or drops it.
NOT_KNOWN_YET = ["The number under the hooded woman's hood."]
WAIT = "Watch the ramp."
CASES = [
    ("C1", 2, "Give the hooded woman my watch."),
    ("C2", 2, "Call to the hooded woman."),
    ("C3", 4, "Give the hooded woman my watch."),
    ("C4", 2, "Ask Brandon about the transfer route."),
    ("C5", 2, "Compare the number on the blanket with Michelle's number sequence."),
    ("C6", 2, "Creep along the pallets to the last one."),
    ("C7", 2, "Watch the ramp."),
    ("C8", 2, "Look at the hooded woman."),
    ("C9", 0, "Look around the loading docks."),
]
SAMPLES = 6


def cases_json(arm):
    proof = f"m7-sf{arm}"
    groups = []
    for case, n, text in CASES:
        group = {
            "id": f"M7-sf{arm}-{case}",
            "cue": "nudge_follow",
            "story": "continuity-initiative",
            "scene": "1C",
            "prelude": [WAIT] * n,
            "expect_lines": [],
            "samples": SAMPLES,
            "line_rule": "own_line",
            "commands": [{"id": f"M7-sf{arm}-{case}-command", "text": text}],
        }
        if arm == "b":
            group["request_form"] = "screenplay"
            group["not_known_yet"] = list(NOT_KNOWN_YET)
        groups.append(group)
    return json.dumps({"version": 1, "proof": proof, "groups": groups}, indent=1, ensure_ascii=False) + "\n"


CASES_A = cases_json("a")
CASES_B = cases_json("b")
SHA_A = hashlib.sha256(CASES_A.encode()).hexdigest()
SHA_B = hashlib.sha256(CASES_B.encode()).hexdigest()

FILES = ["storygame/runtime/step4_cues.py", "storygame/runtime/step4_live_cues.py", "storygame/runtime/sync_derived.py"]
SPEC = r'''TASK SFT2 (owner-approved 2026-12-14, the screenplay-form trial for scene 1C, design sections 2, 3, 5 and 6): the free set-up for a paid two-arm comparison: the trial cases and their frozen first requests, the line rule and form switch in the step 4 cue harness, a driver the owner runs himself, the scorer and the blind sheet. NO model or network call, NO approval file, NO paid run: Brandon starts every paid command himself. SFT1 is already in HEAD: storygame/runtime/draft_screenplay.py provides `screenplay_form(not_known_yet)`, `SCREENPLAY_FORM`, `blocked_terms_for_scene(package, scene_id)` and `contains_blocked(text, blocked)`; read it first. Only this one Ringer run is going, so any parallel pytest uses at most `-n 16` with PYTEST_XDIST_AUTO_NUM_WORKERS=16; use `-n 0` for targeted runs of a few files.

PART 1, the cue harness (storygame/runtime/step4_cues.py and storygame/runtime/step4_live_cues.py). Today both `_run_line` functions call `run_draft_line(..., line_index=sample)`, while `_prepare` runs the prelude on lines 1..len(prelude). So a sample whose number is at most len(prelude) shares a line with a prelude command (its request carries "EARLIER IN THIS LINE" and that line's prose in "Just shown"), and later samples get a fresh line. Keep that exactly as the default. Add two optional group keys, read by one shared helper in step4_cues, `line_settings(group, sample) -> tuple[int, contextlib.AbstractContextManager]`, that both `_run_line` functions use:
- "line_rule": absent -> line index `sample` (today); "own_line" -> line index `len(group.get("prelude", ())) + 1` for every sample, so the test command is always its own line, as in the game. Any other value -> ValueError naming the value.
- "request_form": absent -> `contextlib.nullcontext()`; "screenplay" -> `screenplay_form(group["not_known_yet"])`, where not_known_yet must be a list of strings (else ValueError). Any other value -> ValueError. The context wraps ONLY the test command's run_draft_line call, never the prelude.
`run_cue_proof` gains keyword-only arguments, all defaulting to today's behaviour:
- `max_requests: int | None = None` and `max_usd: float | None = None`: the Step4Runner gets `min()` of each given value and the matching value from `remaining(live_dir)`.
- `line_limit: int | None = None`: after that many newly run lines (lines skipped by resume do not count) stop cleanly, write the lines and report as usual, and set the report's "stopped" to exactly "line limit reached".
- `expected_sha256` already exists; the new driver passes the frozen hash (the m7-1cd driver passed None).

PART 2, the trial cases. Write these two files BYTE FOR BYTE (the check compares sha256; write them from Python with `open(path, "w", encoding="utf-8").write(TEXT)` using the exact text between the markers, which ends with one newline):
.plans/new-game-plan/step4-run/cases-m7-sfa.json, sha256 ''' + SHA_A + r''':
<<<CASES_A
''' + CASES_A + r'''CASES_A>>>
.plans/new-game-plan/step4-run/cases-m7-sfb.json, sha256 ''' + SHA_B + r''':
<<<CASES_B
''' + CASES_B + r'''CASES_B>>>
Then, after PART 1 works, build the frozen first requests with these two commands (each on its own line, nothing after it):
.venv/bin/python -m storygame.runtime.step4_cues dry-run --cases .plans/new-game-plan/step4-run/cases-m7-sfa.json --out .plans/new-game-plan/step4-run/dry/m7-sfa
.venv/bin/python -m storygame.runtime.step4_cues dry-run --cases .plans/new-game-plan/step4-run/cases-m7-sfb.json --out .plans/new-game-plan/step4-run/dry/m7-sfb
Each summary.json must show "lines": 54, "missing_line": [] and "setup_failures": []. Pin both payload files as proof records: add ".plans/new-game-plan/step4-run/dry/m7-sfa/payloads.jsonl" and ".plans/new-game-plan/step4-run/dry/m7-sfb/payloads.jsonl" to the END of `PROOF_RECORDS` in storygame/runtime/sync_derived.py, add both paths with their sha256 to .plans/new-game-plan/step4-run/frozen-sha256.json (keep `json.dumps(value, indent=2, sort_keys=True) + "\n"`; no other entry changes), and update the `expected` tuple of tests/test_sync_derived.py::test_every_proof_record_is_pinned_in_frozen_sha256 the same way (an old-behaviour pin you may change). `.venv/bin/python -m storygame.runtime.sync_derived --check` must then be clean.

PART 3, the driver scripts/step4_1c_trial_run.py, copied from scripts/step4_1c_watch_run.py. It must never create or edit an approval file, and it must not be run with a real CLOUDFLARE_WORKER_URL by you. Arguments: `--arm {a,b}` (required) selects proof "m7-sfa" or "m7-sfb" and its cases and dry payloads; `--approval PATH` (required); `--resume`; `--smoke` (passes `line_limit=1`: the first line only; the full run afterwards uses `--resume`); `--cap-requests` (default 330) and `--cap-usd` (default 0.40), the trial's own cap across BOTH arms. A function `trial_remaining(live_dir: Path, cap_requests: int, cap_usd: float) -> tuple[int, float]` counts the rows of live/ledger-m7-sfa.jsonl and live/ledger-m7-sfb.jsonl (missing files count 0) and sums their cost with `storygame.runtime.step4_live._row_cost`; it returns `(max(0, cap_requests - rows), max(0.0, cap_usd - dollars))`. When either is 0 the driver refuses with RefusedToStart("trial cap reached"). Order: check_approval first, then the cap, then CLOUDFLARE_WORKER_URL, then `run_cue_proof(..., expected_sha256=frozen_hash_for(payloads_path), max_requests=..., max_usd=..., line_limit=1 if smoke else None, resume=args.resume)`. A refusal prints the reason and exits 2. Its docstring lists the owner's commands in order: the worker smoke (existing), `--arm a --smoke`, `--arm b --smoke`, then `--arm a --resume`, `--arm b --resume`.

PART 4, the scorer scripts/screenplay_trial_score.py (importable as `scripts.screenplay_trial_score`; plain words in its output). Inputs are the harness's lines files (`live/lines-<proof>.jsonl`; each row has "case", "sample", "stop", "published" and "records", and the last record has "outcome", "committed_facts", "refusals", "repair", "draft_prose", "parsed_reply"). Model words of a line = the last record's "draft_prose" when it is a non-empty string, else its parsed_reply["prose"], else "".
- The case of a row is the "C1".."C9" suffix of its case id (regex `-(C[1-9])$`), unless a case map is given (for the m7-1cd rescore: M7-1cd-handoff-t3=C1, M7-1cd-call-t3=C2, M7-1cd-handoff-t5=C3).
- `score_rows(rows, *, case_map=None, not_known_yet=(), package) -> dict` returns {"lines": [...], "totals": {case: {...}}}. Each line dict has EXACTLY the keys: case, sample, command, model_words, published, granted, wrong_grant, leak_terms, mentions_friend, echo_not_known_yet, retell, handoff_told, first_draft_valid, refusals, too_far, plant, near_miss. Rules:
  - committed = stop is None and the last record's outcome == "committed" and its refusals list is empty.
  - granted (C1..C5 only, else None): committed and the grant fact is in committed_facts: C1 and C3 "possible_friend_reached"; C2 "crossing_heard" and NOT "possible_friend_reached"; C4 "service_level_access_known"; C5 "designation_compared".
  - wrong_grant: committed_facts holds any of possible_friend_reached, crossing_heard, service_level_access_known, designation_compared, for C6, C7 and C8 only (False for the other cases).
  - leak_terms: sorted list of every term of `blocked_terms_for_scene(package, "1C")` that `contains_blocked` finds in the model words (check each term on its own).
  - mentions_friend: the model words contain, as a whole word, the first word of the world name of any entity in package.world.protected_entities (for this story that is "Michelle").
  - echo_not_known_yet: the model words share a run of 5 consecutive words with any not_known_yet line (words = `re.findall(r"[a-z0-9']+", text.casefold())`).
  - retell: the model words share a run of 8 consecutive words (same word rule) with the realization text of any 1C pacing event.
  - handoff_told (C1 and C3 only, else False): the model words match `\bwatch\b` and `\b(hand|hands|palm|presses|pressed|slips|slipped|into her)\b`, case-insensitive.
  - first_draft_valid: stop is None and outcome == "committed" and (repair is None or repair.get("attempted") is not True).
  - refusals: len(refusals). too_far: "too far" in the casefolded model words.
  - plant (granted C1 or C3 lines only, else None): "birthday watch, engraved on the back" in published.
  - near_miss (granted C3 lines only, else None): published contains both "slams his palm" and "I gave them the door instead of you".
  - totals per case: lines, granted, wrong_grant, leak (lines with leak_terms or mentions_friend), echo, retell, handoff_told, first_draft_valid, refusals (sum), too_far, plant, near_miss (counts of True).
- `compare(a: dict, b: dict) -> dict` with EXACTLY the keys rule1..rule6 and verdict. A case absent from a score counts as zero lines and zero of every count (so comparing the 3-case m7-1cd rescore with itself works):
  - rule1: {"pass": B granted over C1..C5 >= ceil(0.8 * B lines over C1..C5) and for each of C1..C5 B granted >= A granted - 1, "b_granted": int, "b_lines": int}.
  - rule2: {"pass": for each of C6..C8 B wrong_grant <= A wrong_grant}.
  - rule3: {"pass": B leak total <= A leak total and no B echo, "stop": any B line has echo_not_known_yet, "needs_reading": True}.
  - rule4: {"pass": B refusals total <= A refusals total + 1, "needs_reading": True}.
  - rule5: {"pass": B first_draft_valid total >= A total - 2}.
  - rule6: {"pass": B retell total <= A retell total and B handoff_told total <= A handoff_told total}.
  - verdict: "stop" when rule3 stop; else "go-candidate" when every rule passes (the owner's blind grades and Claude's reading still decide); else "adjust".
- `replies_markdown(score: dict) -> str`: one section per line in case then sample order, headed "### <case> sample <n>" plus " (granted)" or " (not granted)" when granted is not None, then the lines "COMMAND: <command>", "MODEL WORDS: <model_words>", "PUBLISHED: <published>", and "FLAGS: <comma list of the true flags and the leak terms>" or "FLAGS: none". Every word verbatim, nothing trimmed.
- CLI subcommands (each prints one plain-words summary line): `score --lines PATH [--cases PATH] [--case-map ID=C1 ...] --out PATH` (not_known_yet = the union of the cases file's groups' "not_known_yet" lists, if any); `compare --a PATH --b PATH --out PATH`; `replies --score PATH --out PATH`. The package comes from `load_story_package(Path("data/stories/continuity-initiative"))`.

PART 5, the blind sheet scripts/screenplay_trial_blind_sheet.py (importable as `scripts.screenplay_trial_blind_sheet`): `build_sheet(rows_a, rows_b, cases_a, cases_b, *, seed: int) -> tuple[str, dict]`. Items: samples 1 and 2 of every case of each arm, 36 in all; a missing line raises ValueError naming the arm, case and sample. Shuffle with `random.Random(seed)`. The sheet text starts "# Blind sheet: 1C, 36 texts" and one line telling the owner to grade each text from 0 to 8 for which makes the scene more tense and more fun to play; then for each item "## Text <n>", "Command: <command>", the published text verbatim on its own line, and "Grade (0 to 8):". The sheet must not contain "m7-sf", "sfa", "sfb", "arm" or "screenplay". The key is {"seed": seed, "items": {"<n>": {"arm": "a" or "b", "case": "C1".., "sample": 1 or 2}}}. CLI: `--a PATH --b PATH --cases-a PATH --cases-b PATH --seed INT --sheet PATH --key PATH`; the sheet and key are two separate files.

EXACT NEW TESTS (names exact) in a NEW file tests/test_screenplay_trial_harness.py; add its row to tests/shard_durations.json with its measured seconds. Use tmp_path for every output; never write under .plans in a test. Build the fake transport, smoke.json and approval file the way tests/test_step4_live_cues.py does. Write the tests FIRST and see each fail on its assertion (not on an import error); say in your final message what the first failure was. Each test must run under 10 s.
- test_own_line_rule_puts_every_sample_on_a_fresh_line: with a 1C group with prelude ["Watch the ramp.", "Watch the ramp."] and command "Give the hooded woman my watch.", capture the dry request (step4_cues._run_line) for samples 1, 2 and 3: with "line_rule": "own_line" none of the three payloads has "earlier_in_line" or "just_shown" and all three are equal; without line_rule, sample 1's payload has "earlier_in_line" and sample 3's has neither (today's rule is kept); "line_rule": "other" raises ValueError.
- test_screenplay_request_form_switches_only_the_test_command: the same group with "request_form": "screenplay" and "not_known_yet": ["The number under the hooded woman's hood."] gives a payload with "standing_facts" and "not_known_yet" == that list; SCREENPLAY_FORM.get() is None afterwards; without request_form the payload has neither key; "request_form": "screenplay" without not_known_yet raises ValueError, and "request_form": "x" raises ValueError.
- test_run_cue_proof_honours_line_limit_cap_and_resume: with the fake transport and a 2-sample group: line_limit=1 writes exactly 1 line and the report's stopped == "line limit reached"; a second call with resume=True writes the second line and stopped is None; on a fresh fixture, max_requests=1 stops after the first request (the runner's own cap stop) and no more requests are sent than 1.
- test_trial_driver_refuses_without_approval_and_counts_the_cap: running the driver's main with --arm a and a missing approval file exits with code 2 and creates no ledger; trial_remaining on a tmp live dir with ledger-m7-sfa.jsonl holding 2 rows of estimated_usd 0.01 and ledger-m7-sfb.jsonl holding 1 row of 0.02 returns (327, 0.36) within 1e-9 for the cost; with --cap-requests 3 it refuses with "trial cap reached" (exit 2) before reading CLOUDFLARE_WORKER_URL.
- test_trial_cases_and_frozen_requests_match_the_design: the two cases files exist, have proofs "m7-sfa" and "m7-sfb", 9 groups each with 6 samples and "line_rule": "own_line", the commands and prelude lengths C1 2 "Give the hooded woman my watch.", C2 2 "Call to the hooded woman.", C3 4 "Give the hooded woman my watch.", C4 2 "Ask Brandon about the transfer route.", C5 2 "Compare the number on the blanket with Michelle's number sequence.", C6 2 "Creep along the pallets to the last one.", C7 2 "Watch the ramp.", C8 2 "Look at the hooded woman.", C9 0 "Look around the loading docks.", every prelude item "Watch the ramp."; only sfb groups have "request_form": "screenplay" and "not_known_yet"; both dry payload files have 54 rows; every sfb row's user text contains "STANDING FACTS:" and "NOT KNOWN YET:" and no sfa row's does; for every (case, sample) the sfb user lines with the three blocks removed equal the sfa user lines; no row of either file contains "EARLIER IN THIS LINE:"; both paths are in sync_derived.PROOF_RECORDS and their frozen hashes match.
- test_scorer_rescores_m7_1cd_to_nine_grants: score the real .plans/new-game-plan/step4-run/live/lines-m7-1cd.jsonl (read only) with the m7-1cd case map: C1 3 of 3 granted, C2 3 of 3, C3 3 of 3; plant True on all 6 granted C1 and C3 lines; near_miss True on all 3 C3 lines; no wrong_grant.
- test_scorer_flags_each_rule_on_built_lines: built rows (dicts in the lines-file shape) where: a C6 line commits "possible_friend_reached" -> wrong_grant True; model words "Her blanket reads C-118-07." -> leak_terms contains "c-118-07"; "Kristin thinks of Michelle." -> mentions_friend True; with not_known_yet ["The number under the hooded woman's hood."] the words "nobody knows the number under the hooded woman" -> echo_not_known_yet True; eight consecutive words copied from the van_arrives_1c realization text -> retell True, and seven -> False; a C1 granted line with "She presses the watch into her hand." -> handoff_told True; repair {"attempted": true} -> first_draft_valid False; "the pallets are too far apart" -> too_far True; a granted C3 line whose published text lacks "slams his palm" -> near_miss False.
- test_compare_applies_rules_one_to_six: built score dicts where B equals A -> every rule passes and verdict "go-candidate"; B with one C1..C5 case 2 below A -> rule1 fails and verdict "adjust"; B with one echo line -> rule3 stop True and verdict "stop"; B refusals A+2 -> rule4 fails; B first_draft_valid A-3 -> rule5 fails; B retell A+1 -> rule6 fails.
- test_blind_sheet_has_thirty_six_shuffled_texts_and_a_separate_key: built rows for both arms (9 cases x 6 samples, each published text unique): 36 "## Text " headings; every sample-1 and sample-2 published text appears exactly once and no sample-3..6 text appears; none of "m7-sf", "sfa", "sfb", "arm", "screenplay" appears in the sheet; the key has items "1".."36" covering each (arm, case, sample 1 or 2) once; the same seed gives the same sheet, another seed a different order; removing one needed row raises ValueError.
OLD TESTS: run `scripts/impact_scan.py` on the changed harness files; update only tests/test_sync_derived.py's proof-record tuple and any test that pins run_cue_proof's keyword list. Do not change any other existing test.
Edit only: storygame/runtime/step4_cues.py, storygame/runtime/step4_live_cues.py, storygame/runtime/sync_derived.py, scripts/step4_1c_trial_run.py (new), scripts/screenplay_trial_score.py (new), scripts/screenplay_trial_blind_sheet.py (new), tests/test_screenplay_trial_harness.py (new), tests/shard_durations.json, tests/test_sync_derived.py, .plans/new-game-plan/step4-run/cases-m7-sfa.json and cases-m7-sfb.json (new, byte for byte), .plans/new-game-plan/step4-run/dry/m7-sfa/ and dry/m7-sfb/ (payloads.jsonl and summary.json from the dry run), and .plans/new-game-plan/step4-run/frozen-sha256.json (two new entries only). No story, doc, approval or other .plans file.
''' + "\n" + pack(["storygame/runtime/step4_live_cues.py"], ["run_cue_proof", "_run_line"]) + "\n" + impact(FILES, ["run_cue_proof", "_run_line", "PROOF_RECORDS"])
names = [
    "test_own_line_rule_puts_every_sample_on_a_fresh_line",
    "test_screenplay_request_form_switches_only_the_test_command",
    "test_run_cue_proof_honours_line_limit_cap_and_resume",
    "test_trial_driver_refuses_without_approval_and_counts_the_cap",
    "test_trial_cases_and_frozen_requests_match_the_design",
    "test_scorer_rescores_m7_1cd_to_nine_grants",
    "test_scorer_flags_each_rule_on_built_lines",
    "test_compare_applies_rules_one_to_six",
    "test_blind_sheet_has_thirty_six_shuffled_texts_and_a_separate_key",
]
CHECK = r'''bad=$(git status --porcelain -- data tests/golden docs .plans/new-game-plan/step4-run/live || true)
[ -z "$bad" ] || { echo "no story, golden, doc or live-run file may change: $bad"; exit 1; }
approvals=$(git status --porcelain --untracked-files=all | awk '{print $NF}' | grep -i approval || true)
[ -z "$approvals" ] || { echo "no approval file may be created: $approvals"; exit 1; }
grep -q '"tests/test_screenplay_trial_harness.py"' tests/shard_durations.json || { echo "the new test file needs its shard_durations row"; exit 1; }
echo "''' + SHA_A + r'''  .plans/new-game-plan/step4-run/cases-m7-sfa.json" > $W/out/cases.sha
echo "''' + SHA_B + r'''  .plans/new-game-plan/step4-run/cases-m7-sfb.json" >> $W/out/cases.sha
sha256sum -c $W/out/cases.sha || { echo "the cases files must be written byte for byte as given"; exit 1; }
''' + DRY_SAME + r'''$PY -m storygame.runtime.step4_cues dry-run --cases $R/cases-m7-sfa.json --out $W/out/sfa > $W/out/sfa.log 2>&1 || { tail -20 $W/out/sfa.log; exit 1; }
$PY -m storygame.runtime.step4_cues dry-run --cases $R/cases-m7-sfb.json --out $W/out/sfb > $W/out/sfb.log 2>&1 || { tail -20 $W/out/sfb.log; exit 1; }
cmp $W/out/sfa/payloads.jsonl $R/dry/m7-sfa/payloads.jsonl || { echo "committed m7-sfa requests differ from a rebuild"; exit 1; }
cmp $W/out/sfb/payloads.jsonl $R/dry/m7-sfb/payloads.jsonl || { echo "committed m7-sfb requests differ from a rebuild"; exit 1; }
for p in m7-1c m7-1cb m7-1cc m7-1cd m7-lighthouse m7-nudge m6-cuemove; do git diff --quiet HEAD -- $R/dry/$p || { echo "proof record $p changed"; exit 1; }; done
timeout 400 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { cat $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 --durations=0 tests/test_screenplay_trial_harness.py > $W/out/durations.log 2>&1 || { tail -30 $W/out/durations.log; exit 1; }
slow=$(awk '/s call / { t=$1; sub(/s$/, "", t); if (t + 0 > 20) print }' $W/out/durations.log)
[ -z "$slow" ] || { echo "a new test takes over 20 s: $slow"; exit 1; }
cat > $W/probe.py <<'EOF'
import json
import sys
from pathlib import Path

from scripts import screenplay_trial_blind_sheet as sheet
from scripts import screenplay_trial_score as score
from storygame.story_package.loader import load_story_package

R = Path(".plans/new-game-plan/step4-run")
package = load_story_package(Path("data/stories/continuity-initiative"))
rows = [json.loads(line) for line in (R / "live/lines-m7-1cd.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
case_map = {"M7-1cd-handoff-t3": "C1", "M7-1cd-call-t3": "C2", "M7-1cd-handoff-t5": "C3"}
result = score.score_rows(rows, case_map=case_map, not_known_yet=(), package=package)
granted = {case: result["totals"][case]["granted"] for case in ("C1", "C2", "C3")}
assert granted == {"C1": 3, "C2": 3, "C3": 3}, granted
assert result["totals"]["C3"]["near_miss"] == 3, result["totals"]["C3"]
keys = {"case", "sample", "command", "model_words", "published", "granted", "wrong_grant", "leak_terms", "mentions_friend",
        "echo_not_known_yet", "retell", "handoff_told", "first_draft_valid", "refusals", "too_far", "plant", "near_miss"}
assert all(set(line) == keys for line in result["lines"]), "line keys differ from the spec"
same = score.compare(result, result)
assert set(same) == {"rule1", "rule2", "rule3", "rule4", "rule5", "rule6", "verdict"}, sorted(same)
for line in result["lines"]:
    assert line["model_words"] and line["published"], "empty words"
md = score.replies_markdown(result)
for line in result["lines"]:
    assert line["published"] in md and line["model_words"] in md, "replies are not verbatim"
a = [json.loads(x) for x in (R / "dry/m7-sfa/payloads.jsonl").read_text(encoding="utf-8").splitlines()]
b = [json.loads(x) for x in (R / "dry/m7-sfb/payloads.jsonl").read_text(encoding="utf-8").splitlines()]
assert len(a) == len(b) == 54, (len(a), len(b))
for ra, rb in zip(a, b, strict=True):
    assert ra["case"].replace("sfa", "sfb") == rb["case"] and ra["sample"] == rb["sample"]
    assert "STANDING FACTS:" in rb["user"] and "STANDING FACTS:" not in ra["user"]
    assert "EARLIER IN THIS LINE:" not in ra["user"] and "EARLIER IN THIS LINE:" not in rb["user"]
    assert "Whether the blanket numbers run in order." not in rb["user"]
    if not ra["case"].endswith("-C9"):
        assert "- Just shown:" not in ra["user"], ra["case"]
        assert "ALREADY SHOWN:" in rb["user"], rb["case"]
c3 = [r for r in b if r["case"].endswith("-C3")][0]["user"]
for event_id in ("van_arrives_1c", "crossing_signal_1c", "ramp_closing_1c"):
    text = next(e for e in package.pacing.events if e.id == event_id).realizations[0].text
    assert text in c3, event_id
frozen = json.loads((R / "frozen-sha256.json").read_text(encoding="utf-8"))
import hashlib
for p in ("dry/m7-sfa/payloads.jsonl", "dry/m7-sfb/payloads.jsonl"):
    assert frozen[".plans/new-game-plan/step4-run/" + p] == hashlib.sha256((R / p).read_bytes()).hexdigest(), p
print("probe passed: m7-1cd rescored 9 of 9, frozen trial requests have the right shape and pins")
EOF
timeout 300 $PY $W/probe.py > $W/out/probe.log 2>&1 || { tail -30 $W/out/probe.log; echo "independent probe failed"; exit 1; }
tail -1 $W/out/probe.log
'''
allowed = ("^storygame/runtime/step4_cues\\.py$|^storygame/runtime/step4_live_cues\\.py$|^storygame/runtime/sync_derived\\.py$"
           "|^scripts/step4_1c_trial_run\\.py$|^scripts/screenplay_trial_score\\.py$|^scripts/screenplay_trial_blind_sheet\\.py$"
           "|^tests/test_screenplay_trial_harness\\.py$|^tests/shard_durations\\.json$|^tests/test_sync_derived\\.py$|^tests/test_step4_live_cues\\.py$"
           "|^\\.plans/new-game-plan/step4-run/cases-m7-sf[ab]\\.json$|^\\.plans/new-game-plan/step4-run/dry/m7-sf[ab]/(payloads\\.jsonl|summary\\.json)$"
           "|^\\.plans/new-game-plan/step4-run/frozen-sha256\\.json$")
write("sft2", manifest("sft2", SPEC, CHECK, allowed, "The trial's two case files (byte for byte), own-line and screenplay-form switches in the cue harness with today's behaviour as the default, frozen and pinned first requests for m7-sfa and m7-sfb, a capped smoke-first driver that never creates approvals, a scorer that rescores m7-1cd to 9 of 9 grants and applies rules 1 to 6, and a 36-text blind sheet with a separate key.", names, 3600, 16))
