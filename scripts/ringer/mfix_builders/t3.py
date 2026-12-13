from common import *
SPEC = r'''TASK (M6 closing, owner-approved design: .plans/new-game-plan/step4-m-fixes-design.md section 2, read it first). The model is no longer asked to settle a thread; the engine settles it and says one written line. Study first: storygame/runtime/draft_cues.py, draft_cue_wiring.py, draft_threads.py (pending_closing_cue, apply_thread_effects, _new_thread), draft_request.py (offered_opportunities), draft_judge.py / draft_pending.py (how a nudge line or reveal text is appended to the published text), and how a character's optional text field is declared, validated, compiled and loaded (follow `narrator_bio` and the scene field `wants` through storygame/story_source/, storygame/story_package/ and docs/markdown-story-authoring).

1. NOT SENT. The closing cue still gets chosen and still goes on the turn's record exactly as today (kind "closing", thread_id, entity_id), so thread bookkeeping (`apply_thread_effects`: paid_off / closed_empty) is unchanged. But `cue_lines` for kind "closing" returns no lines, so no closing sentence reaches the model's request. Delete the `_CLOSING` text and its CUE_LINES entry; update `closing_points_to` users that only existed for that sentence.

2. REVEAL-TURN GUARD. Do not choose a closing cue on a turn that has an offered, still unearned opportunity whose `needs` include the thread's thing (the reveal is the payoff, and today the cue and the reveal say opposite things). Use the same offered-opportunity data the request already builds.

3. THE WRITTEN CLOSE. When a turn ends with a thread event `closed_empty` (not `paid_off`; a paid-off turn appends nothing), append one written line after the published text, the way the nudge line or reveal text is appended (same separation, same record of what was appended):
   - If the thread is a promise and the person it was made to (its promisee) is present (perceivable by the protagonist, same area) and has an authored `kept_promise_line`, append that person's line.
   - Otherwise append the narrator line: "Looking again turns up nothing new." and, when the thread is a promise, add " The promise still stands."
   Store the promisee: `_new_thread` gets a `promisee` field (the bound id of the commitment's `to` person, or None), kept in the thread facts like `promiser`; thread dicts carry it.

4. STORY (story CLI only, then entry snapshots; if the CLI refuses an unknown character field, extend the CLI the minimum needed, with its own tests): add an optional character text field `kept_promise_line` (declare, validate, compile and load it like the other optional character text; document it in docs/markdown-story-authoring). Set it on:
   - theorist: "$theorist looks at what $player is holding. \"Looking at it again will not change it. Keep it the way you said you would.\""
   - friend: "$friend puts a hand on $player's arm. \"There is nothing more to find in it. You told me what you would do with it.\""
   Names are `$` variables exactly as other story text writes them.

5. M6 requests: the closing groups of M6 (M6-closing-ci-2A, 2B, 3B) lose their closing sentence, and the guard may remove a closing entirely (2A's opportunity o2 needs the inspector badges, the thread's thing). Update the Step 4 code and tests that expect a closing line in those requests (storygame/runtime/step4_cues.py, tests/test_step4_cues.py `test_frozen_m6_and_m7_reach_every_line` and others) so they expect no closing sentence and do not count a missing closing line as a setup failure. storygame/runtime/step4_cue_move.py and tests/test_step4_cue_move.py belong to the retired cue-move experiment: if this change breaks them, delete both files and add a row to docs/retired-code.md. List in your final message which M6 closing groups still have a closing cue and which the guard removed.

NEW TESTS (exact names; existing test files near similar tests; fake model replies only):
- test_closing_cue_is_not_sent_to_the_model
- test_closing_is_held_when_the_turn_can_earn_a_reveal_about_the_thing
- test_promise_thread_remembers_who_it_was_made_to
- test_empty_promise_thread_ends_with_the_promisees_line
- test_empty_thread_ends_with_the_narrator_line
- test_paid_off_thread_appends_no_closing_line
- test_kept_promise_lines_are_authored_for_the_theorist_and_friend

''' + REFREEZE_SPEC
CHECK = r'''grep -q "kept_promise_line" data/stories/continuity-initiative/source/catalog.yaml || { echo "kept_promise_line missing from the catalog"; exit 1; }
grep -rq "Looking again turns up nothing new" storygame/runtime || { echo "narrator closing line missing"; exit 1; }
grep -rq "settle it now" storygame/runtime && { echo "the closing sentence is still in the code"; exit 1; }
.venv/bin/python -m storygame.story_cli --story continuity-initiative fmt --check > $W/out/fmt.log 2>&1 || { tail -20 $W/out/fmt.log; exit 1; }
.venv/bin/python -m storygame.story_cli --story continuity-initiative names --check > $W/out/names.log 2>&1 || { tail -20 $W/out/names.log; exit 1; }
before=$(git status --porcelain; git diff | md5sum)
.venv/bin/python -m storygame.runtime.entry_snapshots write > $W/out/snap.log 2>&1 || { tail -20 $W/out/snap.log; exit 1; }
after=$(git status --porcelain; git diff | md5sum)
[ "$before" = "$after" ] || { echo "entry snapshots were not rewritten after the story edits"; exit 1; }
python3 - <<'E'
import json
rows=[json.loads(l) for l in open(".plans/new-game-plan/step4-run/dry/m6/payloads.jsonl")]
bad=[r["case"] for r in rows if "settle it now" in (r["system"]+r["user"])]
assert not bad, bad
E
''' + DRY_FROZEN
names=["test_closing_cue_is_not_sent_to_the_model","test_closing_is_held_when_the_turn_can_earn_a_reveal_about_the_thing","test_promise_thread_remembers_who_it_was_made_to","test_empty_promise_thread_ends_with_the_promisees_line","test_empty_thread_ends_with_the_narrator_line","test_paid_off_thread_appends_no_closing_line","test_kept_promise_lines_are_authored_for_the_theorist_and_friend"]
allowed="^storygame/|^tests/|^data/stories/continuity-initiative/|^docs/|^\\.plans/new-game-plan/step4-run/dry/|^\\.plans/new-game-plan/step4-run/frozen-sha256\\.json$|^\\.plans/qualification/coverage-ledger\\.md$"
m = manifest("t3", SPEC, CHECK, allowed, "The closing sentence is no longer sent to the model, a reveal turn gets no closing, an empty thread ends with the promisee's line or the narrator line, all new tests pass and the frozen requests are rebuilt.", names, 4200)
write("t3", m)
