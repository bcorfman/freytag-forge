from common import *
FILES = ["storygame/story_cmds/cmd_set.py", "storygame/story_cmds/cmd_new.py"]
SPEC = r'''TASK SF2 (owner-approved 2026-12-15, screenplay-form consolidation, decision 4): the story CLI keeps a scene's `items` list and `order.knowledge` list current, so the author never edits them by hand. The compiled story package must stay byte-identical. No story source file under data/ may change.
CHANGES:
1. storygame/story_cmds/cmd_new.py, `new claim`: after it adds the claim, if the scene document has an `order` mapping with a `knowledge` list, append the new claim id to that list (once). A scene with no `order` block gets no `order` block created. A scene whose `order` has no `knowledge` list is left alone.
2. storygame/story_cmds/cmd_set.py, `set scene:<S>.placements.<id> '<record>'` (the address names the placement record itself, exactly three parts, not a field inside it): if `<id>` is an id in the catalog `items` mapping and is not already in the scene's `items` list, append it to that list in the same write. If it is already listed, do not duplicate it. A placement for a group or any id that is not a catalog item does not touch `items`. Setting a leaf inside a placement (for example `scene:1C.placements.captives.text`) does not touch `items`. If the new document fails the existing diagnostics, the existing roll-back restores the original bytes (the `items` change included).
3. `drop scene:<S>.placements.<id>` does NOT remove the id from `items`. Leave drop alone.
4. docs/contributor-guide/runtime-and-authoring-boundaries.md: one short paragraph in the story CLI part saying `new claim` keeps `order.knowledge` current, `set` of a new catalog-item placement keeps the scene `items` current, and `drop` of a placement leaves `items` alone.
OLD TESTS: `impact_scan` finds no test that pins these lists. Grep tests/story_source for `order` and `items` and update only a test that pins the old "list unchanged" result.
EXACT NEW TESTS (names exact; copy the source tree to tmp_path as the neighbouring tests in the same file do; write them FIRST and see each fail on its assertion; say what the first failure was; each must run under 10 s):
In tests/story_source/test_cmd_new.py:
- test_new_claim_appends_to_the_scene_knowledge_order_when_the_scene_has_one: on a copied tree take a 3C reveal variant that has no claim (3C has `order.knowledge` with 17 ids). Run `new claim 3C <reveal> <variant> new_resolution_claim --says "A new public fact."`. Assert order["knowledge"][-1] == "new_resolution_claim", the list length is 18, `fmt --check` is clean and `check_source_tree(root) == []`.
- test_new_claim_leaves_a_scene_without_a_knowledge_order_alone: the same command on a 3A variant (3A has no `order` block). Assert "order" not in the updated 3A document.
- test_new_claim_keeps_the_compiled_claim_order: compile the copied tree before and after the 3C claim. Assert the 3C claim ids after are exactly the old 17 in their old order, followed by new_resolution_claim.
In tests/story_source/test_cli_edit_addresses.py:
- test_setting_a_new_placement_adds_the_item_to_the_scene_items: pick a catalog item that is in neither 1C `items` nor 1C `placements` (find it by reading the catalog inside the test; do not hard-code a guess). Run `set scene:1C.placements.<id> '{parent: loading_docks, text: on the dock}'`. Assert items[-1] == <id>, that it appears exactly once, and `check_source_tree(root) == []`.
- test_setting_a_placement_for_a_listed_item_does_not_duplicate_it: run `set scene:1C.placements.coded_clue '{parent: player, text: in her pocket}'`. Assert items.count("coded_clue") == 1.
- test_setting_a_placement_for_a_group_does_not_touch_items: run `set scene:1C.placements.captives.text 'on the ramp'`. Assert the 1C `items` list equals the original.
Edit only: storygame/story_cmds/cmd_set.py, storygame/story_cmds/cmd_new.py, tests/story_source/test_cmd_new.py, tests/story_source/test_cli_edit_addresses.py, docs/contributor-guide/runtime-and-authoring-boundaries.md, and an old test under tests/story_source only if it pins the old result. Add no new test file. Do not change anything under data/.
''' + "\n" + pack(["storygame/story_cmds/cmd_new.py"], ["_make_claim", "_append_record", "run"]) + "\n" + pack(["storygame/story_cmds/cmd_set.py"], ["run", "_locate"]) + "\n" + impact(FILES, ["_make_claim", "_append_record", "items", "knowledge"])
names = ["test_new_claim_appends_to_the_scene_knowledge_order_when_the_scene_has_one", "test_new_claim_leaves_a_scene_without_a_knowledge_order_alone", "test_new_claim_keeps_the_compiled_claim_order", "test_setting_a_new_placement_adds_the_item_to_the_scene_items", "test_setting_a_placement_for_a_listed_item_does_not_duplicate_it", "test_setting_a_placement_for_a_group_does_not_touch_items"]
CHECK = r'''bad=$(git status --porcelain -- data tests/golden || true)
[ -z "$bad" ] || { echo "no story source or golden file may change: $bad"; exit 1; }
rm -rf $W/head && mkdir -p $W/head && git archive HEAD data | tar -x -C $W/head
cat > $W/dump.py <<'EOF'
import sys
from pathlib import Path
from storygame.story_package.loader import load_story_package
import hashlib
print(hashlib.sha256(load_story_package(Path(sys.argv[1])).model_dump_json().encode()).hexdigest())
EOF
head_hash=$($PY $W/dump.py $W/head/data/stories/continuity-initiative)
now_hash=$($PY $W/dump.py data/stories/continuity-initiative)
[ "$head_hash" = "$now_hash" ] || { echo "the compiled package changed: $head_hash vs $now_hash"; exit 1; }
timeout 400 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { cat $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 4 tests/story_source > $W/out/wide.log 2>&1 || { tail -30 $W/out/wide.log; exit 1; }
'''
allowed = "^storygame/story_cmds/cmd_set\\.py$|^storygame/story_cmds/cmd_new\\.py$|^tests/story_source/test_.*\\.py$|^docs/contributor-guide/runtime-and-authoring-boundaries\\.md$"
write("sf2", manifest("sf2", SPEC, CHECK, allowed, "new claim keeps order.knowledge current and set of a new catalog-item placement keeps scene items current; compiled package byte-identical; no story file changed.", names, 3000, 8))
