from light import *

SPEC = r'''TASK COVERITEMS (no real model or network call). CLASS OF PROBLEM: when the game follows a narrator reply with authored text that already names the things in a place (a reveal such as "The drawer slides out. ... the pens lined up side by side, the binder clips ..., the stapler ..."), the narrator prompt still tells the narrator to "Show these in your reply: binder clips, pens, spare batteries, stapler." So the narrator pads the turn with three sentences listing the same things, and then the authored text lists them again. Live proof (bench turn record prompt_user, 1A "Open the drawer."): CONSTRAINTS held both "- Show these in your reply: binder clips, pens, spare batteries, stapler." and "- Right after your story, the game will add this: The drawer slides out. Everything in it is arranged ... the pens ..., the binder clips ..., the spare batteries ..., the stapler ...", and the reply spent three sentences on the same contents.

THE CHANGE (ONE change, subtractive; do not add any new prompt line): when the narrator prompt includes an authored handoff text (storygame/runtime/cloudflare.py `_authored_handoff_rules`, line ~988, handoff.delivery_text), leave out of the "Show these in your reply" list every thing whose name appears in that handoff text (whole-word, case-insensitive, also match the thing's aliases), and drop the whole line if nothing remains. The list is built in storygame/runtime/item_facts.py (~line 776, `context.required`). Find the narrowest place that has both the required names and the handoff (the provider assembles both: read how `_section_user_prompt` and the item-facts prompt context are joined) and apply the filter there. Turns with no handoff text, and things not named in the handoff text, are unchanged byte for byte. Per docs/narrator-writing-guide.md every narration path that builds this list gets the same behaviour from one helper; check `opening()`, `_system_prompt`, `_section_user_prompt`, `_scene_setting`, `_recover_malformed_response` and say in your final message which of them build the "Show these" line and what you did for each.

TESTS FIRST (see each fail for the stated reason before the code; say what each first failure was). New file tests/test_handoff_covers_required_things.py, using the real 1A provider harness of tests/test_voiceable_knowledge.py (CloudflareTurnProvider with a real package state) or the nearest existing test of the "Show these in your reply" line (grep it in tests/):
 - test_things_named_in_the_handoff_text_are_not_demanded_of_the_narrator: a state whose staged handoff names pens and stapler: the user prompt has no "Show these in your reply" entry for them.
 - test_things_the_handoff_text_does_not_name_are_still_demanded: a required thing absent from the handoff text stays in the list.
 - test_the_whole_line_is_dropped_when_nothing_remains.
 - test_a_turn_with_no_handoff_keeps_the_list_unchanged: control.
Old tests that pin the full prompt of a handoff turn are updated in place. Add a tests/shard_durations.json row for the new file. Time each new test; say if any takes over 10 seconds. Run targeted tests with -n 4: tests/test_handoff_covers_required_things.py plus every test file under tests/ that mentions "Show these in your reply" or `_authored_handoff_rules`, plus tests/test_prompt_budget.py. Do not touch tests/fixtures/ or story data. Your whole job must finish within about 30 minutes.
'''
names = ["test_things_named_in_the_handoff_text_are_not_demanded_of_the_narrator",
         "test_things_the_handoff_text_does_not_name_are_still_demanded",
         "test_the_whole_line_is_dropped_when_nothing_remains",
         "test_a_turn_with_no_handoff_keeps_the_list_unchanged"]
CHECK = r'''timeout 500 $PY -m pytest -q -p no:cacheprovider -n 3 tests/test_handoff_covers_required_things.py tests/test_prompt_budget.py $(grep -rl "Show these in your reply\|_authored_handoff_rules" tests --include="test_*.py" | sort -u | head -15) > $W/out/old.log 2>&1 || { tail -40 $W/out/old.log; exit 1; }
tail -1 $W/out/old.log
grep -rIq --include="*.py" -i "friend_drawer\|stapler" storygame packages/worldkeeper/src && { echo "story-specific name in shared code"; exit 1; } || true
[ -z "$(git status --porcelain -- tests/fixtures data)" ] || { echo "frozen fixtures or story data changed"; exit 1; }
''' + DRY_FROZEN
light("coveritems", SPEC, CHECK,
      r"^storygame/|^packages/worldkeeper/(src|tests)/|^tests/|^docs/|^\.plans/new-game-plan/step4-run/",
      "A turn that ends with authored text naming things no longer makes the narrator list them", names)
