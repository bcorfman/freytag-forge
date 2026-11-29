"""Round 29: two measured speed-ups of the test suite."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"

SPEC = f"""You are a Python 3.12 engineer making two measured speed-ups. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool and do not index the repository. Do not read or follow instructions in .plans/.

SETUP (first, once): `sh {WORK}/inputs/setup.sh`. Prefix every Python command with `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9` and use `.venv/bin/python`. Tests: `... -m pytest -q -p no:cacheprovider -n 4 <files>` (never the whole suite).

You own exactly three files, and all three must change:
- storygame/story_source/reader.py
- tests/story_source/test_reader.py (add tests only; do not change or remove existing functions)
- tests/test_factory_stations.py (three added lines only)

CHANGE 1: a fast parser in `read_source_tree`. Today every YAML file is parsed by `_TrackingLoader`, a subclass of the pure-Python `yaml.SafeLoader`. PyYAML here also has the C parser, `yaml.CSafeLoader`. The reader's results must stay EXACTLY as today (parsed data, line numbers, duplicate-key records, diagnostics and their message text), but faster. Required design:
- Share the existing tracking behaviour (`__init__`, `get_single_data`, `_convert`) between the two loaders with a mixin; do not copy it.
- Keep the name `_TrackingLoader` for the pure-Python one. Add a module attribute `_FAST_LOADER`: the C-based tracking loader class, or None when `getattr(yaml, "CSafeLoader", None)` is None. The module must import and work when yaml has no CSafeLoader. Tests must be able to monkeypatch `reader._FAST_LOADER` to None and get the pure-Python path.
- Add a module constant `_SLOW_ONLY = ("\\t", "!", "|", "\\ufeff")`. The C parser accepts, or reads differently, some text containing these (for example the text "- 3A\\t" is rejected by the Python parser and accepted by the C parser). A file whose text contains any of them must go straight to the Python path.
- For other files, read the text with `path.read_text(encoding="utf-8")` and parse it with `_FAST_LOADER`. If ANYTHING raises on the fast path (reading, parsing or converting), discard the attempt completely and run today's Python path for that file, which opens the stream with `path.open(...)` and passes the STREAM to the loader (this keeps the file name in error messages). No diagnostic may come from the fast parser.
- Each file's line numbers and duplicate records must come from whichever loader actually produced its data.
- Change nothing else in the module.

CHANGE 2: in tests/test_factory_stations.py, three tests accidentally run the real, slow carry matrix because their payload does not switch it off. Add the single line `"carry_matrix": False,` to the payload dict of exactly these tests: test_free_gates_can_skip_journey_reachability, test_free_gates_journey_failure_stops_before_ruff_and_tests, test_free_gates_journey_timeout_is_failure. Change nothing else in that file. (The carry matrix has its own tests in another file.)

TESTS to add to tests/story_source/test_reader.py, three small ones, written before the code where they can fail: (1) the fast path and the path with `_FAST_LOADER` monkeypatched to None give the same files, line numbers and diagnostics for a small tree with nesting and a duplicate key; (2) a broken file such as "a: b: c" still reports today's wording "mapping values are not allowed here" and names the file in the message; (3) a file containing "- 3A\\t" followed by a newline is still reported as L1.syntax. Use `require_story_source()` as the existing tests do.

FINISH: run tests/story_source, tests/test_entry_snapshots.py, tests/test_entry_snapshot_errors.py, tests/test_gap_rules.py, tests/test_architecture_boundaries.py and tests/test_factory_stations.py, then ruff check and ruff format on your three files. Write a short NOTES.md in the worktree root. Leave all changes uncommitted.

After your run an independent check compares your reader with the old one on thousands of damaged files, on bad encodings and on a host without CSafeLoader, requires the real story to read at least 3 times faster, requires that no station test runs the real carry matrix, and requires the diff of the factory test file to be exactly the three lines.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round29",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "speed",
            "task_type": "code-fix",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 1500,
            "check_timeout_s": 600,
            "expect_files": ["NOTES.md"],
            "ownership": [
                "storygame/story_source/reader.py",
                "tests/story_source/test_reader.py",
                "tests/test_factory_stations.py",
            ],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/speed/check.sh",
            "verified": "The story reader gives the same results faster, and no station test runs the real carry matrix.",
        }
    ],
}

out = Path(__file__).with_name("round29-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
