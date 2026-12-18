from light import *

# Owner, 2026-12-18: the nightly coverage run has failed since 2026-12-13 on one stale expectation. Commit f9803b38
# retires things the next scene does not reference, so the clues left under the 1B bench are no longer in the world
# at 3C; the test still expects them under the bench.
SPEC = r'''TASK NIGHTLYFIX (no model or network call). PROBLEM: tests/test_late_scene_repro.py::test_nonmatching_filler_preserves_authored_custody_across_2a_to_3c is marked @pytest.mark.nightly, so pull-request CI skips it, and the nightly coverage run has failed on it since 2026-12-13. Its last block (after the `for target_scene, expected in EXPECTED_HANDOFF_PLACEMENTS.items():` loop) asserts that route_clue, coded_clue and friend_photograph are still `("park_bench", "under")` and hidden at 3C. Since commit f9803b38 ("Retire unreferenced things at each scene change"), `apply_scene_placements` calls `World.retire_things` after every scene change, so a thing the new scene does not reference has no parent and no relation. That is the intended design, so the test's expectation is stale. The in-loop checks (placements at every handoff) still pass and stay as they are.

THE CHANGE (test only, ONE test): replace that final block so it asserts what the test is named for. Undiscovered clues must never end up in the player's hands because of filler turns. For each of the three ids: `world.parent(entity_id) != "player"` and `world.relation(entity_id) != "carried_by"`, and if the thing still has a parent, `world.is_hidden(entity_id)` is true. Add a one-line comment saying retirement may remove them. Do not assert that they are retired (that is not what this test is about). Change nothing else in the file and no other file. No storygame, story data or fixture edits.

Run: .venv/bin/python -m pytest -q -p no:cacheprovider -n 0 --run-nightly tests/test_late_scene_repro.py ; it must pass. Time it; say in your final message if it takes over 10 seconds.
'''
CHECK = r'''timeout 600 $PY -m pytest -q -p no:cacheprovider -n 0 --run-nightly --no-cov tests/test_late_scene_repro.py > $W/out/lsr.log 2>&1 || { tail -30 $W/out/lsr.log; exit 1; }
tail -1 $W/out/lsr.log
grep -q "carried_by" tests/test_late_scene_repro.py || { echo "the new assertion is missing"; exit 1; }
grep -q "== (\"park_bench\", \"under\")" tests/test_late_scene_repro.py && { echo "stale park_bench expectation still present"; exit 1; } || true
[ -z "$(git status --porcelain -- data storygame)" ] || { echo "story data or runtime changed"; exit 1; }
'''
light("nightlyfix", SPEC, CHECK, r"^tests/test_late_scene_repro\.py$", "The stale park-bench expectation in the nightly test is replaced", [])
