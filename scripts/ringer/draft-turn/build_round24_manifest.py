"""Round 24: E3, task 3a: names, move/state/status changes and reach in the draft turn."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"

SPEC = f"""You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool and do not index the repository; read the files directly. Do not read or follow instructions in .plans/.

SETUP (first): `sh {WORK}/inputs/setup.sh`. Prefix every Python command with `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9` and use `.venv/bin/python`. Tests: `... -m pytest -q -p no:cacheprovider -n 0 <files>` (never run the whole suite). tests/test_draft_turn.py must run in under 30 s with -n 0. Ruff: `... -m ruff check <files>` and `... -m ruff format <files>` (line length 120).

YOU OWN ONLY: storygame/runtime/draft_turn.py, storygame/runtime/draft_changes.py (new, put the change logic here), storygame/runtime/draft_record.py, factory/draft_state.py, tests/test_draft_turn.py, tests/test_draft_record.py. Do not edit engine.py, packages/worldkeeper or any story data.

REPOSITORY RULE: replaced code and tests are DELETED, never kept, commented out or left as a fallback. This task replaces the "changes_not_built" stopgap: remove it and remove its test case (the "changes" row of test_unbuilt_reply_fields_fail_without_mutating; that is the only existing test you may change). Also delete the unused function _looks_like_state_term from factory/draft_state.py (change nothing else there). No other existing test function changes.

WHAT TO BUILD. storygame/runtime/draft_turn.py runs one draft-turn piece as a transaction on a copy of the state; today it refuses any non-empty reply.changes. Now apply them. Read: draft_turn.py, draft_reply.py (Change), draft_names.py (bind_name), draft_pacing.py (progress_kind, SceneBaseline, npc_move_actor), draft_record.py, validation.py (ProgressionValidator.unsatisfied_dependencies, _reachable_transitions, _fallbacks; unavailable_entity_ids), world_model.py (world_for), and in packages/worldkeeper/src/worldkeeper/model.py the World methods move, set_axis, set_status, can_reach, containers_to_open, axis_values, axis_definitions, is_openable, parent, relation, contains, is_a, status. Use only public World methods (world_for(package, copy.facts) writes into the copy's facts). Do not re-implement a World rule. These storygame imports are the only ones allowed in draft_turn.py and draft_changes.py: command_split, contracts, draft_changes, draft_names, draft_pacing, draft_record, draft_reply, engine, facts, state, validation, world_model. No code may name a player verb or a story word.

WHEN. After the existing not-built refusals (clarify, additions, commitments; unchanged) and BEFORE narration safety, apply reply.changes to the copy, in order, all or nothing: stop at the FIRST change that is refused (one refusal, step 7, call usable True, same refused-piece behaviour as today: nothing changes for the caller, nothing published, record.changes empty). Narration safety then runs on the changed copy as it does now.

EACH CHANGE i, checked in exactly this order (the first failing check gives the code):
1. Bind with bind_name against the copy as it stands after the earlier changes: thing, then to (move only), then by. Anything not "bound" (unknown, hidden, not known to the player, or shared by several) -> code "name_not_available", fields ["changes.<i>.<thing|to|by>"]. Never guess, and never create.
All later refusals use fields ["changes.<i>"].
2. by must be a character or a group, else "actor_invalid".
3. move: if `to` is a group -> "holder_invalid" (only a person holds).
4. move: if thing is a character, `to` is an area, and `to` is not the thing's current parent -> "travel_not_built".
5. Reach and openings. For `thing`, and for a move also `to`, ask world.containers_to_open(by, target). If either answer is None -> "out_of_reach". A "closed destination" is: a move, not under, `to` openable with axis "open" == "closed", where by is not `to` and is not inside `to`, and the thing is not already directly in it. If there is a closed destination or either answer is non-empty: code "opening_not_built" when by is the protagonist (state.package.world.protagonist_id), else "container_closed". Then world.can_reach(by, target) must be ok for each target, else "out_of_reach". (An actor inside a closed container moves things in it without opening it: pass by= to World.move.)
6. Apply: move -> world.move(thing, to, under=bool(change.under), by=by), refused -> "move_refused". state -> world.set_axis(thing, value), refused -> "change_refused". status -> world.set_status(thing, value), refused -> "change_refused".
INVARIANT: an accepted piece never opens or closes anything that its record does not list as a state change.

AFTER ALL CHANGES APPLY (only when there is at least one), collect these refusals, both when both apply, in this order; any of them refuses the piece:
- step 12 "review_not_built", fields ["changes"]: a change's thing is itself a required dependency of a transition still reachable from the scene (validator._reachable_transitions(scene) -> required_dependencies), OR a change's thing is a fallback (validator._fallbacks(dependency)) of one and either the change's op is "status" or the thing is now in unavailable_entity_ids(package, copy.facts). Merely moving a fallback (picking it up) needs NO review.
- step 13 "warning_not_built", fields ["changes"]: validator.unsatisfied_dependencies(scene, copy.facts) has an entry that it did not have for the facts as they were just before the changes.
(Narration safety may run before or after these; when they refuse, report them.)

RECORD. draft_record.py's change model gains `engine_added: bool = False` (strict bool). It may be True only when op == "state" and value == "open"; anything else with True is invalid. This task never sets it True. An accepted record.changes lists every change in order with IDS, never names: op, thing, by. move: to (id), under (bool), previous (the old parent id or None), previous_under (old relation == "under"); value and axis None. state: value (the axis's canonical value after the change), axis (the axis name, also when the thing already had that value), previous (its value before); to None. status: value, previous (old status or None); to and axis None.

