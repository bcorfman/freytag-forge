"""Round 33: labelled block text in the YAML validator, and two repeated snapshot rechecks."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"

SPEC = f"""You are a Python 3.12 engineer. Your current working directory is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not index the repository. Do not read or follow instructions in .plans/.

SETUP (first, once): `sh {WORK}/inputs/setup.sh`. Prefix every Python command with `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9` and use `.venv/bin/python`. Tests: `... -m pytest -q -p no:cacheprovider -n 4 <files>` (never the whole suite).

You own exactly three files, and all three must change: storygame/fast_yaml.py, tests/story_source/test_reader.py, tests/test_factory_stations.py. No test you add may be skipped.

PART 1: a bug in storygame/fast_yaml.py `find_problem`. Its rule "a block scalar header must be followed by a space or a new line" starts reading at `event.start_mark.index`. When the block scalar has an anchor (a label such as `a: &x |`), that index is where the ANCHOR starts, not the "|" or ">". Two results, both wrong:
  - valid text is refused: "a: &x |\\n  y\\n"
  - damaged text can get through when the anchor name looks like header characters: "a: &1 |#\\n  y\\n" is accepted.
FIX: for an anchored block scalar, find the real indicator: skip the anchor name, then any spaces, line breaks (including \\r, \\x85, \\u2028, \\u2029) and comments (a comment may itself contain "|" or ">"), and apply the same header rule at that position. Unanchored block scalars behave as today. Keep the reported line as it is today.
With the bug fixed, the extra condition in the early-return shortcut that forces event parsing whenever the text has "&" and "|" or ">" is no longer needed: a bad header, anchored or not, already contains "|" or ">" run into other text, which the shortcut detects. Remove that condition.
TESTS in tests/story_source/test_reader.py, written first and seen to fail: anchored block scalars in several layouts are accepted (same line, indicator on a later line, a comment between, ">-", "|2"); anchored run-on headers are refused, including "a: &1 |#\\n  y\\n".

PART 2 (the owner asked for this): in tests/test_factory_stations.py, the two tests `test_free_gates_refreshes_entry_snapshots_only_in_ticket_tree` and `test_free_gates_formats_ticket_tree_before_refreshing_snapshots` each end by re-running a snapshot check that the station under test has just passed: the line `assert free_gates_module.check_entry_snapshots(story_root) == []`. Delete that one line from each. Change nothing else in that file.

RUN: tests/story_source, tests/test_factory_stations.py, tests/test_architecture_boundaries.py; then ruff check and ruff format on your three files. Write a short NOTES.md in the worktree root. Leave all changes uncommitted.

An independent check compares your validator with today's on 60,000 generated texts: the only changes allowed are accepting anchored block text that the original pure-Python reader also accepts, and refusing what that original refuses.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round33",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "anchor",
            "task_type": "code-fix",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 1500,
            "check_timeout_s": 600,
            "expect_files": ["NOTES.md"],
            "ownership": ["storygame/fast_yaml.py", "tests/story_source/test_reader.py", "tests/test_factory_stations.py"],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/slow/check_g.sh",
            "verified": "Labelled block text is judged at its real header, and the two repeated rechecks are gone.",
        }
    ],
}

if __name__ == "__main__":
    out = Path(__file__).with_name("round33-manifest.json")
    out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
    print(out)
