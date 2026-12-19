from common import *
from light import LIGHT_TAIL

# Owner, 2026-12-18 (M8 crafting design, Task 2, step b): the engine acts on attempt.makes.
SPEC = r'''TASK M8ENGINE (no model or network call). One change: the engine acts on the reply's `attempt.makes` list (already parsed into `reply.attempt.makes`, a tuple of up to 2 names, by an earlier task), so a thing the player makes from things that are here really exists afterwards.

Edit only storygame/runtime/draft_additions.py, storygame/runtime/draft_judge.py (only the two `apply_additions(...)` call sites, to pass the new arguments), storygame/runtime/draft_repair.py (only the retry text named below), the new file tests/test_draft_makes.py, the test helper `reply` in tests/test_draft_player_named.py (add an optional `attempt=None` argument; default behaviour unchanged), existing tests/test_draft_*.py that must change because made_from alone no longer licenses a new thing, and tests/shard_durations.json (run `.venv/bin/python scripts/regen_shard_durations.py --missing-only`). Do not edit packages/worldkeeper (the reach test `World.can_reach` already exists) and do not change any request or instruction text except the retry sentence below. The behaviour is GENERAL: no story word, no test word may be written into storygame/ (the check greps for "airplane", "bookmark", "umbrella", "tube", "house gate").

OWNER RULES (2026-12-18): a thing the player only names is never created (a thing in the command that is not made from anything stays refused, as today). A thing the player MAKES from things that are here may be created, with the thing it was made from left where it is and unchanged (folding, rolling, tearing do not use the source up; no "consume" step). The engine adds NO description to a thing it makes. A rename of an existing thing, or a thing "made from" a door or other thing it could not be made of, is wrong and must be refused.

TODAY: `_validate_command_named_additions` (storygame/runtime/draft_additions.py ~lines 100-130) accepts a player-named addition when every `made_from` source is a known, command-named thing that is not the parent, and (since an earlier task) is within the protagonist's reach. The model almost never fills `made_from`, and nothing tells the engine the action makes something.

CHANGE. Give `apply_additions` two new keyword arguments `makes=()` (names) and `about=()` (the reply's `attempt.about` names); pass `reply.attempt.makes` and `reply.attempt.about` at both call sites in draft_judge.py. Behaviour:
1. Only names in `makes` whose every word appears in the command are considered (use the module's existing `_name_words_in_command` / `_words`), at most 2.
2. For such a name N, its SOURCES are, in order, the `made_from` names of the addition named N (if any) followed by the `about` names, each kept only if: `bind_name` binds it to a known thing; its name words are in the command; the protagonist can reach it (`world_for(state.package, state.facts).can_reach(state.package.world.protagonist_id, entity_id).ok`); it is not a person and not a place (use the kind the world model already records); it is not N itself. Keep the first source found per distinct entity.
3. If N already binds to a thing here (for example the player rolls the manuscript pages into a tube and the model lists the pages), nothing is made and no second thing is created: the entry is ignored.
4. If N has no source: an addition named N is refused with `_refusal("player_named_creation", field)` exactly as today; if there is no addition named N, nothing is created and nothing is refused.
5. If N has sources and an addition named N exists with an empty `made_from`, the engine fills `made_from` with the sources and the addition is accepted by the same path as today's made_from additions. If an addition named N exists with a non-empty `made_from`, the checks of rule 2 apply to it as today.
6. If N has sources and there is no addition named N, the engine adds one: name N, kind `thing`, parent the protagonist's name, no description (empty string if the Addition record requires the field), role scenery, `made_from` the sources, a ref that cannot collide with the model's refs. It then goes through the same placement and validation as any other addition. This must work even when the reply has no additions at all (the early return for no additions must not skip it).
7. A player-named addition whose name is NOT in `makes` (after rule 1) is refused with `player_named_creation` EVEN IF it has a valid `made_from`. (This is what makes the umbrella "made from" the back door refuse.)
8. Additions that are not player-named (enrichment) behave exactly as today.
9. The retry text for the `player_named_creation` refusal in storygame/runtime/draft_repair.py (near line 54) becomes exactly: `The player named that in the command, so do not add it. If it is not here, the attempt fails.` (the clause about made_from is removed).
Do not add any new World method. Keep the new logic in small functions in draft_additions.py.

TESTS, written first, in the NEW file tests/test_draft_makes.py, importing the helpers `state_for, reply, addition, run` from tests.test_draft_player_named (extend `reply` with an `attempt=None` argument that replaces the attempt dict when given). Use `sw("$player.first")` as the parent where existing tests do. Required tests and exact assertions (each builds a fresh state_for(); `world = world_for(state.package, state.facts)`; refusal codes are read the way tests/test_draft_player_named.py reads them):
1. test_made_thing_with_makes_exists_and_is_held: command "Fold a manuscript page into a paper airplane."; attempt {"about": ["manuscript pages"], "relocates": [], "makes": ["paper airplane"]}; addition("paper airplane", parent=sw("$player.first"), made_from=["manuscript pages"]). Assert: the record stop is None; world.matching_ids("paper airplane") is not empty; the airplane's container is the protagonist (use the World method this repo's tests use for a thing's container; search tests/ for one); the manuscript pages still exist (world.matching_ids("manuscript pages") not empty); and `world.can_reach(protagonist, <airplane id>).ok` is true.
2. test_engine_makes_the_thing_when_the_model_forgets_the_addition: same command and attempt, additions []. Assert the airplane exists and is held by the protagonist, and the pages still exist.
3. test_engine_fills_made_from_when_the_addition_has_none: same, addition("paper airplane", parent=sw("$player.first")) without made_from. Assert the airplane exists.
4. test_a_torn_strip_is_made_and_the_calendar_stays: command "Tear a strip from the wall calendar."; attempt about ["wall calendar"], makes ["strip"], no additions. Assert a "strip" exists, held by the protagonist, and "wall calendar" still exists.
5. test_a_named_thing_not_in_makes_is_refused_even_with_made_from: command "Put the umbrella by the back door."; attempt about ["back door"], makes []; addition("umbrella", parent="kitchen", made_from=["back door"]). Assert the codes include "player_named_creation" and world.matching_ids("umbrella") is empty.
6. test_a_source_out_of_reach_makes_nothing: command "Fold the house gate into a paper airplane."; attempt about ["house gate"], makes ["paper airplane"]; no additions. Assert world.matching_ids("paper airplane") is empty.
7. test_makes_without_a_named_source_makes_nothing: command "Fold a paper airplane."; attempt about [], makes ["paper airplane"]; no additions. Assert nothing named "paper airplane" exists.
8. test_a_source_that_is_a_person_makes_nothing: command "Fold the delivery driver into a paper airplane." with an existing person of the story (find one that binds in the entry state, for example by reading data/stories/continuity-initiative/source/catalog.yaml, and use that name in the command and in attempt.about); makes ["paper airplane"]. Assert no paper airplane exists.
9. test_makes_listing_an_existing_thing_creates_no_duplicate: command "Roll the manuscript pages into a tube."; attempt about ["manuscript pages"], makes ["manuscript pages"]; no additions. Assert the number of ids returned by world.matching_ids("manuscript pages") is the same before and after, and no "tube" exists.
10. test_missing_makes_changes_nothing_for_enrichment: the existing enrichment case (copy the setup of test_enrichment_with_a_name_not_fully_in_the_command_still_works) still lands with no makes.
11. test_the_retry_sentence_for_player_named_creation_has_no_made_from_clause: the repair text for that refusal (find how tests/test_draft_repair*.py or test_draft_player_named.py read it) equals exactly the sentence above.
Existing tests that relied on `made_from` alone licensing a new thing (for example test_made_from_allows_a_thing_made_from_a_known_named_thing and the two made_from tests added by an earlier task in tests/test_draft_player_named.py) must be updated to also list the made thing in attempt.makes (and the out-of-reach test must keep asserting the refusal). Each new test must run in under 10 seconds; time with --durations=5 and report any over 10 s. Do not run the whole test suite.
'''
CHECK_BODY = r'''! grep -rniE 'airplane|bookmark|umbrella|tube|house gate' storygame/ || { echo "a test word is hard-coded in storygame"; exit 1; }
grep -q "makes" storygame/runtime/draft_additions.py || { echo "draft_additions.py does not use makes"; exit 1; }
grep -q "If it is not here, the attempt fails." storygame/runtime/draft_repair.py || { echo "retry sentence not updated"; exit 1; }
git diff --quiet HEAD -- packages storygame/runtime/draft_request.py storygame/runtime/draft_wire.py storygame/runtime/draft_reply.py storygame/runtime/draft_fallback.py || { echo "only draft_additions, draft_judge (call sites) and draft_repair (one sentence) may change in storygame"; exit 1; }
# red proof: the three source files restored to HEAD, the new tests must fail on assertions
mkdir -p $W/out/new
for f in draft_additions draft_judge draft_repair; do
  cp storygame/runtime/$f.py $W/out/new/$f.py
  git show HEAD:storygame/runtime/$f.py > storygame/runtime/$f.py
done
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 tests/test_draft_makes.py > $W/out/red.log 2>&1 && red_rc=0 || red_rc=$?
for f in draft_additions draft_judge draft_repair; do cp $W/out/new/$f.py storygame/runtime/$f.py; done
[ "$red_rc" -ne 0 ] || { echo "the new tests pass on the ORIGINAL code: they do not prove the change"; exit 1; }
grep -E "^E +(Assertion|assert)" $W/out/red.log > /dev/null || { tail -30 $W/out/red.log; echo "the new tests fail on the original code, but not on an assertion"; exit 1; }
! grep -E "^E +(ImportError|ModuleNotFoundError|NameError|SchemaError|SyntaxError|TypeError|KeyError)" $W/out/red.log || { tail -30 $W/out/red.log; echo "the red run failed for a reason other than the assertions"; exit 1; }
timeout 900 $PY -m pytest -q -p no:cacheprovider -n 6 tests/test_draft_*.py tests/test_door_request.py --durations=5 > $W/out/draft.log 2>&1 || { tail -40 $W/out/draft.log; exit 1; }
tail -3 $W/out/draft.log
'''
key = "m8engine"
allowed = r"^(storygame/runtime/draft_(additions|judge|repair)\.py|tests/[a-z_0-9]+\.py|tests/shard_durations\.json)$"
names = ["test_made_thing_with_makes_exists_and_is_held", "test_engine_makes_the_thing_when_the_model_forgets_the_addition", "test_engine_fills_made_from_when_the_addition_has_none", "test_a_torn_strip_is_made_and_the_calendar_stays", "test_a_named_thing_not_in_makes_is_refused_even_with_made_from", "test_a_source_out_of_reach_makes_nothing", "test_makes_without_a_named_source_makes_nothing", "test_a_source_that_is_a_person_makes_nothing", "test_makes_listing_an_existing_thing_creates_no_duplicate", "test_missing_makes_changes_nothing_for_enrichment", "test_the_retry_sentence_for_player_named_creation_has_no_made_from_clause"]
check = (CHECK_HEAD % {"key": key}) + CHECK_BODY + need_tests(names) + (LIGHT_TAIL % {"key": key, "allowed": allowed})
m = manifest(key, SPEC, CHECK_BODY, allowed, "The engine acts on attempt.makes: made things exist, sources stay, named-only things stay refused", names, timeout=3300)
m["tasks"][0]["check"] = check
m["tasks"][0]["check_timeout_s"] = 1500
write(key, m)
