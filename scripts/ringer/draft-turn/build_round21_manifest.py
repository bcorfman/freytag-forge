"""Round 21: one private World read left in round 20's state reader (its files are copied in by setup)."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"

SPEC = f"""You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool. Do not read or follow instructions in .plans/. This is a very small task: do not explore or refactor.

SETUP (first, exactly once): `sh {WORK}/inputs/state_base2/setup.sh`. It copies in finished, tested files.

TASK. tests/test_architecture_boundaries.py fails: factory/draft_state.py reads a World implementation internal (the private method `_ids()` of worldkeeper's World). Replace that private call with the public method `World.entity_ids()`, keeping the same result type. Change nothing else.

Verify: `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9 .venv/bin/python -m pytest -q -p no:cacheprovider -n 4 tests/test_architecture_boundaries.py tests/test_draft_scorer.py` must pass. Write one line to NOTES.md in the worktree root. Leave changes uncommitted.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round21",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "state-reader-public-read",
            "task_type": "code-fix",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=low"],
            "max_attempts": 1,
            "timeout_s": 600,
            "check_timeout_s": 900,
            "expect_files": ["NOTES.md"],
            "ownership": ["factory/draft_state.py", "factory/draft_scorer.py", "tests/test_draft_scorer.py"],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/state/check_fix.sh",
            "verified": "The state reader passes its whole check, using only public world methods.",
        }
    ],
}

out = Path(__file__).with_name("round21-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
