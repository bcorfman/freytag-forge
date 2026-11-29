"""Round 18: World keeps a closed container shut around the one moving things; one shared reach helper."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"

SPEC = f"""You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool and do not index the repository; read the files directly. Do not read or follow instructions in .plans/.

SETUP (first): `sh {WORK}/inputs/setup.sh`. Prefix every Python command with `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9` and use `.venv/bin/python`. Tests: `... -m pytest -q -p no:cacheprovider -n 0 packages/worldkeeper/tests/test_reach.py`; all world tests: the directory packages/worldkeeper/tests. Never run the whole repository suite. Ruff: `... -m ruff check <files>` and `... -m ruff format <files>` (line length 120). Time budget: the world tests must finish in under 30 s.

BACKGROUND. packages/worldkeeper/src/worldkeeper/model.py tracks where everything is. World.move opens a closed openable container at either end of a move when the thing is "in" it. That is wrong when the one doing the moving is shut inside that container: someone in a closed crate who puts down what they hold, or picks something up off the crate floor, does not open the crate.

YOU OWN ONLY packages/worldkeeper/src/worldkeeper/model.py and packages/worldkeeper/tests/test_reach.py. worldkeeper must stay story-agnostic.

TASK 1: World.move gets an optional keyword argument `by=None`, the one doing the moving.
- With by=None: behaviour is exactly as today, for every move.
- `by` that does not exist: refused with reason "unknown entity", nothing changes.
- A closed openable container that `by` is inside (at any depth, with the "in" relation somewhere along by's chain) stays closed. This applies to the container the thing leaves and to the one it goes into.
- Every other container opens as it does today, including a second closed container that `by` is not inside.
- When `by` is the entity being moved (someone moving themselves), behaviour is exactly as today.
- `by` changes nothing else: no new reach check, no new refusal. Do not change _effect_move's behaviour.

TASK 2: can_reach and containers_to_open currently each repeat the same checks (actor and target exist, actor kind, missing, hidden, same place) and each define their own closed_containers helper. Move the shared checks and that helper into ONE private method both use. This is a pure refactor: every answer and reason of both methods must stay exactly the same, including actor == target.

TESTS FIRST, in packages/worldkeeper/tests/test_reach.py. Only ADD functions; every existing function stays exactly as it is. Add these eight, with exactly these names (a person can only be placed in an area or an enterable thing; read make_world):
- test_w3_must_not_open_a_closed_destination_the_mover_is_inside (the mover, inside the closed crate, puts what it holds into the crate)
- test_w3_must_not_open_a_closed_source_the_mover_is_inside (the mover, inside the closed crate, takes a thing that is in the crate)
- test_w3_must_not_open_an_outer_closed_container_the_mover_is_inside (the mover is inside something else that is itself inside the closed crate, so the crate is NOT the mover's direct parent; the move goes into or out of the crate)
- test_w3_must_not_move_for_an_unknown_mover (refused, and the thing has not moved)
- test_w3_may_open_a_closed_destination_the_mover_is_outside (with by= set)
- test_w3_may_open_another_closed_container_while_inside_one (the other one opens, the one around the mover stays closed; assert both)
- test_w3_may_open_when_the_mover_moves_itself (by == the moved entity, moving OUT of the closed crate; it opens as today)
- test_w3_may_open_without_a_mover (no by=, the mover's surroundings open as today)
Each test must assert the move's result and the open/closed state or placement that its name is about.

THE FAILING RUN: before implementing, add ONLY the parameter `by=None` to move's signature and ignore it, then run the test file with `--junitxml=RED.xml`. The four must_not tests must fail on plain assertions there (not TypeError or a setup error). Keep RED.xml. Then implement.

FINISH: run all world tests. Keep RED.xml and a short NOTES.md in the worktree root. Leave all changes uncommitted.

After your run, an independent check: confirms no existing test function changed; checks RED.xml; replaces move with stand-ins that each break one rule and requires the named test to fail on an assertion; compares can_reach, containers_to_open and mover-less moves with today's code on thousands of random layouts; checks moves with a mover on random layouts; confirms the two reach methods no longer carry their own copies of the shared checks; runs the world tests and the engine tests that use the world, within a time limit; and runs ruff.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round18",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "move-keeps-shut",
            "task_type": "code-feature",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 1200,
            "check_timeout_s": 600,
            "expect_files": ["NOTES.md", "RED.xml"],
            "ownership": [
                "packages/worldkeeper/src/worldkeeper/model.py",
                "packages/worldkeeper/tests/test_reach.py",
            ],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/moveby/check.sh",
            "verified": (
                "Moving things never opens a closed container around the one moving them; the two reach questions "
                "share one set of checks and answer as before."
            ),
        }
    ],
}

out = Path(__file__).with_name("round18-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
