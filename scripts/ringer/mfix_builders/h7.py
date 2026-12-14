from common import *
SPEC = r'''TASK H7 (tiny, test-only): the story source for scene 2B now has three lines in `pressure_moments.theorist` (two were added, committed on this branch). tests/test_scene_wants.py::test_scene_pressure_moments_load_for_2b_2c_and_1a pins the old one-line list. Update ONLY the expected "2B" "theorist" list in that test so it equals the three lines, in this order, character for character (the first is unchanged, the second and third are new). Build each string exactly as the existing test builds the first (adjacent string literals inside the list, lines at most 120 characters, double quotes with the inner quotes in single-quoted pieces as the file already does):
1. $theorist hooks a chair out of the aisle with his foot so nothing will scrape if they have to move. "Two minutes," he whispers. "Then we go, with it or without it."
2. $theorist checks the end of the aisle, then the screen, then the aisle again. "Whatever you are doing," he whispers, "do it in the next minute."
3. $theorist has stopped whispering. He stands with his back to the shelving and his eyes on the gap where the aisle turns, counting the supervisor's steps.
Write the change, run `.venv/bin/python -m pytest -q -p no:cacheprovider -n 0 tests/test_scene_wants.py` and see it pass (before your edit it fails on the 2B theorist assertion; say so in your final message). Change nothing else: no story source, no other test.
'''
CHECK = r'''git diff --quiet HEAD -- data storygame || { echo "only tests/test_scene_wants.py may change"; exit 1; }
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 4 tests/test_scene_wants.py tests/test_idle_scenes.py tests/test_draft_pressure.py > $W/out/wide.log 2>&1 || { tail -30 $W/out/wide.log; exit 1; }
'''
write("h7", manifest("h7", SPEC, CHECK, "^tests/test_scene_wants\\.py$", "The 2B pressure pool test pins Brandon's three lines.", [], 1200, 14))
