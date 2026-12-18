from light import *

# Owner, 2026-12-17: things listed as a container's `contents:` (the drawer's stapler) must be takeable once it is open.
NO_FRONT = r'''[ -z "$(git status --porcelain -- frontend data)" ] || { echo "files outside this task changed"; exit 1; }
'''
SPEC = r'''TASK TAKEABLE (no real model or network call). BUG: in 1A, after the player opens the drawer, "Take the stapler." does nothing useful (the narrator invents "Kristin searches the drawer but can't find the stapler"). Cause, already verified: the drawer's stapler, pens, spare batteries and binder clips come from the catalog's `contents:` list, which worldkeeper expands into entities (ids like friend_drawer_stapler, kind thing, parent the drawer) at load. They are visible once the drawer is open, but `World.takeable_items(item_ids, protagonist_id, fixed_ids)` in packages/worldkeeper/src/worldkeeper/model.py only considers the ids its caller passes, and callers pass only `package.world.items`. So `take_before_put` (storygame/runtime/taking.py) never asks the take question for them and records no pickup, and `_prepare_held_use` (storygame/runtime/draft_turn.py) skips them too. Compare: "Take the mug of tea." does ask.

THE CHANGE (this is ONE change; fix nothing else). World-model logic lives in worldkeeper, so:
 1. In `World.takeable_items`, also consider every entity declared in the schema (`self.schema.entities`) that is not in `item_ids` and passes `self.is_item(...)` (a plain thing: not a container, supporter, furniture, vehicle; so no people, no areas). They go through exactly the same filters as the caller's ids (add NO new filter: in particular do not exclude containers; a portable box or bag must stay takeable, and the story's drawer is already excluded because it is declared fixed) (visible, not fixed, not held by the protagonist, same area as the protagonist), so contents of a CLOSED drawer and hidden things (the memory card `key_evidence`) stay excluded. Things created later by narration (not in the schema) are not added. Update the docstring. Result stays sorted and a tuple.
 2. `take_before_put` reads `items[item_id]` (for `take_text`) for each candidate: that would now raise KeyError for an expanded thing. Look the item up with `.get`; with no package item there is no `take_text`, so the default sentence "<protagonist> picked up a <name> from a <parent name>." is used. Do the same in `_prepare_held_use` in draft_turn.py (a thing with no package item has no `use_held`: skip it). Check `storygame/runtime/fixed_refusal.py` is unaffected and leave it alone.
Do not add a story-specific name anywhere in shared runtime; do not touch story data.

TESTS FIRST (see them fail for the stated reason before the code; say what each first failure was):
 In packages/worldkeeper/tests/test_boundary_helpers.py (existing file, add three tests; build a small World like its neighbours do: an area kitchen, a character observer placed in it, an openable container drawer in kitchen declared with `"contents": ["stapler"]`, plus a second character `friend` in kitchen):
  - test_takeable_items_include_a_things_declared_as_contents_of_an_open_container: after `world.set_axis("drawer", "open")`, `world.takeable_items((), "observer")` is exactly ("drawer_stapler",).
  - test_takeable_items_exclude_contents_of_a_closed_container: drawer closed -> `world.takeable_items((), "observer") == ()`.
  - test_takeable_items_keep_a_portable_container_takeable: a non-fixed, openable container `box` (no `fixed`) in kitchen, passed in item_ids, is returned by `world.takeable_items(("box",), "observer")` (the old behaviour is unchanged for caller-provided ids).
  - test_takeable_items_never_add_people_or_areas_from_the_schema: with the drawer open the result contains neither "friend", "observer" nor "kitchen"; and a hidden declared thing inside the open drawer (declare `hidden: True` on a second contents-owner or use `world.hide`-equivalent the world offers; if no way exists, instead add a declared top-level thing `lamp` with `"hidden": True` in kitchen) is absent.
 In tests/test_taking.py (existing file, add two tests; build the World in the test with an openable drawer item declared with contents ["stapler"], the package item list holding only the drawer, as the real package does):
  - test_take_asks_about_a_thing_from_an_open_drawer: drawer open; `take_before_put(world, package, "Take the stapler.", ..., kind_of_thing=lambda c, t: (True, True))` returns `asked is True`, `issues == ()`, one step that contains "picked up" and "stapler", and afterwards `world.parent("drawer_stapler") == "player"` (use whatever protagonist id the file's `package()` helper uses).
  - test_take_does_not_ask_about_a_thing_in_a_closed_drawer: drawer closed; same call returns `asked is False`, no steps, and `world.parent("drawer_stapler") == "drawer"`.
 No new test file, so no shard_durations row. The worldkeeper tests live ONLY in packages/worldkeeper/tests/test_boundary_helpers.py; never copy or alias them into tests/ (the check finds them there). Each new test must take under 10 s; say in your final message if any does.

Edit only: packages/worldkeeper/src/worldkeeper/model.py, packages/worldkeeper/tests/test_boundary_helpers.py, storygame/runtime/taking.py, storygame/runtime/draft_turn.py, tests/test_taking.py, and (only if a rebuild differs, see RE-FREEZE) the files RE-FREEZE names. Run targeted tests with `-n 0`: `.venv/bin/python -m pytest -q -p no:cacheprovider -n 0 packages/worldkeeper/tests/test_boundary_helpers.py tests/test_taking.py`.

''' + REFREEZE_SPEC
names = ["test_takeable_items_keep_a_portable_container_takeable",
         "test_takeable_items_include_a_things_declared_as_contents_of_an_open_container",
         "test_takeable_items_exclude_contents_of_a_closed_container",
         "test_takeable_items_never_add_people_or_areas_from_the_schema",
         "test_take_asks_about_a_thing_from_an_open_drawer",
         "test_take_does_not_ask_about_a_thing_in_a_closed_drawer"]
CHECK = r'''timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 packages/worldkeeper/tests tests/test_taking.py tests/test_draft_held_use.py tests/test_fixed_refusal.py > $W/out/old.log 2>&1 || { tail -40 $W/out/old.log; exit 1; }
tail -1 $W/out/old.log
grep -q "self.schema.entities" packages/worldkeeper/src/worldkeeper/model.py || { echo "takeable_items does not read the schema's declared entities"; exit 1; }
grep -rIq --include="*.py" -i "stapler" storygame packages/worldkeeper/src && { echo "story-specific name in shared code"; exit 1; } || true
''' + NO_FRONT + DRY_FROZEN
light("takeable", SPEC, CHECK,
      r"^packages/worldkeeper/(src|tests)/|^storygame/runtime/(taking|draft_turn)\.py$|^tests/test_taking\.py$" + r"|^\.plans/new-game-plan/step4-run/|^\.plans/qualification/coverage-ledger\.md$",
      "Things listed as a container's contents can be taken once it is open", names,
      roots=("tests", "packages/worldkeeper/tests"))
