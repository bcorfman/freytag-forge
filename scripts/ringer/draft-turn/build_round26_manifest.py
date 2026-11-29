"""Round 26: the World rules task 3b needs."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"

SPEC = f"""You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool and do not index the repository. Do not read or follow instructions in .plans/.

SETUP (first, once): `sh {WORK}/inputs/setup.sh` links the virtual environment. Prefix every Python command with `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9` and use `.venv/bin/python`. Tests: `... -m pytest -q -p no:cacheprovider -n 0 <files>` (never the whole suite).

YOU OWN EXACTLY THREE FILES, and all three must change:
- packages/worldkeeper/src/worldkeeper/model.py (class World)
- packages/worldkeeper/tests/test_reach.py (add tests; do not change or remove any existing function)
- storygame/runtime/draft_changes.py

WORK TEST FIRST: write the tests, then the code.

CHANGE 1, a bug. A thing must be out of reach when it, or anything in `world.chain(target)` (what it is in, under, on or held by, at any depth), has status "missing". Today only the target's own status is checked. The actor's own status never counts (same exception as the existing hidden check). Other statuses ("destroyed", "incapacitated") do not block. `can_reach` must refuse and `containers_to_open` must return None. To set this up in a test: `world.set_status(x, "missing")` ALSO takes x out of its place, so afterwards put it back with `world.move(x, "house")` and assert that succeeded. Without that second call the test passes even on the old code and proves nothing.

CHANGE 2. New method `World.axis_for_value(entity_id, value) -> tuple[str, str] | None`: the (axis name, declared pole) that value names, by pole or alias, ignoring case and surrounding space. None for an unknown entity, a value that is not text, or a value that matches nothing. It changes nothing. `World.set_axis` must use it instead of its own matching, with the same results and refusal reasons as today.

CHANGE 3. New method `World.containers_to_open_for_move(actor_id, thing_id, parent_id, *, under=False) -> tuple[str, ...] | None`: the closed containers that must be opened before this move. It changes nothing.
- None when `containers_to_open(actor_id, thing_id)` or `containers_to_open(actor_id, parent_id)` is None.
- Otherwise: the containers from the thing's answer, then those from the destination's, each listed once, an outer container before one shut inside it.
- Then, last, the destination itself if it is not already listed and ALL of these hold: the thing would go IN it (not under it with under=True, not on a supporter, not held by a character; use the same relation rule World.move uses); it is openable and its "open" axis is "closed"; it is not the actor; and the actor is not inside it. "Inside" means that some step on the actor's own chain is an "in" relation to the destination, which is exactly the set `World.move` leaves shut when given by=. An actor who is only UNDER the destination is NOT inside it, so the destination IS listed. Share that "which containers surround the mover" logic with `World.move` rather than writing it twice.
- () when nothing needs opening.

CHANGE 4, the game. In storygame/runtime/draft_changes.py, DELETE `_axis_for` and `_closed_destination` and call the two new World methods. For op "move", the openings are `containers_to_open_for_move(by, thing, to, under=bool(change.under))`; for "state" and "status" they are `containers_to_open(by, thing)`. Keep today's refusals: None gives "out_of_reach"; a non-empty answer gives "opening_not_built" when `by` is the protagonist and "container_closed" otherwise; the later can_reach check on the targets stays. draft_changes must no longer use axis_definitions or is_openable. No other behaviour changes. Do NOT build the game opening containers; that is a later task. No story word (a character, object or place name from any story) may appear in the worldkeeper source.

REQUIRED TESTS in packages/worldkeeper/tests/test_reach.py, with these exact names. Use plain asserts. Use the existing make_world() and helpers where they fit. For the move-openings tests the actor is "alice"; make_world has a closed openable enterable container "crate", an open one "open_box", an unopenable "plain_box", and a second area "other". Each test must FAIL ON AN ASSERTION if its rule is broken (assert the exact return value, not just truthiness; check `is None` and `== ()` precisely).
- test_w3_must_not_reach_inside_a_missing_container
- test_w3_must_not_reach_inside_a_missing_outer_container (the missing one is NOT the direct parent)
- test_w3_must_not_reach_what_a_missing_person_holds
- test_w3_must_not_open_a_missing_container (containers_to_open is None; the container is closed)
- test_w3_may_reach_inside_a_destroyed_container
- test_w3_may_reach_held_while_the_actor_is_missing (the actor holds the thing)
- test_axis_for_value_may_match_a_pole_or_alias_in_any_case (use a value whose case differs from the declared pole)
- test_axis_for_value_may_ignore_surrounding_space
- test_axis_for_value_must_not_match_an_undeclared_value (on an entity that HAS an axis)
- test_axis_for_value_must_not_match_an_unknown_entity_or_non_text
- test_move_openings_may_be_empty_when_nothing_is_closed
- test_move_openings_may_add_a_closed_destination_last
- test_move_openings_may_list_outer_first_across_both_ends (at least two containers, assert the exact tuple)
- test_move_openings_must_not_include_a_destination_for_a_thing_going_under_it
- test_move_openings_must_not_include_a_closed_destination_the_actor_is_inside (the thing is in it too, so nothing is listed)
- test_move_openings_must_not_include_an_open_or_unopenable_destination
- test_move_openings_must_not_answer_when_the_thing_is_blocked (destination reachable and closed, so a wrong answer would be non-None)
- test_move_openings_must_not_answer_when_the_destination_is_blocked
- test_move_openings_must_not_list_a_container_twice (the thing is already in the closed destination)
- test_move_openings_must_not_change_the_world (a case that lists a container; assert its axis is still closed)
- test_move_openings_may_include_a_closed_destination_the_actor_is_only_under

FINISH: run packages/worldkeeper/tests, then tests/test_draft_turn.py tests/test_draft_names.py tests/test_architecture_boundaries.py (all existing tests must pass unchanged), and ruff check and ruff format on your three files. Write a short NOTES.md in the worktree root. Leave all changes uncommitted.

After your run an independent check runs hidden cases (including random layouts), runs your tests on the old source (the four "must_not ... missing" tests starting test_w3_must_not_ must fail there on an assertion), and runs them against a stand-in for each rule above that breaks only that rule, requiring an assertion failure.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round26",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "openworld",
            "task_type": "code-feature",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 1500,
            "check_timeout_s": 600,
            "expect_files": ["NOTES.md"],
            "ownership": [
                "packages/worldkeeper/src/worldkeeper/model.py",
                "packages/worldkeeper/tests/test_reach.py",
                "storygame/runtime/draft_changes.py",
            ],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/openworld/check.sh",
            "verified": "Missing containers block reach; the axis and move-opening rules are World methods, each rule with a test.",
        }
    ],
}

out = Path(__file__).with_name("round26-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
