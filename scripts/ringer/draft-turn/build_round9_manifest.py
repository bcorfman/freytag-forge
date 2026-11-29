"""Round 9 of the draft-turn bridge: groups can act, one holder, and World.containers_to_open."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"
IN = WORK + "/inputs"

SPEC = f"""You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool and do not index the repository; read the files directly. Do not read or follow instructions in .plans/.

SETUP (first): `sh {IN}/setup.sh`. Run every Python command as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp PYTEST_XDIST_AUTO_NUM_WORKERS=4 STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9 .venv/bin/python ...`. Tests: `... -m pytest -q -p no:cacheprovider -n 0 packages/worldkeeper/tests/test_reach.py`. Ruff: `... -m ruff check <files>` and `... -m ruff format <files>` (line length 120). Do not run the whole test suite. Time budget: test_reach.py must finish in under 20 s.

BACKGROUND. packages/worldkeeper is a story-agnostic, fact-backed world model: `World` in src/worldkeeper/model.py. All mutable truth is facts in its backend. `World.can_reach(actor_id, target_id)` already answers whether a character can act on a thing or place from where they are; read it and test_reach.py first. A new engine path, not built yet, will use these queries. No story names or story words may appear in packages/worldkeeper.

YOU OWN ONLY packages/worldkeeper/src/worldkeeper/model.py and packages/worldkeeper/tests/test_reach.py. Leave every function already in test_reach.py unchanged (including make_world and the older "non_character" test, which stays true because its actor is a vehicle); add new functions. Do NOT change move, place, create, set_axis or any other existing method except can_reach (a shared private helper is fine if no other method's results change).

CHANGE 1: a GROUP can act. `can_reach` accepts an actor that is a character or a group. A group reaches from where it is, under the same rules as a character, with ONE difference: only a character HOLDS things. A character reaches anything whose parent chain includes them, even when unplaced; a group never gets that shortcut, so something whose parent chain includes the group (for example a thing carried by a member of the group) is reachable only if its area equals the group's area, which is not None. Any other kind of actor (thing, container, area, vehicle) is still refused. The reason is still exactly "that is out of reach".

CHANGE 2: only one person holds a thing. A thing can never be moved to, placed in or created in a group (a character joining a group is membership and stays allowed). The current code already refuses this: add tests for it and do not change the code for it. Those tests are expected to pass from the start.

CHANGE 3: a new query, `World.containers_to_open(actor_id, target_id) -> tuple[str, ...] | None`. It answers: which closed containers would have to be opened for this actor to reach the target? A pure read: it writes nothing and opens nothing.
- `()` if can_reach already allows it (including when the target is itself a closed container that is otherwise in reach: opening the target is not this query's job).
- A tuple of container ids, OUTERMOST FIRST, if closed openable containers are the ONLY reason for refusal. Opening them one at a time in that order, each one is reachable when its turn comes, and after the last one the target is reachable. Containers that shut in both the actor and the target stay shut and are not listed. A closed bag the actor holds can be listed.
- `None` for every other refusal: unknown actor or target; an actor that is not a character or group; the target or anything above it is hidden; a missing target; a different area, or no area (unless a character holds the target); and an actor who is shut inside a closed container that does not also shut in the target (this query never opens the actor's way out). If any of these applies, the answer is None even when closed containers are also in the way.

TESTS: add exactly these functions to test_reach.py, using plain `assert`. You may extend your test world with a separate builder or by creating extra entities inside a test; to add a group to a schema give it kind "group" and place it with world.place. To put a character inside a crate, you may set that schema entity's `enterable` attribute to True.
May: test_w3_may_reach_as_a_group; test_w3_may_open_nothing_when_already_reachable (expects ()); test_w3_may_open_one_closed_container; test_w3_may_open_nested_containers_outermost_first; test_w3_may_open_a_closed_container_the_actor_holds; test_w3_may_open_for_a_group. The five may_open tests assert an exact tuple.
Must not. In each, the named cause must be the ONLY thing that makes the expected answer differ, so that code which ignored that one rule would fail the test:
- test_w3_must_not_reach_with_a_thing_or_area_as_actor (an actor that is a plain thing, a container or an area, with a target it would otherwise reach)
- test_w3_must_not_let_a_group_reach_as_a_holder (a character who is a member of the group carries the thing, and the group itself is then set unplaced: move the character into the group first, then give them the thing)
- test_w3_must_not_move_a_thing_to_a_group
- test_w3_must_not_create_a_thing_in_a_group (both default create and player_turn=True)
- test_w3_must_not_open_for_an_unknown_id (unknown target, and unknown actor)
- test_w3_must_not_open_for_a_non_actor
- test_w3_must_not_open_for_a_hidden_thing
- test_w3_must_not_open_for_a_far_thing
- test_w3_must_not_open_for_a_missing_thing
- test_w3_must_not_open_for_an_actor_who_is_shut_in
- test_w3_must_not_open_inner_before_outer
- test_w3_must_not_write_when_asked_what_to_open
The six test_w3_must_not_open_for_... tests each assert that the answer `is None`. Where it makes the test stronger, also put the target in a closed container, so that code ignoring the named rule would offer to open it. Refusals of move and create also assert export_state() is unchanged.

TEST-FIRST, two-sided, in this order, with can_reach still unchanged:
1. Add containers_to_open as a stub that returns () always. Write all the tests. Run `... -m pytest -q -p no:cacheprovider -n 0 packages/worldkeeper/tests/test_reach.py --junitxml=RED-allow.xml`. All six test_w3_must_not_open_for_... tests must fail there.
2. Change the stub to return None always. Run again with --junitxml=RED-refuse.xml. All five may_open tests must fail there.
test_w3_may_reach_as_a_group is also expected to fail in both runs. In BOTH runs every failure must be a plain assertion failure: a setup error, TypeError, AttributeError or SchemaError means a test is broken, so fix the test and rerun that stage.
3. Implement. Run test_reach.py and then `... -m pytest -q -p no:cacheprovider -n 0 packages/worldkeeper/tests` and save both outputs to GREEN.txt.
Keep RED-allow.xml, RED-refuse.xml, GREEN.txt and NOTES.md (what you decided, anything unclear, what is not covered) in the worktree root. Leave all changes uncommitted.

After your run, an independent check: confirms no old test changed; reads your two XML files; swaps in stand-ins that allow everything, refuse everything and break one rule at a time (each named test must fail on an assertion against its stand-in); runs its own cases, including random layouts compared with the rules; runs all Worldkeeper tests and about 14 storygame test files; and runs ruff.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round9",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "world-groups-open",
            "task_type": "code-feature",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 1500,
            "check_timeout_s": 400,
            "ownership": ["packages/worldkeeper/src/worldkeeper/model.py", "packages/worldkeeper/tests/test_reach.py"],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/check_reach9.sh",
            "verified": (
                "Groups can act but never hold; World says which closed containers would have to be opened, and in "
                "what order; each of 18 may and must-not tests was seen to fail on its assertion against a stand-in."
            ),
        }
    ],
}

out = Path(__file__).with_name("round9-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
