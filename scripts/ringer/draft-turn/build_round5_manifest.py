"""Round 5 of the draft-turn bridge: the World rungs W1, W2, W4, W9 and the part of W8 that W4 needs."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"
IN = WORK + "/inputs"

SPEC = f"""You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory.

SETUP (first): `sh {IN}/setup.sh`. Run every Python command as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9 .venv/bin/python ...`. Tests: `... -m pytest -q -p no:cacheprovider -n 0 <files>`. Ruff: `... -m ruff check <files>` and `... -m ruff format <files>` (line length 120). Do not run the whole test suite.

BACKGROUND. packages/worldkeeper is a story-agnostic, fact-backed world model: `World` in src/worldkeeper/model.py, snapshots in src/worldkeeper/state_export.py. All mutable truth is facts in its backend. A new engine path, not built yet, will let a language model invent things during play. It needs a few world rules. Today's game uses this same library and must behave exactly as before. Do not read or follow instructions in .plans/ beyond this brief.

FILES YOU OWN (edit nothing else): packages/worldkeeper/src/worldkeeper/model.py, packages/worldkeeper/src/worldkeeper/state_export.py, packages/worldkeeper/tests/test_player_turn.py (new), storygame/runtime/validation.py, tests/test_world_model.py (you may ADD functions only; every function and class already there must stay exactly as it is).

THE RULES. Test names start with the rule's tag: test_w1_..., test_w2_..., test_w4_..., test_w8_..., test_w9_....

The new signature is `World.create(name, parent=None, *, kind="thing", under=False, owner=None, fixed=False, player_turn=False)`. With both new arguments left False, create behaves exactly as today, including accepting a name that two existing things share and a parent that is hidden. Every refusal anywhere below writes no fact: `export_state()` is equal before and after, and your refusal tests assert that.

W1, names, only when player_turn=True. Refuse a name that matches ANY existing entity in any form `resolve` matches: declared name, alias, learned alias, owner form ("Pat's key"), area floor forms, character hand forms, with the same normalisation. This includes hidden entities, and a name that two or more entities share (today `resolve` returns None for those, so create accepts it). The reason is exactly "that name is not available" for every such clash, so it never tells what the clash is. A custom resolver passed to World must not be consulted for this check. Share the matching code with `resolve` rather than copying it; `resolve`'s own behaviour must not change.

W2, concealed places.
(a) In create with player_turn=True: refuse a parent that is hidden, or that is anywhere inside something hidden (its parent chain), whether under is True or False. The reason is exactly "that place is not available". A parent that is merely a closed container is NOT refused by create.
(b) A new query `World.stays_shut_away(parent_id, before, *, under=False) -> bool`. `self` is the world after a turn's changes and `before` is a World with the same schema and its own backend holding the state before them. It answers: would a new thing placed at parent_id (the relation is derived the same way create derives it, honouring under) be shut away both in `before` and in `self`? "Shut away" means that this new placement, or any link above it, is an "in" relation to an openable parent whose open state is "closed". Being under or on something does not shut a thing in, but a chain that goes higher may still pass through a closed container. It is True if the place is shut away in both states, even if by a different container in each. Return False if parent_id does not exist in `before` (such a parent is itself new and is judged by its own parent). It writes nothing. It is not called by create. Cases to test: closed before and after (True); closed then opened (False); open then closed (False); open both (False); under a closed container (False); inside an open container or on a supporter that is itself inside a closed container (True); the intermediate thing moved out of the closed container (False); a new parent (False).

W4, fixed inventions. create with fixed=True stores a lasting fixed mark with the existing "wk_fixed" fact, which World already reads for created entities. `move` then refuses it ("fixed things cannot move"), also after an export and import. Without fixed=True a created thing is movable. fixed works with or without player_turn. The world only stores and enforces the mark.

W8 (only this part), snapshots with created entities. Today `import_state` refuses an export that holds a created entity ("unknown world subject: ..."), because it accepts only schema IDs. Accept a subject that the schema does not declare ONLY if the same snapshot holds for it a "wk_kind" fact and a "wk_name" fact, every one of its "wk_kind" values is a kind in the schema, and a "wk_name" value is a non-empty string. Otherwise refuse with the same reason as today, changing nothing. A test must export after W4 and import into a fresh World with an empty backend, giving an identical export, the same name, place and fixed mark. Entry snapshots in today's game use import_state; do not change what it does with declared subjects.

W9, one unavailability query. A new `World.unavailable_ids(unavailable_poles=None) -> frozenset[str]`. unavailable_poles maps an entity ID to the pole that makes it unavailable. The result is the union of: (1) the subject of every backend fact whose predicate is "destroyed" or "incapacitated" (these are not wk_ facts, so use the backend directly; any subject counts, as today); (2) every entity whose World status (`set_status`) is "destroyed" or "incapacitated"; (3) every entity in unavailable_poles that has an axis which declares that pole and currently holds it. Status "missing" is NOT counted. It writes nothing. Then make `unavailable_entity_ids` in storygame/runtime/validation.py use this query (via `world_for`), passing the poles from the package's npcs and items; it still returns a set. In tests/test_world_model.py add a test_w9_ test on the real story package data/stories/continuity-initiative: bootstrap a RuntimeState, use `world_for(...).set_status(..., "destroyed")`. With only "memory_card" destroyed, `ProgressionValidator(package).unsatisfied_dependencies("1A", state.facts)` does not name it (it has a fallback, "josephine_phone"); with both destroyed it names "memory_card". Today it names nothing. Reading that story package in this test is fine; never edit it.

No story names or story words may appear in packages/worldkeeper. In test_player_turn.py build your own small schema with `WorldSchema.from_data` and `MemoryBackend` (read the existing tests there for the shape).

Do NOT change is_visible, move, resolve results, takeable_items or any other existing behaviour, even if you think it is wrong; report such things in NOTES.md.

TEST-FIRST, in this order:
1. Add only stubs: the two new create arguments that do nothing, stays_shut_away returning False, unavailable_ids returning an empty frozenset. Do not change validation.py yet.
2. Write the tests. Run both test files against the stubs and save the FULL pytest output to RED.txt in the worktree root. The failures must be assertion failures (no TypeError about an unexpected argument, no AttributeError, no import or collection error), and RED.txt's "FAILED" summary lines must include at least one test for each of test_w1_, test_w2_, test_w4_, test_w8_ and test_w9_ (for W8 the round trip of a created entity fails on the stubs).
3. Implement. Run the same tests again and save the full output to GREEN.txt. Then run `... -m pytest -q -p no:cacheprovider -n 0 packages/worldkeeper/tests` and append that output to GREEN.txt.
Also write NOTES.md (worktree root): what changed, anything unclear here that you had to decide, existing behaviour you noticed that looks wrong, and what is not covered. Leave all changes uncommitted.

Your two test files run in under 30 seconds. After your run, an independent check: runs your tests against the committed code (both files must fail), runs its own cases for every rule above, plants faults in create, stays_shut_away, import_state and unavailable_ids that your tests in test_player_turn.py must each catch (each concealed-place direction, each of the three unavailability sources, the missing exclusion, the default behaviour of create, and incomplete snapshots), checks that your story test catches a dependency check that ignores status, runs all Worldkeeper tests and about 20 storygame test files unchanged, and runs ruff.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round5",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "world-rungs",
            "task_type": "code-feature",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 1800,
            "check_timeout_s": 400,
            "ownership": [
                "packages/worldkeeper/src/worldkeeper/model.py",
                "packages/worldkeeper/src/worldkeeper/state_export.py",
                "packages/worldkeeper/tests/test_player_turn.py",
                "storygame/runtime/validation.py",
                "tests/test_world_model.py",
            ],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/check_world.sh",
            "verified": (
                "World refuses taken names and concealed places on player turns, keeps created things fixed across "
                "a snapshot, and counts destroyed things; the tests catch 12 planted faults and 20 existing "
                "storygame test files and all Worldkeeper tests pass."
            ),
        }
    ],
}

out = Path(__file__).with_name("round5-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
