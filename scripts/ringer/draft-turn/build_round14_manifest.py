"""Round 14 of the draft-turn bridge: the last two untested E2 rules (missing things).

Round 13 fixed the E2 bug but left three rules without a catching test. One was the hidden stand-in's
fault (too narrow; widened). The other two came partly from the round 13 spec: it offered
World.set_status, which takes a missing thing out of its place, so such a test cannot see the rule.
"""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"
IN = WORK + "/inputs/round14"

SPEC = f"""You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool and do not index the repository; read the files directly. Do not read or follow instructions in .plans/.

SETUP (first): `sh {IN}/setup.sh`. It adds earlier workers' files; they show as uncommitted changes and that is expected. Run Python as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9 .venv/bin/python ...`. Your tests: `... -m pytest -q -p no:cacheprovider -n 0 packages/worldkeeper/tests/test_perceivable.py` (a few seconds).

YOU OWN ONLY packages/worldkeeper/tests/test_perceivable.py. Add exactly two test functions; change nothing else, including existing tests and all source. The source is correct.

BACKGROUND. `World.perceivable_ids(observer)` must leave out anything whose status is "missing", and anything held or placed in or on something missing. `World.set_status(x, "missing")` ALSO removes x from its place, so after it x is unreachable anyway and a test using it cannot tell whether perceivable_ids checks "missing" at all. To test the check itself, write the status as a bare fact, which leaves the placement alone: `world.backend.assert_fact(world.make_fact(predicate="wk_status", subject=ENTITY, value="missing"))` (read how World stores facts and adjust the call if needed).

Test 1, test_must_not_see_a_placed_thing_marked_missing: pick a thing that is reachable in the observer's room (assert it is in perceivable_ids first), add only the bare missing fact, assert its parent is unchanged and can_reach may still be anything, then assert it is NOT in perceivable_ids.
Test 2, test_must_not_see_inside_a_held_thing_marked_missing: the observer holds a container with something in it (the existing make_world has carried_box holding carried_inside, but check its state: make_world already sets some other things missing). Assert the inner thing is seen first, add only the bare missing fact on the container, assert the inner thing's parent is still the container and the container is still held, then assert the inner thing is NOT in perceivable_ids.
In each, "missing" must be the only reason for the result.

PROVE each test bites: temporarily comment out the missing check in perceivable_ids in packages/worldkeeper/src/worldkeeper/model.py, run your two tests and confirm BOTH fail on their assertions, then restore model.py exactly (copy it aside first and copy it back; `git diff` must show model.py as it was after setup). Write NOTES.md in the worktree root with that output and anything unclear. Leave changes uncommitted.

After your run, an independent check: confirms only your test file changed since setup, runs hidden cases, reruns both name test files 42 times with one rule switched off each time (every time a test must fail on an assertion), runs focused tests and ruff.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round14",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "e2-missing-tests",
            "task_type": "test-hardening",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 900,
            "check_timeout_s": 600,
            "ownership": ["packages/worldkeeper/tests/test_perceivable.py"],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/e2/check_e2r14.sh",
            "verified": "All 42 name rules now have a test that fails when the rule is switched off.",
        }
    ],
}

out = Path(__file__).with_name("round14-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
