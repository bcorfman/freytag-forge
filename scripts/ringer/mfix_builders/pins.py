from light import *

# One change: bring old tests and one scoring script in line with the reply-check and drawer-clue work.
START = "/home/bcorfman/dev/ringer-work/reply-check-pins/start.patch"
FILES = "tests/test_1a_arrival_glance.py tests/test_1a_gap_pointer.py tests/test_affordance_map.py tests/test_draft_warning_cases.py tests/test_draft_line_cases.py tests/test_bench.py tests/test_drawer_avoidance_repro.py tests/test_draft_case_scores.py tests/test_knowledge_projection.py tests/test_draft_lines.py tests/test_place_scoped_feed.py tests/test_seating.py tests/test_step4_cues.py tests/test_step4_m5.py tests/test_story_golden.py tests/test_live_baseline_evidence.py tests/test_sync_derived.py tests/test_step4_live_cues.py tests/test_web_demo.py"
SPEC = r'''TASK REPLY-CHECK-PINS (no real model or network call). Earlier work is saved as a patch. FIRST apply it, leaving it uncommitted:
  git apply --whitespace=nowarn ''' + START + r'''
It changed two things on purpose: (1) the reply check (reviewer call) now runs only for a claimed discovery the game did not grant itself, decides only discovery_met, and a denial commits the first reply without the discovery and with no repair; (2) 1A's opening now mentions the drawer, the workstation discovery has one more sentence, and there is one new discovery (the KMS initials), so the knowledge count went from 125 to 126.
32 tests in these files now fail: ''' + FILES + r'''
Run them first: .venv/bin/python -m pytest -q -p no:cacheprovider -n 8 --tb=short <those files>. Make them pass. Known causes: expected old opening text; golden counts (refresh with .venv/bin/python scripts/story_golden.py --write); pinned lists of 1A discovery ids, choices and byte-identical request baselines; draft case files and fake-model scripts that expect a review call, a review refusal or a retry that no longer happens (change the expected calls, keep every other assertion; delete a case only when the behaviour it pins is gone); pinned frozen M6/M7 counts; storygame/runtime/step4_m5.py reads ReviewReply.answers_command and record fields that no longer exist (remove that reading, keep old saved logs loading); tests/test_bench.py's overlay makes invalid YAML from the new 1A.yaml (find why; keep the test's meaning); tests/test_web_demo.py expects a state that differs.
Do not weaken a test of behaviour that stays. If a failure shows a real defect in the changed code, fix the code. In your final message list each file and why it failed, and name anything that was a real defect. Never call a failure "existing": the untouched tree passes all of these. This is ONE change: fix nothing else.
'''
CHECK = r'''timeout 700 $PY -m pytest -q -p no:cacheprovider -n 8 ''' + FILES + r''' tests/test_draft_reply_check.py > $W/out/old.log 2>&1 || { tail -40 $W/out/old.log; exit 1; }
[ -z "$(git status --porcelain -- frontend storygame/web_demo.py storygame/runtime/seating.py packages)" ] || { echo "files outside this task changed"; exit 1; }
''' + DRY_FROZEN
light("reply-check-pins", SPEC, CHECK,
      r"^data/stories/continuity-initiative/|^storygame/runtime/|^tests/|^\.plans/new-game-plan/step4-run/|^\.plans/new-game-plan/review-repro\.py$|^\.plans/qualification/coverage-ledger\.md$|^docs/retired-code\.md$|^scripts/mutation_exemptions/reply-check[a-z-]*\.json$",
      "Old tests and the scoring script agree with the new reply check and drawer clue", [])