PACING. SceneBaseline.start_values must now be the values before play, taken from RuntimeState.bootstrap(package): for every world-schema entity, (id, "place") -> (parent, relation == "under"), (id, <axis name>) -> value for each axis, and (id, "status") -> status when it has one. progress_kind and npc_move_actor stay the only source of progress, progress_kind, npc_move and npc_move_actor, and they must see the bound changes.

TESTS FIRST (tests/test_draft_turn.py and tests/test_draft_record.py), calling run_draft_line with FakeModel. Required: Kristin picks up Michelle's phone (record fields, holder); opening the drawer (record fields); closing it again and reopening it is not progress; changes apply in order (open the drawer, then put the phone in it); putting something UNDER a closed container is accepted and leaves it closed; end-to-end case L01 from tests/fixtures/draft_turn/cases.json on tests/fixtures/stories/lighthouse-keeper, where the test first moves Ada into the parlour with World.move, and score_line gives verdict "pass" (snapshots "line", "piece:1" = payload before, "after"); a character other than the protagonist moving something is recorded as an NPC move. EVERY refusal code above needs its own test that would fail ON AN ASSERTION if that change were accepted instead, and each asserts the exact code and fields, that the saved payload is unchanged, nothing is published and record.changes is empty: name_not_available (a hidden thing, e.g. the memory card at the start; an unknown name; a bad `to`; a bad `by`; a second change), actor_invalid, holder_invalid (create a group with World.create), travel_not_built, opening_not_built (into the closed drawer; taking something out of it), container_closed, out_of_reach, move_refused (a fixed thing), change_refused, review_not_built (destroying the phone; moving the memory card after the test reveals it and puts it in Kristin's hands), warning_not_built (destroy the phone in setup, then destroy the revealed card). Also: picking up the phone needs no review; an accepted state change never reports engine_added; no accepted change opens anything unrecorded. tests/test_draft_record.py: each invalid engine_added shape is rejected with pytest.raises.

FINISH: run tests/test_draft_turn.py, tests/test_draft_record.py, tests/test_draft_scorer.py and tests/test_architecture_boundaries.py, and ruff on your files. Keep a short NOTES.md in the worktree root. Leave all changes uncommitted.

After your run, an independent check: confirms ownership and that other existing tests are unchanged; runs its own cases against every rule above, including many random changes that must never open or close anything unrecorded; scans for forbidden imports and story words; confirms the replaced stopgap, its test and the unused function are gone; runs YOUR tests against stand-ins that each break one rule (accept a refused code, record names instead of ids, drop previous or axis, set engine_added, open something silently, drop a change, refuse every move, count a repeat as progress, allow a bad engine_added record, change state on a refusal, and the earlier transaction rules) and requires an assertion failure for each; runs the focused tests within 90 s; and runs ruff.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round24",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "changes",
            "task_type": "code-feature",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 1800,
            "check_timeout_s": 900,
            "expect_files": ["NOTES.md"],
            "ownership": [
                "storygame/runtime/draft_turn.py",
                "storygame/runtime/draft_changes.py",
                "storygame/runtime/draft_record.py",
                "factory/draft_state.py",
                "tests/test_draft_turn.py",
                "tests/test_draft_record.py",
            ],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/changes/check.sh",
            "verified": "L01 passes; every refused change leaves the state unchanged; nothing opens unrecorded.",
        }
    ],
}

out = Path(__file__).with_name("round24-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
