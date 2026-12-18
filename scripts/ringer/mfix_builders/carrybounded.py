from light import *

# Owner, 2026-12-18: "redo the carry-matrix whole story check as a small bounded test, then delete the old one."
# Probe on the real story: from each scene's committed entry snapshot the bounded search finishes 1B..3C in 2 to 9 search
# points (0.1 to 0.5 s). 1A does not decide even at 300 points; the canonical-path test already proves 1A can be left.
SPEC = r'''TASK CARRYBOUNDED (no model or network call). In tests/test_carry_matrix.py replace the whole-story test with a small bounded test. Edit only tests/test_carry_matrix.py.

Delete `test_whole_real_story_has_a_reachable_entry_state_for_every_scene` together with the two comment lines and the two decorators (`@pytest.mark.nightly`, `@pytest.mark.story_in_flux`) above it, and the `load_story_package` import if nothing else in the file uses it (check with ruff).

Add in its place a parametrized test named `test_every_scene_after_the_first_can_be_left_from_its_committed_entry_state`, with a short comment above it saying: it searches each scene alone, starting from that scene's committed entry snapshot, with a small search budget, instead of searching every route through the whole story; the first scene is skipped because its search does not finish within a small budget and tests/test_canonical_entry_path.py already proves the canonical path leaves it.

The test uses the real story at data/stories/continuity-initiative (ROOT / "data/stories/continuity-initiative"). Parametrize over the scene ids of `load_story_package(root).pacing.scenes[1:]` (compute the ids at import time or use a module-level helper; a module-scoped fixture may hold the loaded package). For each scene id the body is exactly this probe (verified on this repo, each scene takes 0.1 to 0.5 s):

    played = carry_matrix_module._legacy_package(package)
    snapshot = load_entry_snapshot(root, scene_id)
    state = state_from_snapshot(played, snapshot, root)
    worker = carry_matrix_module._SearchWorker(played, scene_id, carry_matrix_module.forward_reads(played, scene_id), 40)
    result = worker.search(carry_matrix_module._Point(state.snapshot()))
    assert result.outcome == "earned"

with `from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot`. (If `_SearchWorker` needs the module global `_WORKER_PACKAGE`, set it with monkeypatch.setattr(carry_matrix_module, "_WORKER_PACKAGE", played); the probe worked without it.) The assertion message should name the scene and the outcome. Do not mark the test nightly or story_in_flux. No other test in the file changes; other tests in that file may take up to 3 s, so do not try to speed them up.
'''
CHECK = r'''grep -q "def test_whole_real_story_has_a_reachable_entry_state_for_every_scene" tests/test_carry_matrix.py && { echo "old whole-story test still present"; exit 1; }
grep -q "story_in_flux" tests/test_carry_matrix.py && { echo "story_in_flux marker still in test_carry_matrix.py"; exit 1; }
grep -q "def test_every_scene_after_the_first_can_be_left_from_its_committed_entry_state" tests/test_carry_matrix.py || { echo "new test missing"; exit 1; }
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 0 --no-cov --durations=0 --durations-min=4.0 tests/test_carry_matrix.py > $W/out/cm.log 2>&1 || { tail -40 $W/out/cm.log; echo "carry matrix tests failed"; exit 1; }
tail -1 $W/out/cm.log
n=$($PY -m pytest -q -p no:cacheprovider -n 0 --no-cov --collect-only tests/test_carry_matrix.py -k every_scene_after_the_first 2>/dev/null | grep -c "::")
[ "$n" -ge 8 ] || { echo "expected at least 8 scene cases, got $n"; exit 1; }
slow=$(grep -E "^[0-9.]+s (call|setup|teardown) " $W/out/cm.log || true)
[ -z "$slow" ] || { echo "4 s or more:"; echo "$slow"; exit 1; }
'''
light("carrybounded", SPEC, CHECK, r"^tests/test_carry_matrix\.py$", "The whole-story carry-matrix test is replaced by a bounded per-scene test", [])
