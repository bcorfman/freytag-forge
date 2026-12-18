from light import *

# Owner, 2026-12-18: every item in the drawer (not just the stapler) needs an authored line when taken. Drawer contents
# are only names in the container's `contents` list, so they cannot carry take_text; the container carries one line.
SPEC = r'''TASK CONTENTTAKE (no real model or network call). PROBLEM: in scene 1A the drawer (catalog item `friend_drawer`) lists its contents by name (pens, binder clips, stapler, spare batteries). When the player takes one of them the game builds a plain step "Kristin picked up a stapler from the drawer." (storygame/runtime/taking.py, the `else` branch that builds `sentence`), and the narrator then pads it with "ordinary, nothing of note" and invents where it is put down. A listed content item has no catalog entry of its own, so it cannot carry its own `take_text` (a catalog item field that replaces that plain step, see `player_laptop` in data/stories/continuity-initiative/source/catalog.yaml).

THE CHANGE (ONE change): a new optional catalog field `contents_take_text` on a container item (same kind of string as `take_text`; variables like $player expand the same way). Meaning: when the player takes a thing that has no `take_text` of its own and whose immediate parent is a container that has `contents_take_text`, the step added in taking.py is that container's text instead of the plain "picked up ... from ..." sentence. Everything else (item with its own take_text, container without the field, items taken from elsewhere) is byte-for-byte unchanged. The text is used as written, for every content item, so it must read right for any of them.
 1. storygame/story_package/models.py (the item model that has `take_text`, line ~387): add `contents_take_text: str | None = Field(default=None, min_length=1)`.
 2. Story source: accept `contents_take_text` wherever `take_text` is accepted and converted (grep `take_text` in storygame/story_source/: l1_root.py lists allowed catalog keys at ~89 and ~542, plus its blank-string rule; also the converters that read and write catalog records). Give it the same validation `take_text` gets. Read each place; do not guess. Also make sure `story_cli set "item:friend_drawer.contents_take_text" "<text>"` works (see storygame/story_cmds/cmd_set.py); fix cmd_set only if it cannot address it.
 3. Runtime: storygame/runtime/taking.py: in the loop where `item.take_text` is used, add the container fallback (use `world.parent(item_id)` and the package item map). Also check storygame/runtime/seating.py lines ~98-103 and any other reader of take_text, decide per place whether it applies, and say in your final message what you decided.
 4. Story data after the code works, via the story CLI only: `.venv/bin/python -m storygame.story_cli --story continuity-initiative set "item:friend_drawer.contents_take_text" "Whoever came for her tablet never bothered with this drawer. It comes out of its place without disturbing anything else."` — (if the first sentence needs $player or $friend words, none do). Then `.venv/bin/python -m storygame.runtime.entry_snapshots write`, then `.venv/bin/python -m storygame.story_cli --story continuity-initiative fmt --check`.
 5. Docs: where `take_text` is documented (grep docs/), add `contents_take_text` in one or two lines.

TESTS FIRST (see each fail for the stated reason before the code; say what each first failure was). Put them in a NEW file tests/test_contents_take_text.py, reusing the setup in tests/test_drawer_items_takeable.py (or whatever file under tests/ covers taking a drawer item; grep for `take_prompt`/`taking`) — copy its harness, do not invent one:
 - test_taking_any_drawer_item_uses_the_drawer_line: a parametrized test over the four drawer contents (pens, binder clips, stapler, spare batteries): open the drawer, take that item, the step list contains the drawer's contents_take_text and not "picked up".
 - test_an_item_with_its_own_take_text_ignores_the_container_line: a synthetic world where the container has contents_take_text and the item has its own take_text: the item's text wins.
 - test_a_container_without_the_field_keeps_the_plain_sentence: unchanged behaviour (control).
 - test_contents_take_text_round_trips_through_story_source: set on a copy of the source, load, the package item has it; a blank value is refused with a diagnostic.
 Old tests that pin item field lists are updated in place. Add a tests/shard_durations.json row for the new file (measured seconds, two decimals). Time each new test; say in your final message if any takes over 10 seconds.

Do not change any story prose other than the one `contents_take_text` value above. Do not touch tests/fixtures/. Run targeted tests with -n 4 (never -n 0 for more than one file; it is several times slower): tests/test_contents_take_text.py plus the existing taking, story_source and entry-snapshot tests (grep for `taking`, `take_text`) and tests/story_source. Your whole job must finish within about 30 minutes.
'''
names = ["test_taking_any_drawer_item_uses_the_drawer_line",
         "test_an_item_with_its_own_take_text_ignores_the_container_line",
         "test_a_container_without_the_field_keeps_the_plain_sentence",
         "test_contents_take_text_round_trips_through_story_source"]
CHECK = r'''timeout 500 $PY -m pytest -q -p no:cacheprovider -n 6 $(ls tests/test_*taking*.py tests/test_*take*.py tests/test_*drawer*.py 2>/dev/null | sort -u) tests/test_entry_snapshots.py tests/test_1a_arrival_glance.py tests/story_source > $W/out/old.log 2>&1 || { tail -40 $W/out/old.log; exit 1; }
tail -1 $W/out/old.log
$PY -m storygame.story_cli --story continuity-initiative fmt --check || { echo "story source not formatted"; exit 1; }
grep -q "contents_take_text" data/stories/continuity-initiative/source/catalog.yaml || { echo "catalog.yaml does not use contents_take_text on friend_drawer"; exit 1; }
grep -rIq --include="*.py" -i "friend_drawer\|stapler" storygame packages/worldkeeper/src && { echo "story-specific name in shared code"; exit 1; } || true
[ -z "$(git status --porcelain -- tests/fixtures)" ] || { echo "frozen fixtures changed"; exit 1; }
''' + DRY_FROZEN
light("contenttake", SPEC, CHECK,
      r"^storygame/|^packages/worldkeeper/(src|tests)/|^tests/|^data/stories/continuity-initiative/(source|entry)/|^docs/|^\.plans/new-game-plan/step4-run/",
      "A container can carry one take line for every item listed inside it", names)
