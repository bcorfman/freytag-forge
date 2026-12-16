from common import *

# Owner, 2026-12-16: "head out to the truck" must seat her, and plugging in or reading the card must read it, every time.
SPEC = r'''TASK TRUCK-SURE (no real model or network call). Reproduce first: .venv/bin/python .plans/new-game-plan/truck-sure-repro.py. Both misses were seen with the real narrator: it often reports that nobody moved (attempt.relocates empty, no change), and its reviewer says a correct plug-in did not earn the discovery, or invents a conflict. Make the GAME decide both. Shared runtime code stays story-agnostic; world-only logic is a `World` method in packages/worldkeeper; no new model call; no new instruction line; the request sent to the model does not change.

A. Going to her own vehicle. When the command (after an optional "please") starts with a going verb (go, head, walk, run, get, climb, return, step, hop; also "head out", "go out", "walk out") followed by "to", "into", "in" or "back to" and then names the protagonist's OWN vehicle or a seat in it, she is not already aboard, the vehicle is reachable and no accepted change already moves her: the game adds the move itself after the reply (the existing walk-and-board move), whatever attempt.about and attempt.relocates say. Extend the rule already in draft_turn.py/draft_judge.py; do not add a second mechanism. "Look at the truck", "Ask Frank about the truck", "Get out of the truck", "Go to the kitchen" add nothing.

B. Using a held thing at its device. A held thing that a still-unearned discovery lists with a use_seated thing in its `reach`, with that use_seated thing within the protagonist's reach, and a command (after an optional "please") starting with plug, insert, read, view or check that names the held thing (the same names the open-the-laptop step already matches): the game grants the FIRST such eligible discovery in authored order this turn, whether or not the reply claimed it, and the reviewer's discovery_met and conflicts never refuse that turn or ask for a repair. The authored discovery text is published as for any earned discovery. A reply that claimed a different discovery keeps only the granted one. Nothing is granted for "open the laptop", "show the card to Frank", "play the recording", or with the device out of reach.

''' + REFREEZE_SPEC + r'''
Required tests in tests/test_draft_vehicle_seat.py: test_going_to_the_truck_seats_her_when_the_reply_reports_no_move, test_looking_or_asking_about_the_truck_moves_nobody, test_plugging_the_card_in_reads_it_whatever_the_reviewer_says, test_reading_the_card_at_the_laptop_needs_no_claim_from_the_reply, test_nothing_is_granted_when_the_laptop_is_out_of_reach_or_the_card_is_not_used. Update old tests that pin replaced behaviour.
Edit only: storygame/runtime/ (not seating.py), packages/worldkeeper/, tests/, .plans/new-game-plan/step4-run (re-freeze only, if a rebuild differs), scripts/mutation_exemptions/truck-sure.json.
'''
CHECK = r'''$PY .plans/new-game-plan/truck-sure-repro.py > $W/out/sure.log 2>&1 || { grep '^FAIL' $W/out/sure.log | cut -c1-200; echo "the game does not yet decide both itself"; exit 1; }
$PY .plans/new-game-plan/truck-flow-repro.py > $W/out/flow.log 2>&1 || { grep -v '^ ' $W/out/flow.log | tail -12; exit 1; }
[ -z "$(git status --porcelain -- frontend data storygame/web_demo.py storygame/runtime/seating.py)" ] || { echo "files outside this task changed"; exit 1; }
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 6 tests/test_cloudflare_transport.py tests/test_journey_prefix_equivalence.py tests/story_source/test_cli_edit_addresses.py > $W/out/old.log 2>&1 || { tail -30 $W/out/old.log; exit 1; }
''' + DRY_FROZEN
write("truck-sure", manifest("truck-sure", SPEC, CHECK,
      r"^storygame/runtime/|^packages/worldkeeper/|^tests/|^\.plans/new-game-plan/step4-run/",
      "Going to the truck always seats her; plugging in or reading the card always reads it", [
          "test_going_to_the_truck_seats_her_when_the_reply_reports_no_move",
          "test_looking_or_asking_about_the_truck_moves_nobody",
          "test_plugging_the_card_in_reads_it_whatever_the_reviewer_says",
          "test_reading_the_card_at_the_laptop_needs_no_claim_from_the_reply",
          "test_nothing_is_granted_when_the_laptop_is_out_of_reach_or_the_card_is_not_used"], timeout=2700, n=16))
