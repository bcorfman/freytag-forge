from common import *
from sf_common import HEAD_CODE_DUMP

# SFT14 (owner stop plan, 2026-12-15): the screenplay request-lists trial is not adopted (1C: B3 ties A2 on grants but
# fails rule 6 on handoff telling, 28/28 vs 25/28, adjust round already used). Retire everything that exists only for
# the trial; keep the SFT5 move rule, the SF1-SF6 consolidation tooling, the pinned run records and all data under
# .plans. Found free before writing:
# - Only trial commits touched draft_request.py, draft_wire.py, step4_cues.py, step4_live_cues.py and
#   packages/worldkeeper/tests/test_scene_view.py since the trial base 2f0e3545, so each is restored byte for byte.
# - model.py also holds SFT5's unplaceable_move_reason (kept); only World.placed_people goes (its one caller is the
#   trial block in draft_request.py).
# - The replay audit (scripts/screenplay_replay_audit.py) is retired too: its trial rows need the deleted switch, its
#   result is recorded (.plans/new-game-plan/step4-run/screenplay-allscenes/replay.md: 0 changed, 18 improved), and
#   the move rule keeps its own tests, including the 12-turn replay fixture.
# - sync_derived verifies finished-proof records by hash only (PROOF_RECORDS against frozen-sha256.json), so the
#   m7-sfa..m7-sfo records stay pinned with no trial code.
BASE = "2f0e3545"
RESTORE = ["storygame/runtime/draft_request.py", "storygame/runtime/draft_wire.py", "storygame/runtime/step4_cues.py",
           "storygame/runtime/step4_live_cues.py", "packages/worldkeeper/tests/test_scene_view.py"]
DELETE = ["storygame/runtime/draft_screenplay.py", "scripts/step4_1c_trial_run.py", "scripts/screenplay_trial_score.py",
          "scripts/screenplay_trial_blind_sheet.py", "scripts/screenplay_sweep_score.py", "scripts/screenplay_scene_audit.py",
          "scripts/screenplay_replay_audit.py", "tests/test_screenplay_licensed_terms.py",
          "tests/test_screenplay_replay_audit.py", "tests/test_screenplay_scene_audit.py",
          "tests/test_screenplay_sweep_score.py", "tests/test_screenplay_trial_b3.py",
          "tests/test_screenplay_trial_briefing.py", "tests/test_screenplay_trial_harness.py",
          "tests/test_screenplay_trial_n_o.py", "tests/test_screenplay_trial_omit.py",
          "tests/test_screenplay_trial_request.py", "tests/test_screenplay_trial_sweep.py"]
EXEMPTIONS = [f"scripts/mutation_exemptions/sft{n}.json" for n in ("2b", "2c", "3", "6", "7", "8", "9", "10", "11", "12", "13")]
GONE_NAMES = ["draft_screenplay", "screenplay_form", "SCREENPLAY_FORM", "ScreenplayForm", "BRIEFING_LINES",
              "blocked_terms_for_state", "blocked_terms_for_scene", "shown_beat_texts", "ShownCandidate", "contains_blocked",
              "placed_people", "line_settings", "request_form", "line_rule", "briefing_omit", "standing_facts",
              "already_shown", "not_known_yet", "_screenplay_block", "step4_1c_trial_run", "screenplay_trial_score",
              "screenplay_trial_blind_sheet", "screenplay_sweep_score", "screenplay_scene_audit", "screenplay_replay_audit"]

