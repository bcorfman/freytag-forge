from common import *

# Owner, 2026-12-16: the three fixes Opus proposed after the second walk, and a longer finale.
SPEC = r'''TASK FINALE-FIXES (no real model or network call). Recorded requests, replies and reviews are JSON lines in .plans/new-game-plan/walk-1-ledger.jsonl (fields kind, user, reply); the transcript is .plans/new-game-plan/walk-2-from-opening.md. Shared runtime code stays story-agnostic. No new model call; do not parse reply phrases; add no instruction line to the request.

A. An objection that names no fact does not count. Real case, 3A, "Go to the medical level.": the reviewer returned a conflict with caused_by command and no fact handle; it was counted as review_conflict, the one repair told the narrator to show the attempt failing, and the turn ended "That did not work". In draft_judge.py and the review-repair helper in draft_turn.py treat a conflict with no fact as uncertain (recorded, never a refusal, never a repair line). Test by replaying that recorded draft, review and a repaired draft that lists the move: she ends up in the medical level.

B. 3C's entry says Josephine's evidence package is ready to send, but no such thing exists, so the game told the narrator "there is no evidence package here; show the player not finding it". Through the story CLI declare the evidence package (also answering to "Josephine's evidence package") ready at the national broadcast controls, and a fixed thing for those broadcast controls (also answering to "national broadcast controls", "news networks", "networks"), both present in 3C from the start. Pick names that collide with no other thing. The recorded first reply to "Send the evidence package from the broadcast controls." must then commit with no repair (its place change into something that cannot hold it is already dropped by the engine); if it does not, make the smallest story change that lets it, and say what.

C. storygame/runtime/draft_travel.py `reachable_listing` keeps six places by closeness, so from the executive office the maintenance network (captives, drainage pumps, barrier) was never shown. List first the reachable places that hold the CURRENT scene's own placed people and things, then fill the remaining slots by closeness, and keep the result in closeness order. Still at most six.

D. The finale's flood carries everyone out at scene turn 10, too soon. Through the story CLI move it to turn 15 in scene 3C only: the beats at turn 9 move to 14 and those at turn 10 to 15; the beat at turn 4 stays; the missed-window recovery storylet window moves by 5 (earliest 14, target 15, latest 18); the pump-and-barrier storylet keeps its target and gets latest_turn 14; the scene's turns nudge and handoff each move by 5. Keep the other windows unless a story validation or pacing test requires otherwise, and say what you changed.


E. Reading the held card indoors still does not walk her. Reproduce: .venv/bin/python .plans/new-game-plan/truck-card-repro.py (she holds the memory card itself; today she stays in the kitchen and the files are not offered). _prepare_vehicle_seated_use in draft_turn.py only counts a held thing that is in a discovery's `reach` or is a fallback for one of its things. A held thing the discovery itself lists, together with a use_seated thing in its `reach`, must count. "Show the memory card to Frank." still moves nobody. The existing test used her friend's phone and so missed this.

''' + REFREEZE_SPEC + r'''
Required tests in the new file tests/test_draft_finale_fixes.py: test_an_objection_that_names_no_fact_does_not_fail_the_turn, test_an_objection_that_names_no_fact_asks_for_no_forced_failure, test_the_recorded_medical_level_replies_move_her, test_the_evidence_package_is_in_the_finale, test_sending_the_evidence_package_commits, test_places_with_the_scenes_own_people_and_things_are_listed_first, test_the_executive_office_listing_shows_the_captives_and_pumps, test_the_flood_waits_until_the_fifteenth_turn, test_reading_the_held_memory_card_indoors_walks_and_offers_the_files. Add its shard_durations row. Update old tests that pin the replaced behaviour.
Edit only: storygame/runtime/draft_judge.py, draft_turn.py, draft_travel.py, data/stories/continuity-initiative (through the CLI and generated files), tests/, .plans/new-game-plan/step4-run (re-freeze only), .plans/qualification/coverage-ledger.md (only if its test says it is stale), scripts/mutation_exemptions/finale-fixes.json.
'''
CHECK = r'''$PY .plans/new-game-plan/truck-card-repro.py > $W/out/card.log 2>&1 || { tail -12 $W/out/card.log; echo "holding the card indoors and reading it must seat her and offer the files"; exit 1; }
grep -rqi --include='*.yaml' 'evidence package' data/stories/continuity-initiative/source/catalog.yaml || { echo "no evidence package declared in the catalog"; exit 1; }
[ -z "$(git status --porcelain -- frontend storygame/web_demo.py packages)" ] || { echo "files outside this task changed"; exit 1; }
''' + DRY_FROZEN
write("finale-fixes", manifest("finale-fixes", SPEC, CHECK,
      r"^data/stories/continuity-initiative/|^storygame/runtime/draft_(judge|turn|travel)\.py$|^tests/|^\.plans/new-game-plan/step4-run/|^\.plans/qualification/coverage-ledger\.md$",
      "The finale shows its people and things, lasts longer, and an objection with no fact fails nothing", [
          "test_an_objection_that_names_no_fact_does_not_fail_the_turn", "test_an_objection_that_names_no_fact_asks_for_no_forced_failure",
          "test_the_recorded_medical_level_replies_move_her", "test_the_evidence_package_is_in_the_finale",
          "test_sending_the_evidence_package_commits", "test_places_with_the_scenes_own_people_and_things_are_listed_first",
          "test_the_executive_office_listing_shows_the_captives_and_pumps", "test_the_flood_waits_until_the_fifteenth_turn",
          "test_reading_the_held_memory_card_indoors_walks_and_offers_the_files"], timeout=3600, n=16))
