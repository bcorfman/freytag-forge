from common import *

# Owner, 2026-12-16: no automatic walk. Go to the truck (seated), optionally open the laptop, then plug the card in or read it.
# Indoors the card can be read only if she has brought the laptop in.
SPEC = r'''TASK TRUCK-FLOW (no real model or network call). Reproduce first: .venv/bin/python .plans/new-game-plan/truck-flow-repro.py. Recorded real requests and replies are JSON lines in .plans/new-game-plan/walk-1-ledger.jsonl. Shared runtime code stays story-agnostic; world-only logic is a `World` method in packages/worldkeeper. No new model call, no new instruction line.

A. Remove the automatic walk from the last change on this branch: _prepare_vehicle_seated_use and _SEATED_USE_VERBS in draft_turn.py, the instruction line it adds, and the "lines before the model's prose" path only it uses. Reading, opening or plugging in from indoors moves nobody. KEEP going to the truck (walks and seats her, with the authored seat and laptop lines). Delete test_reading_the_card_indoors_walks_sits_and_offers_the_files and test_showing_the_card_does_not_move_her's now-redundant parts.

B. The card can be read only with the laptop within reach (she sits in the truck with it, or she carries it, indoors or out). In scene 1A, BOTH card discoveries (read the files; play the damaged recording) need player_laptop in `reach`. Through the story CLI reword: the files discovery's earn_when so plugging the card into her laptop counts as well as reading its files (e.g. "plugs $friend's recovered $key_evidence.noun into her laptop or reads the files on it"); the stall fallback_text of federal_program_known so she takes the card out to her truck and reads it on her laptop; the laptop's description so it says it sits within reach of the driver's seat.

C. Plugging in reads it. Recorded case: from the driver's seat, "Plug the memory card into the laptop." -> the reply put the card in the laptop, opened it and claimed the files discovery; the reviewer said discovery_met no, the repair told the narrator it was not earned, and nothing was read. B's wording is the fix for the reviewer. Also: when the laptop is already within her reach and the command (after an optional "please") starts with read, plug, insert, open, check, view, search, load or play and names the card she holds (or, with plug or insert, the card and the laptop), the game opens the closed laptop before building the request, next to _prepare_held_use, as a general rule for a held thing that a discovery lists with a use_seated thing in its reach. It never moves her.

D. The narrator keeps writing that she "gets out of the driver's seat and walks over to the center console". The request says "Place: driver's seat" in CHARACTERS but "Place: outside the house" on the PLAYER line. While the player is in a vehicle seat, the PLAYER line names the seat first, e.g. "- Kristin. Place: driver's seat, outside the house." Unchanged otherwise (story-agnostic).

''' + REFREEZE_SPEC + r'''
Required tests in tests/test_draft_vehicle_seat.py: test_reading_the_card_indoors_without_the_laptop_moves_nobody_and_offers_nothing, test_the_card_is_readable_indoors_once_she_brings_the_laptop_in (take it from the truck through run_draft_line, walk into the house, then read), test_plugging_the_card_in_from_the_seat_opens_the_laptop_and_offers_the_files, test_the_player_line_names_her_seat. Keep the other tests there. Update old tests that pin replaced behaviour.
Edit only: storygame/runtime/ (not seating.py), packages/worldkeeper/, data/stories/continuity-initiative (through the CLI and generated files), tests/, .plans/new-game-plan/step4-run (re-freeze only), .plans/qualification/coverage-ledger.md (only if its test says it is stale), scripts/mutation_exemptions/truck-flow.json.
'''
CHECK = r'''$PY .plans/new-game-plan/truck-flow-repro.py > $W/out/flow.log 2>&1 || { grep -v '^ ' $W/out/flow.log | tail -12; echo "the owner's card rules do not all hold"; exit 1; }
cat $W/out/flow.log
! grep -rn '_prepare_vehicle_seated_use\|_SEATED_USE_VERBS' storygame tests || { echo "the automatic walk is still there"; exit 1; }
[ -z "$(git status --porcelain -- frontend storygame/web_demo.py storygame/runtime/seating.py)" ] || { echo "files outside this task changed"; exit 1; }
$PY .plans/new-game-plan/truck-seat-repro.py > $W/out/repro.log 2>&1 || { tail -20 $W/out/repro.log; exit 1; }
[ "$(grep -c -- '-> committed.*truck_driver_seat' $W/out/repro.log)" -ge 4 ] || { cat $W/out/repro.log; echo "going to the truck must still seat her"; exit 1; }
''' + DRY_FROZEN
write("truck-flow", manifest("truck-flow", SPEC, CHECK,
      r"^data/stories/continuity-initiative/|^storygame/runtime/|^packages/worldkeeper/|^tests/|^\.plans/new-game-plan/step4-run/|^\.plans/qualification/coverage-ledger\.md$",
      "No automatic walk; the card is read with the laptop in reach, and plugging it in reads it", [
          "test_reading_the_card_indoors_without_the_laptop_moves_nobody_and_offers_nothing",
          "test_the_card_is_readable_indoors_once_she_brings_the_laptop_in",
          "test_plugging_the_card_in_from_the_seat_opens_the_laptop_and_offers_the_files",
          "test_the_player_line_names_her_seat"], timeout=3600, n=16))