SPEC = r'''TASK SFT14 (retire the screenplay request-lists trial; owner stop plan 2026-12-15; free, no model or network call). Only this one Ringer run is going; any parallel pytest uses at most `-n 16`; use `-n 0` for targeted runs.

WHY. The trial added three lists to the narrator's request (STANDING FACTS, ALREADY SHOWN, NOT KNOWN YET) behind a switch that was off by default. On scene 1C the best arm tied today's request on grants but failed the pre-registered bar, and the adjust round was used, so the lists are not adopted. Code that exists only for the trial goes. KEEP: the engine's unplaceable-move rule (World.unplaceable_move_reason, the turn record's dropped_moves, tests/test_unplaceable_moves.py and its fixture), the story consolidation tooling, every run record and result under .plans, and the pinned finished-proof records in storygame/runtime/sync_derived.py PROOF_RECORDS with their frozen-sha256.json entries.

STEPS
1. Restore these files byte for byte to the trial base commit (only trial commits changed them since). Run each command on its own line:
''' + "".join(f"git show {BASE}:{p} > {p}\n" for p in RESTORE) + r'''2. Delete these files:
''' + "".join(f"git rm -q {p}\n" for p in DELETE + EXEMPTIONS) + r'''3. packages/worldkeeper/src/worldkeeper/model.py: delete `World.placed_people` only. Keep `unplaceable_move_reason` and everything else.
4. tests/test_unplaceable_moves.py: it builds its state from the C6 group of .plans/new-game-plan/step4-run/cases-m7-sfb.json and runs inside `line_settings(GROUP, 1)`, which no longer exists. Build the group from an allow-list of keys only, `{key: source[key] for key in ("id", "cue", "story", "scene", "prelude", "expect_lines", "samples", "commands")}` (do not name the retired keys anywhere: the check greps for them), and pass `line_index=len(GROUP["prelude"]) + 1` to run_draft_line directly (the same line the old own-line rule chose). Every assertion stays as it is, and every test in the file must still pass.
5. tests/shard_durations.json: remove the rows of the deleted test files (no other change).
6. docs/retired-code.md: add one row at the end of the "Removed" table, in its format (What it was for | Paths | Last commit with it | On GitHub), where "Last commit with it" is the short hash of the commit your work starts from (`git rev-parse --short HEAD`) and "On GitHub" is "yes, on branch screenplay-allscenes". What it was for, in plain words: "The screenplay-form request trial: a switch that added STANDING FACTS, ALREADY SHOWN and NOT KNOWN YET lists (and their instruction lines) to the narrator's request, the 1C trial driver, its scorers, blind sheet, all-scenes audit and replay audit. Not adopted: on 1C the lists cost the clue check while NOT KNOWN YET was sent (1 of 6 against 6 of 6) and, without it, tied today's request but told the handoff in the model's words more often (28 of 28 against 25 of 28). The trial found and fixed a real engine fault, kept: a person's move to a spot the world cannot hold her in is dropped and recorded instead of failing the turn. Results: .plans/new-game-plan/screenplay-form-trial-results.md, -rootcause.md, -allscenes-design.md and step4-run/ (cases, frozen requests, live lines and scores for m7-sfa to m7-sfo)." Paths: list every deleted path and "World.placed_people".
7. Run `.venv/bin/python -m storygame.runtime.sync_derived --check`; it must be clean (the proof records stay pinned by hash; shard durations match the remaining test files).
No new test file is needed: this task only deletes code. The check proves the names are gone, nothing imports them, requests are byte-identical and the quick tier passes.
Edit only the files named above. Never touch anything under .plans, data or scripts/ringer.
'''
names = []
gone_grep = "|".join(GONE_NAMES)
CHECK = r'''bad=$(git status --porcelain --untracked-files=all -- data tests/golden .plans scripts/ringer || true)
[ -z "$bad" ] || { echo "no story, plan or Ringer file may change: $bad"; exit 1; }
''' + "".join(f'test ! -e {p} || {{ echo "{p} must be deleted"; exit 1; }}\n' for p in DELETE + EXEMPTIONS) + r'''test -f scripts/mutation_exemptions/sft5.json || { echo "the SFT5 exemption file must stay"; exit 1; }
''' + "".join(f'git show {BASE}:{p} > $W/out/base.txt\ncmp $W/out/base.txt {p} || {{ echo "{p} must equal its {BASE} version"; exit 1; }}\n' for p in RESTORE) + r'''found=$(grep -rn --include=*.py -E "''' + gone_grep + r'''" storygame packages scripts tests | grep -v "^scripts/ringer/" || true)
[ -z "$found" ] || { echo "retired names still used: $found"; exit 1; }
grep -q "def unplaceable_move_reason" packages/worldkeeper/src/worldkeeper/model.py || { echo "the SFT5 world rule must stay"; exit 1; }
if grep -n "def placed_people" packages/worldkeeper/src/worldkeeper/model.py; then echo "World.placed_people must be removed"; exit 1; fi
test -f tests/test_unplaceable_moves.py || { echo "the move-rule tests must stay"; exit 1; }
test -f tests/fixtures/screenplay_c6_rejected_replies.json || { echo "the move-rule replay fixture must stay"; exit 1; }
grep -q "World.placed_people" docs/retired-code.md || { echo "docs/retired-code.md needs the bookmark row"; exit 1; }
grep -q "screenplay-form request trial" docs/retired-code.md || { echo "docs/retired-code.md needs the bookmark row"; exit 1; }
''' + HEAD_CODE_DUMP + DRY_SAME + r'''timeout 400 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { cat $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
grep -q "proof_records: unchanged" $W/out/sync.log || { cat $W/out/sync.log; echo "the finished-proof records must still be verified"; exit 1; }
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 16 -rs tests/test_unplaceable_moves.py tests/test_sync_derived.py tests/test_step4_cues.py tests/test_step4_live_cues.py tests/test_draft_wire.py tests/test_draft_request.py packages/worldkeeper/tests > $W/out/wide.log 2>&1 || { tail -40 $W/out/wide.log; exit 1; }
if grep -q -i " skipped" $W/out/wide.log; then tail -10 $W/out/wide.log; echo "a kept test was skipped"; exit 1; fi
tail -1 $W/out/wide.log
'''
allowed = ("^storygame/runtime/draft_request\\.py$|^storygame/runtime/draft_wire\\.py$|^storygame/runtime/step4_cues\\.py$"
           "|^storygame/runtime/step4_live_cues\\.py$|^storygame/runtime/draft_screenplay\\.py$"
           "|^packages/worldkeeper/src/worldkeeper/model\\.py$|^packages/worldkeeper/tests/test_scene_view\\.py$"
           "|^scripts/step4_1c_trial_run\\.py$|^scripts/screenplay_[a-z_]+\\.py$|^tests/test_screenplay_[a-z0-9_]+\\.py$"
           "|^tests/test_unplaceable_moves\\.py$|^tests/shard_durations\\.json$|^docs/retired-code\\.md$"
           "|^scripts/mutation_exemptions/sft(2b|2c|3|6|7|8|9|10|11|12|13)\\.json$")
m = manifest("sft14", SPEC, CHECK, allowed, "The screenplay request-lists trial is retired: its switch, request and render wiring, harness options, driver, scorers, audits, tests and exemptions are gone and bookmarked in docs/retired-code.md; the five touched runtime and test files equal their pre-trial versions; the move rule, its tests and the pinned run records stay; requests, the package and sync_derived are unchanged and the quick tier passes.", names, 5400, 16)
task = m["tasks"][0]
task["check"] = task["check"].replace("-le 1100 ] || { echo \"check took $((end-start)) s, budget 1100 s\"", "-le 2700 ] || { echo \"check took $((end-start)) s, budget 2700 s\"")
assert "budget 2700 s" in task["check"]
task["check_timeout_s"] = 3000
write("sft14", m)
