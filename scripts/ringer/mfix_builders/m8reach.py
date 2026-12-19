from light import *

# Owner, 2026-12-18 (M8 crafting design, task 1 change i): a thing made from other things may only be made from
# sources the player character can reach. Design: .plans/new-game-plan/step4-m8-crafting-design.md section 2 item 5.
SPEC = r'''TASK M8REACH (no model or network call). One change: the sources named in an addition's made_from must be within the protagonist's reach.

Edit only storygame/runtime/draft_additions.py and tests/test_draft_player_named.py (existing tests that pin the old behaviour may be updated in tests/test_draft_*.py).

TODAY: `_validate_command_named_additions` in storygame/runtime/draft_additions.py refuses a made_from source only when it is not a bound known thing, is not named in the command, or is the addition's own parent. It never asks whether the player character can reach the source. Reproduced free on today's code: the command "Fold the house gate into a paper airplane." with an addition named "paper airplane" (parent the protagonist's first name as the existing tests write it, made_from ["house gate"]) is accepted and the airplane exists, although the house gate is in another place and `World.can_reach(protagonist, house_gate)` is false.

CHANGE: in that same loop over `addition.made_from`, after the existing three tests, also refuse with the same refusal (`_refusal("player_named_creation", field)`) when the source is not within reach. Get the world with `world_for(state.package, state.facts)` (already imported in this module) and the protagonist with `state.package.world.protagonist_id`; test reach with `world.can_reach(protagonist, source.entity_id).ok`, exactly as storygame/runtime/draft_changes.py does at its line 281. Do not add any new World method, do not edit packages/worldkeeper, do not touch any other function, and do not change any request or instruction text. A source that is reachable behaves exactly as today.

NEW TESTS, in tests/test_draft_player_named.py, written first and using the file's existing helpers (state_for, reply, addition, run, FakeModel) in the same style as `test_made_from_allows_a_thing_made_from_a_known_named_thing`:
1. test_made_from_source_out_of_reach_is_refused: command "Fold the house gate into a paper airplane.", one draft reply with additions [addition("paper airplane", parent=sw("$player.first"), made_from=["house gate"])]. Assertions: the string "player_named_creation" is among the refusal codes of result.records[0].refusals (use the record field the existing tests in this file read for refusal codes; read test_player_named_creation_is_dropped_without_an_entity for the pattern), AND `world_for(state.package, state.facts).matching_ids("paper airplane")` is empty. If "house gate" does not bind in the entry state this file's state_for() builds, find a thing named in the story that is placed in another place than the kitchen (search the story catalog with the Serena search tool or grep data/stories/continuity-initiative/source/*.yaml for a thing whose place is not the kitchen) and use that name in the command and in made_from instead; keep the assertions.
2. test_made_from_source_in_reach_is_still_accepted: command "Tear a strip from the wall calendar to make a bookmark.", additions [addition("bookmark", parent=sw("$player.first"), made_from=["wall calendar"])]. Assertions: result.records[0].stop is None AND `world_for(state.package, state.facts).matching_ids("bookmark")` is not empty.
Both new tests must run in under 10 seconds each; time them (`pytest --durations=5`) and report any over 10 s in your final message.

Do not run the whole test suite. Do not edit tests/shard_durations.json (no new test file is created).
'''
CHECK = r'''grep -q "can_reach" storygame/runtime/draft_additions.py || { echo "draft_additions.py does not call can_reach"; exit 1; }
git diff --quiet HEAD -- packages || { echo "packages/ must not change"; exit 1; }
git diff --quiet HEAD -- storygame/runtime/draft_request.py storygame/runtime/draft_wire.py storygame/runtime/draft_repair.py || { echo "no request or instruction text may change"; exit 1; }
# red proof: with the original draft_additions.py, the out-of-reach test must fail on its assertion
git show HEAD:storygame/runtime/draft_additions.py > $W/out/orig_additions.py
cp storygame/runtime/draft_additions.py $W/out/new_additions.py
cp $W/out/orig_additions.py storygame/runtime/draft_additions.py
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 tests/test_draft_player_named.py -k "test_made_from_source_out_of_reach_is_refused" > $W/out/red.log 2>&1 && red_rc=0 || red_rc=$?
cp $W/out/new_additions.py storygame/runtime/draft_additions.py
[ "$red_rc" -ne 0 ] || { echo "the out-of-reach test passes on the ORIGINAL code: it does not prove the change"; exit 1; }
grep -E "^E +(Assertion|assert)" $W/out/red.log > /dev/null || { tail -30 $W/out/red.log; echo "the out-of-reach test fails on the original code, but not on an assertion"; exit 1; }
! grep -E "^E +(ImportError|ModuleNotFoundError|AttributeError|TypeError|NameError|KeyError|SchemaError)" $W/out/red.log || { tail -30 $W/out/red.log; echo "the red run failed for a reason other than the assertion"; exit 1; }
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 tests/test_draft_player_named.py tests/test_draft_additions.py tests/test_draft_bad_additions.py --durations=5 > $W/out/named.log 2>&1 || { tail -40 $W/out/named.log; exit 1; }
tail -3 $W/out/named.log
'''
light("m8reach", SPEC, CHECK, r"^(storygame/runtime/draft_additions\.py|tests/test_draft_[a-z_]*\.py)$",
      "A made_from source out of the protagonist's reach is refused; reachable sources unchanged",
      ["test_made_from_source_out_of_reach_is_refused", "test_made_from_source_in_reach_is_still_accepted"])
