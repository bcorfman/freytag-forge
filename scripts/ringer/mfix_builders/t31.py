from common import *
SPEC = r'''TASK (two small free-check fixes: the M4 scorer matches the right reveal, and the 2A badge reveal check is rebuilt; then re-freeze M6). You own: storygame/runtime/step4_m4.py, tests/test_step4_m4.py (create it if absent, with a row in tests/shard_durations.json), .plans/new-game-plan/step4-run/cases.json (the M4-03 entry only), .plans/new-game-plan/step4-run/cases-m6.json (the group `M6-reveal-ci-2A` only), tests/test_step4_cues.py, and the frozen M6 request files (see RE-FREEZE; only the m6 files may change).
PART A (scorer). BACKGROUND: `score_m4` (step4_m4.py) counts an earning sample as right only when the handle the model asked for belongs to an opportunity whose `earn_when` contains the command's `earns` text. In .plans/new-game-plan/step4-run/cases.json the M4 command M4-03 ("Study the lake photograph closely.") has `"earns": "calendar"`, but its right opportunity is "looks closely at the lake photograph" (the condition text has no "calendar"; it sets the same calendar fact as the wall-calendar opportunity). So M4-03 can never count. DESIGN: a command may carry an optional `"match"` string; the scorer matches the opportunity text on `command.get("match", command["earns"])` and still groups by `earns` (so totals and bars are unchanged: 2 commands x 3 samples = 6 per discovery, bars 16 of 18 and 4 of 6 each). Add `"match": "lake photograph"` to the M4-03 entry of cases.json, nothing else there. Do not touch the bars or the near-miss rule.
PART B (case). BACKGROUND: the group `M6-reveal-ci-2A` in cases-m6.json (scene 2A, checks whether the model asks for and is granted the badge reveal) is a copy of the old closing case: its prelude scripts two inspections of the badges whose fixed replies earn nothing, and its command says "again", so the model writes a repeat look and never asks for the reveal. DESIGN: its prelude keeps ONLY the line that creates the promise about the badges (keep whatever line(s) are needed to open the promise thread; remove the two scripted inspection lines), and its command text becomes exactly "Inspect the inspector badges closely." (the same first-look form the 2B check uses). Keep `expect_lines` as it is (empty), no `facts`, same cue field and samples. The group `M6-closing-ci-2A` is not changed.
EXACT NEW TESTS (names exact):
- test_the_scorer_matches_a_reveal_by_the_match_text  (tests/test_step4_m4.py: a fake M4-03 line whose first record asked the handle whose earn_when is "looks closely at the lake photograph" counts toward `calendar` when the command has `"match": "lake photograph"`)
- test_without_match_the_scorer_matches_on_earns  (the old rule is unchanged for a command without `match`)
- test_the_real_m4_cases_file_gives_m4_03_a_match  (reads the real cases.json: M4-03 has match "lake photograph" and every other M4 command has none)
- test_the_2a_reveal_check_is_a_first_look  (tests/test_step4_cues.py: the group's command is exactly "Inspect the inspector badges closely.", its prelude has no inspection of the badges, and `M6-closing-ci-2A` is byte-equal to the committed one)
- test_the_2a_reveal_check_request_offers_the_badge_reveal  (the dry-run request of `M6-reveal-ci-2A` offers the opportunity whose reveal id is k_sl_2a_e_r1, and the model-facing command text is the new one)
- test_the_other_m6_groups_are_unchanged_by_the_reveal_rebuild  (the dry-run rows of every other group equal the committed frozen rows for them)
''' + REFREEZE_SPEC + r'''
After the re-freeze only the `M6-reveal-ci-2A` rows of dry/m6/payloads.jsonl may differ; every other M6 row and every gate S, M3, M4, M8, M7 and C file stays byte-identical; only the m6 hash entry of frozen-sha256.json changes. Say in your final message how many rows changed.
'''
names = ["test_the_scorer_matches_a_reveal_by_the_match_text","test_without_match_the_scorer_matches_on_earns","test_the_real_m4_cases_file_gives_m4_03_a_match","test_the_2a_reveal_check_is_a_first_look","test_the_2a_reveal_check_request_offers_the_badge_reveal","test_the_other_m6_groups_are_unchanged_by_the_reveal_rebuild"]
CHECK = DRY_FROZEN + r'''git diff --quiet HEAD -- .plans/new-game-plan/step4-run/dry/payloads.jsonl .plans/new-game-plan/step4-run/dry/m7/payloads.jsonl .plans/new-game-plan/step4-run/dry/c/payloads.jsonl || { echo "only dry/m6/payloads.jsonl may change"; exit 1; }
$PY -m storygame.runtime.step4_m4 score --cases $R/cases.json --payloads $R/dry/payloads.jsonl --lines $R/live/lines-m4.jsonl --out $W/out/m4score.json > /dev/null 2>&1 || true
$PY - <<E
import json
d=json.load(open("$W/out/m4score.json"))
assert d["earning"]["asked_right"]==17 and d["earning"]["per_discovery"]["calendar"]["asked_right"]==5, d["earning"]
assert d["passes"] is True, d
E
'''
allowed="^storygame/runtime/step4_m4\\.py$|^tests/|^\\.plans/new-game-plan/step4-run/cases(-m6)?\\.json$|^\\.plans/new-game-plan/step4-run/dry/m6/|^\\.plans/new-game-plan/step4-run/frozen-sha256\\.json$"
write("t31", manifest("t31", SPEC, CHECK, allowed, "M4-03 counts toward the calendar discovery; the saved official M4 lines rescore 17 of 18 and pass; the 2A reveal check is a first look; only its M6 rows and hash change.", names, 2400, 4))
