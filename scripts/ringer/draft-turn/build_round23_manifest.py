"""Round 23: publishing an accepted piece must not copy the story package."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"

SPEC = f"""You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool and do not index the repository; read the files directly. Do not read or follow instructions in .plans/.

SETUP (first): `sh {WORK}/inputs/setup.sh`. Prefix every Python command with `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9` and use `.venv/bin/python`.

YOU OWN ONLY storygame/runtime/draft_turn.py and tests/test_draft_turn.py. Existing test functions stay exactly as they are. This is a small fix; change nothing else.

DEFECT. run_draft_line publishes an accepted piece with `object.__setattr__(state, "__dict__", deepcopy(starting.__dict__))`. That replaces the state's internals and deep-copies the immutable story package, so after every accepted turn `state.package` is a different object (RuntimeState.__deepcopy__ shares the package, but copying __dict__ bypasses it, and caches keyed on the package object miss).

FIX. Publish with the state's own API: state.restore_snapshot(starting.snapshot()) (read both in storygame/runtime/state.py). No access to __dict__ and no object.__setattr__.

TEST FIRST. Add test_publishing_keeps_the_loaded_story_object to tests/test_draft_turn.py: run an accepted piece and assert state.package is the same object as before, and that the published state was written (turn_index advanced). Run it before the fix and confirm it fails on that assertion. Then fix, run tests/test_draft_turn.py (under 30 s with -n 0), tests/test_architecture_boundaries.py, and ruff check and ruff format on your two files. Leave all changes uncommitted.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round23",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "publish-fix",
            "task_type": "code-fix",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=low"],
            "max_attempts": 2,
            "timeout_s": 600,
            "check_timeout_s": 600,
            "expect_files": [],
            "ownership": ["storygame/runtime/draft_turn.py", "tests/test_draft_turn.py"],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/turnfix/check.sh",
            "verified": "Publishing an accepted piece keeps the same story package object.",
        }
    ],
}

out = Path(__file__).with_name("round23-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
