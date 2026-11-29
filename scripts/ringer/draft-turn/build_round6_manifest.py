"""Round 6 of the draft-turn bridge: fix an import regression and close test gaps in the World rungs."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"
IN = WORK + "/inputs"

SPEC = f"""You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool and do not index the repository; read the files directly.

SETUP (first): `sh {IN}/setup_round6.sh`. It links the virtual environment and applies an earlier worker's uncommitted work. Run every Python command as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9 .venv/bin/python ...`. Tests: `... -m pytest -q -p no:cacheprovider -n 0 packages/worldkeeper/tests/test_player_turn.py`. Ruff: `... -m ruff check <files>` and `... -m ruff format <files>` (line length 120). Do not run the whole test suite.

BACKGROUND. The earlier work added player-turn rules to the story-agnostic world library in packages/worldkeeper. It is nearly complete. It has one regression and some missing tests. You own ONLY packages/worldkeeper/src/worldkeeper/state_export.py, packages/worldkeeper/src/worldkeeper/model.py and packages/worldkeeper/tests/test_player_turn.py. Leave every other file, including the other changes the setup applied, exactly as it is. Keep every test function already in test_player_turn.py unchanged; add new test functions.

FIX 1, the regression (state_export.import_state). The committed code REFUSES a malformed snapshot: it returns a result with ok False and writes nothing. The new code RAISES `TypeError: unhashable type` when a fact's "subject" is a list or dict, or when a created subject's "wk_kind" value is a list or dict, because it puts these into a set or looks them up in a dict before checking that they are strings. import_state must never raise for any JSON-shaped fact fields: a subject, object or value that is a list, dict, number or null where a string is needed must give a refusal, with nothing changed. A created subject is accepted only when every "wk_kind" value is a string naming a schema kind. Keep the refusal reason "unknown world subject: <subject>" for subjects that are not accepted. Add test_w8_ tests: a list subject, a dict subject, a number subject, and a created subject whose "wk_kind" value is a list and one whose value is a dict, each with an otherwise valid "wk_name"; each is refused and `export_state()` is unchanged.

FIX 2, a loop guard (model.World.stays_shut_away). Its walk up the parents is a `while` loop with no protection against a parent cycle in damaged facts. Walk `(parent_id, *world.chain(parent_id))` instead (`chain` already stops on cycles). Behaviour is otherwise unchanged.

MISSING TESTS (the behaviour already works; add tests only, one new function each):
- test_w9_missing_status_is_not_unavailable: a thing whose status is set to "missing" with `set_status` is not in `unavailable_ids()`, and the call writes nothing.
- a test_w2_ test: open before and open after gives False.
- a test_w2_ test: a new place that exists in the later world but not in `before` gives False even when it sits inside a closed container in the later world. Make it by creating a container inside a closed openable AFTER taking the `before` copy.
- a test_w2_ test: an open or non-openable container, and separately a supporter, each inside a closed openable in both states, gives True.

TEST-FIRST: first add the tests without changing the two source files. Run test_player_turn.py and save the FULL output to RED.txt in the worktree root (replacing the old file): the malformed-snapshot tests must fail there because import_state raises. The other new tests pass already; that is expected. Then make the two fixes, run the same file and then `... -m pytest -q -p no:cacheprovider -n 0 packages/worldkeeper/tests`, and save both outputs to GREEN.txt (replacing it). Append a section to the existing NOTES.md saying what you changed. Leave all changes uncommitted.

After your run, an independent check runs your tests against the earlier import code (they must fail), runs its own cases, plants faults that your tests must catch (including counting "missing" as unavailable, and judging a new place as if it had existed before), runs all Worldkeeper tests and about 20 storygame test files, and runs ruff.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round6",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "world-rungs-fix",
            "task_type": "code-fix",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 1200,
            "check_timeout_s": 400,
            "ownership": [
                "packages/worldkeeper/src/worldkeeper/model.py",
                "packages/worldkeeper/src/worldkeeper/state_export.py",
                "packages/worldkeeper/tests/test_player_turn.py",
            ],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/check_world6.sh",
            "verified": (
                "A malformed snapshot is refused again instead of crashing, the tests catch all 13 planted faults, "
                "and the Worldkeeper and chosen storygame tests pass."
            ),
        }
    ],
}

out = Path(__file__).with_name("round6-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
