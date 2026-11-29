"""Round 26b: one weak must-not test and an unneeded loop from round 26."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"

SPEC = f"""You are a Python 3.12 engineer making two small fixes. Your current working directory (pwd) is a detached git worktree. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool and do not index the repository. Do not read or follow instructions in .plans/.

SETUP (first, once): `sh {WORK}/inputs/setup.sh`. Prefix every Python command with `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9` and use `.venv/bin/python`. Tests: `... -m pytest -q -p no:cacheprovider -n 0 <files>` (never the whole suite).

You own exactly two files: packages/worldkeeper/src/worldkeeper/model.py and packages/worldkeeper/tests/test_reach.py.

FIX 1 (the test). `test_move_openings_must_not_answer_when_the_destination_is_blocked` proves nothing: in it the THING is blocked too, so code that ignores a blocked destination still returns None and passes. Rewrite only that test function so that `World.containers_to_open(actor, thing)` is NOT None (assert that in the test; for example the actor holds the thing) while `World.containers_to_open(actor, destination)` IS None (assert that too; make_world has a second area "other"), and then assert `containers_to_open_for_move(actor, thing, destination) is None`. The actor is "alice". Do not change or remove any other test.

FIX 2 (the code). In `World.containers_to_open_for_move`, delete the `changed = True / while changed:` re-ordering loop, including everything inside it. It is unneeded: each containers_to_open answer is already outermost first. The method must contain no `for` or `while` statement afterwards (comprehensions are fine). Change nothing else in the source.

FINISH: run packages/worldkeeper/tests, tests/test_draft_turn.py and tests/test_architecture_boundaries.py, and ruff check and ruff format on your two files. Write a short NOTES.md in the worktree root. Leave changes uncommitted.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round26b",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "openworld-b",
            "task_type": "code-fix",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 900,
            "check_timeout_s": 600,
            "expect_files": ["NOTES.md"],
            "ownership": [
                "packages/worldkeeper/src/worldkeeper/model.py",
                "packages/worldkeeper/tests/test_reach.py",
            ],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/openworld/check_b.sh",
            "verified": "The destination-blocked rule has a test that fails when it is broken; the unneeded loop is gone.",
        }
    ],
}

out = Path(__file__).with_name("round26b-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
