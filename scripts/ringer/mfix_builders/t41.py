from common import *
FILES = ["storygame/runtime/cloudflare.py"]
SPEC = r'''TASK (T3 of "an established emotion stops reaching the narrator"; the older narrator prompt only; no story change). Read .plans/new-game-plan/step4-established-emotion-design.md sections 2 and 5 (T3). `TurnKnowledgeContext.rested_ids` (storygame/runtime/knowledge.py) already lists committed claims that rest after the scene opening unless the player's input recalls them; the draft request already honours it. You own: storygame/runtime/cloudflare.py and the tests named below. In `_section_user_prompt` (the loop over `player.get("committed_knowledge", [])`, around line 1747) skip an item whose id is in `player.get("rested_ids", [])`, exactly as it skips `scene_hidden_ids`. The legacy path projects with the player's real input (see where `cloudflare.py` calls the projector), so `rested_ids` there already allows for recall; do not add recall logic to cloudflare.py. The claim stays committed, so grounding and safety are unchanged. Change no other file except tests.
EXACT NEW TESTS (names exact; write them first; set `shown_once`/`recalled_by` on a claim of the loaded continuity-initiative package with `model_copy`, never in the story files, and build the prompt the way the nearby `test_real_*_prompt_*` tests in tests/test_voiceable_knowledge.py do):
- tests/test_voiceable_knowledge.py::test_real_turn_prompt_omits_rested_claim_after_the_opening
- tests/test_voiceable_knowledge.py::test_real_turn_prompt_keeps_rested_claim_when_input_names_recall_entity
Do not create a new test file. No story file uses the fields yet, so tests/test_place_scoped_feed.py goldens must stay unchanged.
''' + "\n" + pack(FILES, ["_section_user_prompt"] ) + "\n" + impact(FILES, ["scene_hidden_ids", "committed_knowledge"])
names = ["test_real_turn_prompt_omits_rested_claim_after_the_opening","test_real_turn_prompt_keeps_rested_claim_when_input_names_recall_entity"]
CHECK = DRY_SAME + r'''timeout 300 $PY -m pytest -q -p no:cacheprovider -n 6 tests/test_voiceable_knowledge.py tests/test_place_scoped_feed.py tests/test_cloudflare_transport.py > $W/out/wide.log 2>&1 || { tail -30 $W/out/wide.log; exit 1; }
bad=$(git status --porcelain -- data .plans/new-game-plan/step4-run || true)
[ -z "$bad" ] || { echo "no story or frozen file may change in this task: $bad"; exit 1; }
'''
allowed="^storygame/runtime/cloudflare\\.py$|^tests/"
write("t41", manifest("t41", SPEC, CHECK, allowed, "The older narrator prompt leaves a rested claim out and keeps it when the input recalls it; every frozen request is byte-identical.", names, 3000, 6))
