from common import *
FILES = ["storygame/story_package/models.py", "storygame/story_source/l1_scene.py", "storygame/story_source/c_knowledge.py", "storygame/story_source/convert_scene.py", "storygame/story_source/l2_facts.py"]
SPEC = r'''TASK (T1 of "an established emotion stops reaching the narrator"; fields through the story pipeline only, no runtime behaviour). Read .plans/new-game-plan/step4-established-emotion-design.md sections 2 and 5 (T1) for background. You own: storygame/story_package/models.py, storygame/story_source/l1_scene.py, c_knowledge.py, convert_scene.py, l2_facts.py, and the tests named below; update any other test that pins the claim field list or the schema hash.
BUILD: two optional fields on `KnowledgeDefinition` (models.py): `shown_once: bool = False` (excluded from dumps when false) and `recalled_by: tuple[str, ...] = ()` (excluded from dumps when empty). A model validator refuses `recalled_by` without `shown_once` (message names the claim id). Authored ENTRY claims (the `entry_claims` list of a scene file) accept `shown_once` (a bool) and `recalled_by` (a list of entity ids); any other claim list (reveal claims) refuses both with a clear message naming the claim. `c_knowledge._definition` copies both fields onto the compiled definition. `convert_scene._claim_record` writes them back out only when set (round trip). `l2_facts.py` reports an entity reference problem when a `recalled_by` id is not a known story entity, the same way it does for a claim's `entities`. The story CLI must be able to set both on an entry claim: `story_cli --story continuity-initiative set "claim:k_scene_1a_entry.shown_once" true` and `... .recalled_by '[lake_photograph]'` must be accepted by the source check (prove it on a scratch copy of the story source in a test, the way tests/story_source tests do it; never edit the real story in this task). No story file may change in this task, and no runtime file under storygame/runtime may change.
EXACT NEW TESTS (names exact; write them first):
- tests/story_source/test_l1_scene.py::test_entry_claim_accepts_shown_once_and_recalled_by
- tests/story_source/test_l1_scene.py::test_reveal_claim_rejects_shown_once
- tests/story_source/test_compiler_core.py::test_entry_claim_shown_once_compiles_to_knowledge
- tests/story_source/test_l2_facts.py::test_recalled_by_unknown_entity_is_reported
- tests/story_source/test_convert_scene.py::test_claim_record_round_trips_shown_once
- tests/test_knowledge_projection.py::test_recalled_by_without_shown_once_is_refused
- tests/story_source/test_l1_scene.py::test_story_cli_sets_shown_once_and_recalled_by
If one of those files does not exist, put the test in the closest existing test file for that module and say so in your final message. Do not create a new test file.
''' + "\n" + "\n".join(pack([f]) for f in FILES[:2]) + "\n" + impact(FILES, ["KnowledgeDefinition", "_claim_record", "_definition", "relevance"])
names = ["test_entry_claim_accepts_shown_once_and_recalled_by","test_reveal_claim_rejects_shown_once","test_entry_claim_shown_once_compiles_to_knowledge","test_recalled_by_unknown_entity_is_reported","test_claim_record_round_trips_shown_once","test_recalled_by_without_shown_once_is_refused","test_story_cli_sets_shown_once_and_recalled_by"]
CHECK = DRY_SAME + r'''$PY -m storygame.runtime.sync_derived --check > $W/out/sd.log 2>&1 || { cat $W/out/sd.log | tail -20; echo "run sync_derived (no story or request file may change)"; exit 1; }
bad=$(git status --porcelain -- data .plans/new-game-plan/step4-run storygame/runtime || true)
[ -z "$bad" ] || { echo "no story, runtime or frozen file may change in this task: $bad"; exit 1; }
'''
allowed="^storygame/|^tests/|^\\.plans/qualification/coverage-ledger\\.md$"
write("t39", manifest("t39", SPEC, CHECK, allowed, "shown_once and recalled_by load, compile, round trip and set through the story CLI; no story, runtime or frozen file changes.", names, 3600, 6))
