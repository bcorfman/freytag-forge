from light import *

SPEC = r'''TASK PICKUPTEXT (no real model or network call). CLASS OF PROBLEM: whenever the player plainly takes an item out of a container ("Take the stapler.", "Take the pens."), the game adds no authored text; the narrator fills the turn with filler such as "it looks ordinary, nothing unusual". A recent change added an optional container field `contents_take_text` (catalog item field; set on `friend_drawer` in data/stories/continuity-initiative/source/catalog.yaml) and storygame/runtime/taking.py `take_before_put` uses it, BUT only in the branch where the engine itself moves the item (a "put X somewhere" command). A plain take is a "pickup": `take_before_put` records the item in `TakingResult.pickups`, adds NO step, and lets the narrator's reply move the item (see `provider.pickup_ids` in storygame/runtime/capture.py ~335 and storygame/runtime/item_facts.py ~1555). Live proof: in a bench run, "Take the stapler." and "Take the pens." produced narration with no contents_take_text.

THE CHANGE (ONE change): for every pickup of an item whose immediate parent (world.parent(item_id) before the take) is a container with `contents_take_text`, and which has no `take_text` of its own, deliver that text to the player as authored text appended after the narrator's segments of that same turn, once per turn even if several items are picked up. Use whatever mechanism the game already uses to append authored text after narration (the authored-handoff / reveal delivery path: grep `authored_segments`, `delivery_text`, `kind": "handoff"` in storygame/runtime/cloudflare.py, engine.py, capture.py, draft_turn.py) so it appears in the saved turn, the bench turn record `authored_segments`, and the web reply the same way a reveal does. Deliver it only if the item really ends up held by the player after the narrator's reply is applied (a rejected or failed take shows nothing). Do not change the engine-moves branch that already uses the text. Items with their own `take_text`, containers without the field, and items not in a container behave exactly as before.
 1. Extend `TakingResult` with the pickup texts (a tuple of str, default empty) filled in `take_before_put`; keep every existing field and return shape compatible (grep every constructor and reader of TakingResult).
 2. Wire it into every path that runs `take_before_put` (grep `take_before_put` in storygame/ and bench/) so the real game turn and the bench capture path both deliver it. Say in your final message which paths you wired.
 3. No story-specific names in shared code (the check enforces this). The story data is already set; do not change story files.

TESTS FIRST (see each fail for the stated reason before the code; say what each first failure was). New file tests/test_pickup_text.py; copy the harness of tests/test_contents_take_text.py and tests/test_taking.py (a real 1A engine/provider with a stubbed model that returns a proposal moving the item into the player's hands):
 - test_plain_take_of_any_drawer_item_delivers_the_drawer_line: parametrized over pens, binder clips, stapler, spare batteries: open the drawer, "Take the <item>." with a stub that has the player hold it; the turn's final segments end with the drawer's contents_take_text exactly once.
 - test_taking_two_items_delivers_the_line_once: a command naming two items gives one copy of the line.
 - test_a_take_that_does_not_land_shows_no_line: the stub leaves the item in the drawer; the line is absent.
 - test_an_item_outside_a_container_or_with_its_own_take_text_is_unchanged: control.
Add a tests/shard_durations.json row for the new file (measured seconds, two decimals). Time each new test; say if any takes over 10 seconds. Run targeted tests with -n 4 (never -n 0 for more than one file): tests/test_pickup_text.py tests/test_contents_take_text.py tests/test_taking.py tests/test_1a_drawer_close_gap.py plus any test file you found that mentions pickup_ids, taking or authored_segments. Do not touch tests/fixtures/. Your whole job must finish within about 30 minutes.
'''
names = ["test_plain_take_of_any_drawer_item_delivers_the_drawer_line",
         "test_taking_two_items_delivers_the_line_once",
         "test_a_take_that_does_not_land_shows_no_line",
         "test_an_item_outside_a_container_or_with_its_own_take_text_is_unchanged"]
CHECK = r'''timeout 500 $PY -m pytest -q -p no:cacheprovider -n 4 tests/test_pickup_text.py tests/test_contents_take_text.py tests/test_taking.py tests/test_1a_drawer_close_gap.py tests/test_entry_snapshots.py $(grep -rl "pickup_ids\|authored_segments" tests --include="test_*.py" | sort -u | head -12) > $W/out/old.log 2>&1 || { tail -40 $W/out/old.log; exit 1; }
tail -1 $W/out/old.log
grep -rIq --include="*.py" -i "friend_drawer\|stapler" storygame packages/worldkeeper/src && { echo "story-specific name in shared code"; exit 1; } || true
[ -z "$(git status --porcelain -- tests/fixtures data)" ] || { echo "frozen fixtures or story data changed"; exit 1; }
''' + DRY_FROZEN
light("pickuptext", SPEC, CHECK,
      r"^storygame/|^packages/worldkeeper/(src|tests)/|^tests/|^docs/|^\.plans/new-game-plan/step4-run/",
      "A plain take from a container delivers the container's take line", names)
