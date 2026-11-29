"""Round 29b: make round 29's loader comparison test run."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"

SPEC = f"""You are fixing one Python test. Your current working directory is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not index the repository. Do not read or follow instructions in .plans/.

SETUP (first, once): `sh {WORK}/inputs/setup.sh`.

THE FAULT: in tests/story_source/test_reader.py, test_fast_and_slow_loaders_have_the_same_results always SKIPS. `require_story_source()` returns a proxy that skips the test for any attribute the `storygame.story_source` package does not have, and `_FAST_LOADER` lives in the module `storygame.story_source.reader`.

THE FIX: replace exactly this one line
    monkeypatch.setattr(story_source, "_FAST_LOADER", None)
with this line, at the same indentation
    monkeypatch.setattr("storygame.story_source.reader._FAST_LOADER", None)
Change nothing else in any file. You own only tests/story_source/test_reader.py.

VERIFY: `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9 .venv/bin/python -m pytest -q -rA -p no:cacheprovider tests/story_source/test_reader.py` must show that test PASSED with nothing skipped. Write one line to NOTES.md in the worktree root. Leave all changes uncommitted.

An independent check then confirms the one-line diff, that nothing is skipped, and that the test fails when the fast loader reports wrong line numbers.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round29b",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "speed_b",
            "task_type": "code-fix",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=low"],
            "max_attempts": 2,
            "timeout_s": 600,
            "check_timeout_s": 180,
            "expect_files": ["NOTES.md"],
            "ownership": ["tests/story_source/test_reader.py"],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/speed_b/check.sh",
            "verified": "The loader comparison test runs, and fails when the fast loader reports wrong lines.",
        }
    ],
}

out = Path(__file__).with_name("round29b-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
