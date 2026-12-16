from common import *

# Blockers from playthroughs 2 and 3 (.plans/new-game-plan/stg-playthrough-*). Disjoint files, run side by side.
MOVE = r'''TASK STG-MOVE (no real model or network call). Another Ringer run edits story data and the frozen step4 request files: do not touch data/stories or .plans, and do not change any text the first draft request sends.

PROBLEM (recorded raw replies in .plans/new-game-plan/stg-playthrough-2-3-ledger.jsonl): for "Go outside to my truck.", "Walk to the truck.", "Get into the truck." the model's prose takes the player character out, its reply lists the character in attempt.relocates, but changes is empty. The turn commits, the character stays in the kitchen, and the story cannot be finished.

CHANGE: when a draft reply's attempt.relocates names the player character and no change moves the player character (directly, or by putting them in or on something elsewhere), treat it as a problem for the ONE existing repair, with a problem line built from names only: you listed <name> in attempt.relocates but no change moves <name>; if the draft takes <name> to another place, add a place change for <name> to a place listed in PLACES; if it does not, leave <name> out of relocates and write that <name> stays. It never fails a turn: if no repair is available or the repaired reply still lists no move, publish exactly what would be published today. No use of the old route code (travel.md D2), and no code reads the prose for places (D13). Story-agnostic.
RESULT, proven in the new file tests/test_draft_missing_move.py with a fake model on the real 1A start: (a) first reply = the recorded "Walk to the truck." reply, repair adds {"op":"place","thing":"Kristin","to":"outside the house","by":"Kristin"} -> Kristin is outside the house afterwards; then a next line that moves her laptop from the truck to her is accepted and she holds it (if the engine refuses either, that is a second defect: find and fix it, and say what it was); (b) a repair that again lists no move still publishes prose, not a fallback; (c) a reply that relocates only a thing is untouched. Required test names: test_a_listed_but_missing_move_is_repaired, test_an_unrepaired_missing_move_still_publishes, test_relocating_only_a_thing_needs_no_repair, test_the_laptop_can_be_fetched_from_the_truck. Add its shard_durations row.
Edit only: storygame/runtime/draft_*.py, storygame/runtime/draft_travel.py, packages/worldkeeper (only for a proven second defect), tests/, scripts/mutation_exemptions/stg-move.json.
'''
STORY = r'''TASK STG-STORY (no model or network call). Read docs/scene-fixing-guide.md first. Another Ringer run edits storygame/runtime/draft_*.py and new tests/test_draft_missing_move.py: do not touch those.

Two story-data faults seen in a real playthrough (.plans/new-game-plan/stg-playthrough-2.md and 3):
1. Scene 1A: the patrol beat (SL-1A-A drawer realization, when the officer handles the drawer) sets drawer facts, and the claims then appear to the model as "Kristin opens the drawer." and "Kristin closes the drawer and finds a gap." although she did neither, so her own drawer commands are refused as contradicting them. Change ONLY the `says` text of those two claims (ids k_sl_1a_f_r1 and k_sl_1a_f_r3 in data/stories/continuity-initiative/source/scenes/1A.yaml) to:
     k_sl_1a_f_r1: The workstation drawer has been opened.
     k_sl_1a_f_r3: The closed drawer sits high, with a gap beneath it.
   Use these words exactly (if the story source requires a variable for a name, keep the meaning). Leave their earn conditions, facts and ids as they are. If other claims in 1A state as the player's own act something a beat can also bring about, list them in your final message; do not edit them.
2. The second patrol officer has no name, so the player reads "Officer2 and Walt are nearby." Give that character the display name "second officer" (lower case, the way other descriptive names in the catalog are written) so no request and no published text shows the id. Check the same for any other entity of either story whose display name is just its id with a digit; fix only this story's, list the rest.
Edit story source only with the story CLI, then `.venv/bin/python -m storygame.runtime.entry_snapshots write`.
RESULT, proven in the new file tests/test_1a_playthrough_story.py. Required test names: test_drawer_claims_do_not_say_who_acted, test_the_second_officer_is_shown_by_a_name. Add its shard_durations row.

''' + REFREEZE_SPEC + r'''
Edit only: data/stories/continuity-initiative (through the CLI and the generated files), tests/ (except the file named above for the other run), .plans/new-game-plan/step4-run (re-freeze only), .plans/qualification/coverage-ledger.md (only if its test says it is stale), scripts/mutation_exemptions/stg-story.json.
'''
MOVE_CHECK = r'''[ -z "$(git status --porcelain -- data/stories .plans storygame/web_demo.py frontend)" ] || { echo "files outside this task changed"; exit 1; }
''' + DRY_SAME
STORY_CHECK = r'''grep -q 'The workstation drawer has been opened.' data/stories/continuity-initiative/source/scenes/1A.yaml || { echo "first claim line not updated"; exit 1; }
grep -q 'The closed drawer sits high, with a gap beneath it.' data/stories/continuity-initiative/source/scenes/1A.yaml || { echo "second claim line not updated"; exit 1; }
[ -z "$(git status --porcelain -- storygame frontend)" ] || { echo "code changed in a story-only task"; exit 1; }
''' + DRY_FROZEN
write("stg-move", manifest("stg-move", MOVE, MOVE_CHECK,
      r"^storygame/runtime/draft_[a-z_]+\.py$|^packages/worldkeeper/|^tests/",
      "A listed but missing move of the player character is repaired", [
          "test_a_listed_but_missing_move_is_repaired", "test_an_unrepaired_missing_move_still_publishes",
          "test_relocating_only_a_thing_needs_no_repair", "test_the_laptop_can_be_fetched_from_the_truck"], timeout=3600, n=8))
write("stg-story", manifest("stg-story", STORY, STORY_CHECK,
      r"^data/stories/continuity-initiative/|^tests/|^\.plans/new-game-plan/step4-run/|^\.plans/qualification/coverage-ledger\.md$",
      "Drawer claims no longer say who acted; the second officer has a name", [
          "test_drawer_claims_do_not_say_who_acted", "test_the_second_officer_is_shown_by_a_name"], timeout=3000))
