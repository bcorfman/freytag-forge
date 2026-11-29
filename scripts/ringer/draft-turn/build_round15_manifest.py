"""Round 15 of the draft-turn bridge: tests for the must-not rules of the record fields added with E10a."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"

SPEC = f"""You are a Python 3.12 test engineer. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool and do not index the repository; read the files directly. Do not read or follow instructions in .plans/.

SETUP (first): `sh {WORK}/inputs/setup.sh`. Run every Python command as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9 .venv/bin/python ...`. Tests: `... -m pytest -q -p no:cacheprovider -n 0 tests/test_draft_record.py` (must finish in under 20 s; never run the whole suite). Ruff: `... -m ruff check tests/test_draft_record.py` and `... -m ruff format tests/test_draft_record.py` (line length 120).

TASK. storygame/runtime/draft_record.py is the strict typed record of one game turn. The project owner requires a test for everything that must NOT happen. Some newer fields have none: the code is right today, but nothing would notice if a rule broke. Add the missing tests.

YOU OWN ONLY tests/test_draft_record.py. Change no source. Only ADD new functions: every existing function, including its parametrize decorators and tables, stays exactly as it is (adding a row to an existing table counts as a change). Name new tests test_e0_must_not_... and parametrize them so they stay compact.

THE RULES. Each must be refused with pydantic ValidationError:
- an entry of `commitments`: `kind` other than "promise" or "relationship"; `kind` missing; `by` missing; `about` missing; `by` not a string; `to` neither a string nor null; `about` not a list; an item of `about` not a string.
- `about_ids`: not a list; an item that is not a string.
- `objective_changed`: not a boolean.
- an entry of `changes`: `previous_under` not a boolean; `axis` neither a string nor null; `previous` neither a string nor null.

WHAT MAKES A TEST COUNT. In each case the named rule must be the ONLY reason for the refusal: everything else is valid, and a nearby valid record is shown to be accepted. Code that ignored that rule, accepting ANY value there (or giving a missing field a default), must make your test fail on a plain assertion (pytest.raises "DID NOT RAISE" counts). So do not use only values that a looser type would still refuse, and do not let a second invalid value mask the rule. If a rule above does not hold on the current code, keep the test and report it at the top of NOTES.md.

FINISH: run the tests and ruff. Write a short NOTES.md in the worktree root (what you added, anything that did not hold). Leave all changes uncommitted.

After your run, an independent check confirms that only your test file changed and no existing test function changed, switches off each rule above one at a time and requires some test in this file to fail on an assertion for each, runs the focused tests within a time limit, and runs ruff.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round15",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "must-not-record",
            "task_type": "test-hardening",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 900,
            "check_timeout_s": 420,
            "expect_files": ["NOTES.md"],
            "ownership": ["tests/test_draft_record.py"],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/e0gap/check.sh",
            "verified": (
                "Switching off any one must-not rule of the newer turn-record fields now makes a test fail."
            ),
        }
    ],
}

out = Path(__file__).with_name("round15-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
