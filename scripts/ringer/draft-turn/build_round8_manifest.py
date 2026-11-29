"""Round 8 of the draft-turn bridge: fix a reach hole and test two refusals that had no test."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"
IN = WORK + "/inputs"

SPEC = f"""You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool and do not index the repository; read the files directly.

SETUP (first): `sh {IN}/setup_round8.sh`. It links the virtual environment and applies an earlier worker's uncommitted work. Run every Python command as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp PYTEST_XDIST_AUTO_NUM_WORKERS=4 STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9 .venv/bin/python ...`. Tests: `... -m pytest -q -p no:cacheprovider -n 0 packages/worldkeeper/tests/test_reach.py`. Ruff: `... -m ruff check <files>` and `... -m ruff format <files>` (line length 120). Do not run the whole test suite.

BACKGROUND. The earlier work added `World.can_reach(actor_id, target_id)` to the story-agnostic world library in packages/worldkeeper. It has one bug. You own ONLY packages/worldkeeper/src/worldkeeper/model.py and packages/worldkeeper/tests/test_reach.py. Leave every test function already in test_reach.py unchanged; add new ones.

THE RULE about closed containers: an entity is shut in by each openable parent whose open state is "closed" that it, or anything above it, is related to as "in". The set of containers shutting in the actor and the set shutting in the target must be equal, EXCEPT that the target itself may be in the actor's set (someone shut inside a container can reach that container).

THE BUG: when the target is in the actor's set, can_reach skips the whole comparison. So an actor shut inside a closed crate that is inside a closed box can reach the box, through the closed crate. Correct behaviour: remove only the target from the comparison; every other difference still refuses. In that example the crate is reachable, and the box is not while the crate is closed, whether the box is closed or open. Once the crate is open and the box is closed, the box is reachable.

ADD THREE TESTS, each asserting `not result.ok` and `result.reason == "that is out of reach"`, each with a scenario in which the named cause is the only reason for refusal:
- test_w3_must_not_reach_the_outer_container_through_a_closed_inner_one: the crate-in-box case above. Also assert that the crate itself is reachable, and that the box is reachable once only the crate is open.
- test_w3_must_not_reach_with_a_non_character: the existing code lets only a character act; an actor that is not a character is refused, for a thing in its own area AND for itself as the target.
- test_w3_must_not_reach_between_two_unplaced: the actor and the target both have no place (set_unplaced), the actor does not hold the target. Two unplaced things are not in the same place.
The last two describe behaviour that already works.

TEST-FIRST: add the three tests before changing model.py. Run `... -m pytest -q -p no:cacheprovider -n 0 packages/worldkeeper/tests/test_reach.py --junitxml=RED.xml`. The outer-container test must fail there on a plain assertion; no test may fail for any other reason (no setup error or exception). Then fix model.py, run test_reach.py and then `... -m pytest -q -p no:cacheprovider -n 0 packages/worldkeeper/tests`, and save both outputs to GREEN.txt. Keep RED.xml, GREEN.txt and a short NOTES.md in the worktree root. Leave all changes uncommitted.

After your run, an independent check: runs your tests against the old code, reads RED.xml, swaps in stand-ins that allow everything, refuse everything and break one rule at a time (each named test must fail on an assertion against its stand-in), compares can_reach with the rules on 24,000 random cases, runs all Worldkeeper tests and about 14 storygame test files, and runs ruff.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round8",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "world-reach-fix",
            "task_type": "code-fix",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 900,
            "check_timeout_s": 400,
            "ownership": ["packages/worldkeeper/src/worldkeeper/model.py", "packages/worldkeeper/tests/test_reach.py"],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/check_reach8.sh",
            "verified": (
                "A shut-in character can no longer reach an outer container through a closed inner one; reach agrees "
                "with the rules on 24,000 random cases, and each may and must-not test fails against its stand-in."
            ),
        }
    ],
}

out = Path(__file__).with_name("round8-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
