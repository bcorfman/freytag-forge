"""Round 34: remove tests of code this project does not own or customise."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"

SPEC = f"""You are removing tests that check third-party libraries rather than this project. Your current working directory is a detached git worktree. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not index the repository. Do not read or follow instructions in .plans/.

SETUP: `sh {WORK}/inputs/setup.sh`. Prefix Python commands with `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9` and use `.venv/bin/python`.

Make exactly these three edits and nothing else:
1. tests/story_source/test_yamlio.py: delete the functions `test_comments_and_key_order_survive_a_scalar_change` and `test_multiline_scalars_keep_their_values`, and any import that is then unused. Keep `test_committed_story_source_round_trips_byte_identically` unchanged.
2. tests/story_source/test_reader.py: delete only the line `    assert "mapping values are not allowed in this context" in diagnostics[0].message`.
3. tests/test_environment_smoke_direct.py, in `test_unknown_slots_are_rejected`: replace the line `    assert "invalid choice" in capsys.readouterr().err` with `    assert "nope" in capsys.readouterr().err`.

Run those three files with `-m pytest -q -p no:cacheprovider`, then ruff check and ruff format on them. Write one line to NOTES.md in the worktree root. Leave all changes uncommitted.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round34",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "library-tests",
            "task_type": "code-fix",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=low"],
            "max_attempts": 2,
            "timeout_s": 600,
            "check_timeout_s": 200,
            "expect_files": ["NOTES.md"],
            "ownership": [
                "tests/story_source/test_yamlio.py",
                "tests/story_source/test_reader.py",
                "tests/test_environment_smoke_direct.py",
            ],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/slow/check_h.sh",
            "verified": "Only the agreed library tests and wording checks are gone, and the three files pass.",
        }
    ],
}

if __name__ == "__main__":
    out = Path(__file__).with_name("round34-manifest.json")
    out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
    print(out)
