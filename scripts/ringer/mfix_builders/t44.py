from common import *
FILES = ["storygame/runtime/cloudflare.py"]
SPEC = r'''TASK (drop a worry source from the OLDER narrator prompt; no story change). Read .plans/new-game-plan/step4-drop-worry-sources-design.md first (facts, "Older narrator path", changes 2). In storygame/runtime/cloudflare.py the turn prompt adds `What presses on {protagonist}: {pressure}` on every turn (search "What presses on"). In scenes 1A, 1B, 3A, 3B, 3C the pressure text equals the scene objective, so this line repeats the goal every turn. Leave the line out when the pressure's words equal the scene objective's words (reuse the same word-comparison idea as `_outline_words` in storygame/runtime/draft_request.py: lower-case, strip punctuation, split on whitespace; put the helper where both modules can import it without a cycle, or duplicate the three-line helper if importing would create a cycle). Keep the line when the pressure text differs (2A, 2B, 2C). Do not touch the `opening()` path, the entry text, or the draft path.
EXACT NEW TEST (name exact; write it first; build the prompt the way the nearby `test_real_*_prompt_*` tests in tests/test_voiceable_knowledge.py do): tests/test_voiceable_knowledge.py::test_turn_prompt_omits_pressure_equal_to_the_objective (a real 1A turn prompt has no "What presses on" line; a real 2A turn prompt still has one).
Update old tests that pin the old text: tests/fixtures/place_feed/baseline_prompts.json and tests/test_place_scoped_feed.py goldens, tests/test_prompt_presence.py, anything else `rg "What presses on" tests` finds. Do not edit draft_request.py, draft_wire.py, draft_fallback.py or draft_scorer.py (other tasks own them).
''' + "\n" + pack(FILES, ["_section_user_prompt"]) + "\n" + impact(FILES, ["What presses on"])
names = ["test_turn_prompt_omits_pressure_equal_to_the_objective"]
CHECK = r'''timeout 300 $PY -m pytest -q -p no:cacheprovider -n 5 tests/test_voiceable_knowledge.py tests/test_place_scoped_feed.py tests/test_prompt_presence.py tests/test_cloudflare_transport.py > $W/out/wide.log 2>&1 || { tail -30 $W/out/wide.log; exit 1; }
bad=$(git status --porcelain -- data .plans/new-game-plan/step4-run || true)
[ -z "$bad" ] || { echo "no story or frozen file may change in this task: $bad"; exit 1; }
'''
allowed = "^storygame/runtime/cloudflare\\.py$|^tests/"
write("t44", manifest("t44", SPEC, CHECK, allowed, "The older turn prompt leaves out a pressure line that repeats the objective and keeps a distinct one.", names, 3000, 5))
