from light import *

# Owner, 2026-12-16: the finale fixes Opus proposed, one change per task, run in this order.
NO_PACKAGES = r'''[ -z "$(git status --porcelain -- frontend storygame/web_demo.py packages)" ] || { echo "files outside this task changed"; exit 1; }
'''
INTRO = r'''(no real model or network call). Recorded requests, replies and reviews are JSON lines in .plans/new-game-plan/walk-1-ledger.jsonl (fields kind, user, reply); the transcript is .plans/new-game-plan/walk-2-from-opening.md. Shared runtime code stays story-agnostic. No new model call; do not parse reply phrases; add no instruction line to the request. This is ONE change: fix nothing else.

'''
def tests_line(name, names):
    return f"\nRequired tests in the new file tests/{name}: {', '.join(names)}. Add its shard_durations row. Update old tests that pin the replaced behaviour.\n"

FROZEN_ALLOWED = r"|^\.plans/new-game-plan/step4-run/|^\.plans/qualification/coverage-ledger\.md$"

names = ["test_the_evidence_package_is_in_the_finale", "test_sending_the_evidence_package_commits"]
light("finale-evidence", "TASK FINALE-EVIDENCE " + INTRO + r'''3C's entry says Josephine's evidence package is ready to send, but no such thing exists, so the game told the narrator "there is no evidence package here; show the player not finding it". Through the story CLI declare the evidence package (also answering to "Josephine's evidence package") ready at the national broadcast controls, and a fixed thing for those broadcast controls (also answering to "national broadcast controls", "news networks", "networks"), both present in 3C from the start. Pick names that collide with no other thing. The recorded first reply to "Send the evidence package from the broadcast controls." must then commit with no repair (its place change into something that cannot hold it is already dropped by the engine); if it does not, make the smallest story change that lets it, and say what.
''' + REFREEZE_SPEC + tests_line("test_draft_finale_evidence.py", names) + "Edit only: data/stories/continuity-initiative (through the CLI and generated files), tests/, .plans/new-game-plan/step4-run (re-freeze only), .plans/qualification/coverage-ledger.md (only if its test says it is stale).\n",
    r'''grep -rqi --include='*.yaml' 'evidence package' data/stories/continuity-initiative/source/catalog.yaml || { echo "no evidence package declared in the catalog"; exit 1; }
''' + NO_PACKAGES + DRY_FROZEN,
    r"^data/stories/continuity-initiative/|^tests/" + FROZEN_ALLOWED,
    "The finale's evidence package exists and can be sent", names)

names = ["test_places_with_the_scenes_own_people_and_things_are_listed_first", "test_the_executive_office_listing_shows_the_captives_and_pumps"]
light("finale-places", "TASK FINALE-PLACES " + INTRO + r'''storygame/runtime/draft_travel.py `reachable_listing` keeps six places by closeness, so from the executive office the maintenance network (captives, drainage pumps, barrier) was never shown. List first the reachable places that hold the CURRENT scene's own placed people and things, then fill the remaining slots by closeness, and keep the result in closeness order. Still at most six.
''' + REFREEZE_SPEC + tests_line("test_draft_finale_places.py", names) + "Edit only: storygame/runtime/draft_travel.py, tests/, .plans/new-game-plan/step4-run (re-freeze only), .plans/qualification/coverage-ledger.md (only if its test says it is stale).\n",
    NO_PACKAGES + DRY_FROZEN,
    r"^storygame/runtime/draft_travel\.py$|^tests/" + FROZEN_ALLOWED,
    "Places holding the scene's own people and things are listed first", names)

names = ["test_the_flood_waits_until_the_fifteenth_turn"]
light("finale-flood", "TASK FINALE-FLOOD " + INTRO + r'''The finale's flood carries everyone out at scene turn 10, too soon. Through the story CLI move it to turn 15 in scene 3C only: the beats at turn 9 move to 14 and those at turn 10 to 15; the beat at turn 4 stays; the missed-window recovery storylet window moves by 5 (earliest 14, target 15, latest 18); the pump-and-barrier storylet keeps its target and gets latest_turn 14; the scene's turns nudge and handoff each move by 5. Keep the other windows unless a story validation or pacing test requires otherwise, and say what you changed.
''' + REFREEZE_SPEC + tests_line("test_draft_finale_flood.py", names) + "Edit only: data/stories/continuity-initiative (through the CLI and generated files), tests/, .plans/new-game-plan/step4-run (re-freeze only), .plans/qualification/coverage-ledger.md (only if its test says it is stale).\n",
    NO_PACKAGES + DRY_FROZEN,
    r"^data/stories/continuity-initiative/|^tests/" + FROZEN_ALLOWED,
    "The finale's flood comes at turn 15", names)
