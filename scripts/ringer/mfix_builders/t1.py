from common import *
SPEC = r'''TASK (M3 fixes, owner-approved design: .plans/new-game-plan/step4-m-fixes-design.md section 4, read it first): make a failed "find a thing" command land, and fix a name-matching bug. All in storygame/runtime/ plus tests.

1. STEMMING BUG. `_same_word` in draft_additions.py treats "maker" as "make" because it strips any final letter. Make it strip only a plural "s": two words are the same when they are equal, or one equals the other plus a final "s" (the words are longer than 2 letters). Then "coffee maker" is NOT player-named for "Make a cup of coffee in the kitchen." while "notes" is still player-named for "Read the notes." and "coffee filter" / "coffee grounds" stay not player-named.

2. CONCRETE REPAIR. In draft_repair.py `_REASONS["player_named_creation"]` today says "The player named that in the command, so do not add it. If it is not here, the attempt fails; made_from is only for a thing the action makes from things that are here." Replace it with a repair sentence that names the missing thing: "There is no {name} here. Show {protagonist} look for it and not find it." `{name}` is the refused name exactly as the model wrote it in the previous reply, without a leading "a", "an" or "the"; `{protagonist}` is the protagonist's name (see how other repair sentences such as TRAVEL_UNREACHABLE are filled). If the refusal gives no readable name, fall back to the old sentence.
   ROUTING: a `name_not_available` refusal on a name whose words are ALL words of the player's command (same word test as above) gets the same new sentence instead of "That name is not available." (this is the glass / coat / notes case: the model uses a thing the player named but never listed). A `name_not_available` on any other name keeps "That name is not available." unchanged.

3. WRITTEN FAILED SEARCH. When the turn's final published text is the engine's fallback line (`fallback_line` in draft_fallback.py, "That did not work. Goal: ... can see ...") AND the turn ended refused because of a player-named thing (a `player_named_creation` refusal, or a `name_not_available` that passes the routing test above), the first sentence is not "That did not work." but one of three sentences, chosen by `state.turn_index % 3`: 0 "{protagonist} finds no {name} here." / 1 "There is no {name} anywhere {protagonist} looks." / 2 "{protagonist} looks for the {name} and comes up empty." The rest of the line (the "Goal: ..." pointer and "can see ...") stays exactly as today. {name} is the missing thing's name as above. Every other fallback line is unchanged ("That did not work." and "That part was not done. Type it again."). Thread the missing name from where the final refusals are known (draft_turn.py and draft_records.py call `fallback_line`) to `fallback_line` as a new optional argument.

4. Nothing else changes. First requests must not change: the frozen request files rebuild byte-identical (checked below), because repair text only appears in retries.

NEW TESTS (use exactly these function names, put them in existing test files: the first two next to the existing tests that import `_name_words_in_command`, the others next to the existing tests of draft_repair and draft_fallback or draft_turn; use fake model replies, never a real call):
- test_maker_is_not_a_player_named_make
- test_notes_is_still_player_named
- test_player_named_missing_thing_gets_the_concrete_repair   (a `player_named_creation` refusal on "glass" in a repair request holds "There is no glass here. Show" with the real protagonist name)
- test_unlisted_player_named_thing_gets_the_concrete_repair   (a `name_not_available` on "glass" for the command "Pour a glass of water at the sink." gets the same sentence; a `name_not_available` on "pliers" for that command keeps "That name is not available.")
- test_failed_search_names_the_missing_thing   (a full turn with a fake model whose every reply adds a "glass" and fails: the published text starts with one of the three sentences with "glass" in it and still ends with the goal pointer)
- test_failed_search_sentence_varies_by_turn   (the three turn numbers 0, 1, 2 give the three different sentences)
- test_other_failures_keep_the_old_line   (a fallback with no player-named refusal still says "That did not work.")
Update old tests that pin "That name is not available." for a player-named name, or the old player-named sentence.
'''
CHECK = r'''grep -q "That did not work" storygame/runtime/draft_fallback.py || { echo "the old fallback line must stay for other failures"; exit 1; }
grep -rq "finds no" storygame/runtime/draft_fallback.py || { echo "failed-search sentence missing"; exit 1; }
grep -rq "comes up empty" storygame/runtime/draft_fallback.py || { echo "third failed-search variant missing"; exit 1; }
''' + DRY_SAME
names = ["test_maker_is_not_a_player_named_make","test_notes_is_still_player_named","test_player_named_missing_thing_gets_the_concrete_repair","test_unlisted_player_named_thing_gets_the_concrete_repair","test_failed_search_names_the_missing_thing","test_failed_search_sentence_varies_by_turn","test_other_failures_keep_the_old_line"]
m = manifest("t1", SPEC, CHECK, "^storygame/runtime/|^tests/", "The maker stemming bug is fixed, a player-named missing thing gets the concrete repair and a written failed search, all new tests pass, and every frozen request file rebuilds byte-identical.", names)
write("t1", m)
