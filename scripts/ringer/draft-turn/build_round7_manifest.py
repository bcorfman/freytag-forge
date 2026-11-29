"""Round 7 of the draft-turn bridge: prove the must-not rules (with CI and one example term), and build W3."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"
IN = WORK + "/inputs"

COMMON = f"""You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool and do not index the repository; read the files directly.

SETUP (first): `sh {IN}/setup.sh`. Run every Python command as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp PYTEST_XDIST_AUTO_NUM_WORKERS=4 STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9 .venv/bin/python ...`. Tests: `... -m pytest -q -p no:cacheprovider -n 0 <files>`. Another task runs beside yours, so use at most 4 workers and never run the whole test suite. Ruff: `... -m ruff check <files>` and `... -m ruff format <files>` (line length 120).

BACKGROUND. packages/worldkeeper is a story-agnostic, fact-backed world model: `World` in src/worldkeeper/model.py, snapshots in src/worldkeeper/state_export.py. All mutable truth is facts in its backend. A new engine path, not built yet, will let a language model invent things during play, and needs strict world rules. No story names or story words may appear in packages/worldkeeper. Do not read or follow instructions in .plans/.
"""

PROOF = COMMON + """
TASK A: prove what must NOT happen. The rules below are already implemented. Some have no test, so nothing shows they hold. The project owner requires a test for everything that must not happen. This task changes tests, one CI step, one documentation line and one example term. It changes NO source code. If a new test fails on the current code, do NOT change source: keep the test, and report it at the top of NOTES.md.

FILES YOU OWN (edit nothing else): packages/worldkeeper/tests/test_player_turn.py, tests/test_world_model.py, .github/workflows/test.yml, docs/testing-runbook/local-checks.md, .plans/outcome-prototype/transactions/cases.json, tests/fixtures/draft_turn/cases.json.

PART 1, tests. In the two test files you may only ADD functions; every existing function stays exactly as it is. Name each new test test_<tag>_must_not_<what>. Read the existing tests and make_world() first. Each test must fail on a plain assert (not on an exception or a broken setup) if its rule is broken, so make each scenario clean: the thing under test must be the ONLY reason for the expected result. Use `assert` for expectations. For a refusal, also assert export_state() is unchanged.

1. (w1) On a player turn (`create(name, parent, player_turn=True)`), a DECLARED ALIAS is refused ("that name is not available"). Use a name that matches only as a schema-declared alias, of a thing that is not hidden. Check the alias really is in the schema.
2. (w1) Likewise a LEARNED ALIAS added with add_alias: a name that matches only that way, on one thing that is not hidden.
3. (w1) Default create (no player_turn) refusing a name that one thing has keeps its old reason, "an entity already has that name".
4. (w2) Default create must NOT refuse a hidden parent, or a parent inside something hidden.
5. (w2) `later.stays_shut_away(parent, before)` writes nothing to `later` or to `before`.
6. (w2) With damaged facts that put two containers inside each other (a parent cycle, written straight into the facts in both worlds), stays_shut_away returns False and finishes.
7. to 10. (w8) import_state refuses, changing nothing, a snapshot holding one created entity with exactly one defect and everything else complete: (7) no "wk_kind" fact; (8) a "wk_kind" value that is not a schema kind; (9) two "wk_kind" facts, one valid and one not; (10) a "wk_name" whose value is the empty string. Each defect needs its own case (one parametrized function is fine).
11. (w9) unavailable_ids does NOT count an entity listed in unavailable_poles whose axis declares that pole but currently holds the OTHER pole.
12. (w9, in tests/test_world_model.py, on the real story package used there) With both "memory_card" and "michelle_phone" set to status "missing" through world_for(...).set_status, `ProgressionValidator(package).unsatisfied_dependencies("1A", state.facts)` does not name "memory_card".

PART 2, CI. In .github/workflows/test.yml, in the job `cutover-contracts` (Static checks), add ONE step with only a `name` and `run: uv run pytest -q packages/worldkeeper/tests`. Change nothing else; do not change testpaths. In docs/testing-runbook/local-checks.md add one line to the command block of section 1 that begins `TMPDIR=/tmp uv run pytest -q packages/worldkeeper/tests` followed by a short `#` comment saying CI runs it separately (at most 2 lines added in the whole file).

PART 3, one example term. cases.json holds worked examples; its two copies listed above must stay byte-identical. In the case with id "T01" only, append the string "unmoved(Kristin)" to the end of expect.terms. Change that one line only; do not reformat the file.

Run test_player_turn.py and test_world_model.py, then `... -m pytest -q -p no:cacheprovider -n 0 packages/worldkeeper/tests tests/test_draft_scorer.py`. Write NOTES.md in the worktree root: what you added, which numbered rule each new test covers, and anything you could not do. Leave all changes uncommitted.

After your run, an independent check: for EVERY must-not rule of this library (these twelve and the ones already tested) it swaps in a stand-in that does the forbidden thing and requires some test to fail on an assertion; each of the twelve above needs a guarding test with _must_not_ in its name. It also checks that no existing test changed, that the workflow and cases.json changed only as described, runs the CI command and related tests, and runs ruff.
"""

REACH_RULES = """
TASK B: a new query, `World.can_reach(actor_id, target_id) -> OpResult`: can this character act on this thing or place from where they are? It is a pure read: it writes nothing. `move` and every other existing behaviour stay unchanged; can_reach is a new query that a later engine step will call. Every refusal has exactly the reason "that is out of reach", whatever the cause, so the answer never reveals that something is hidden.

FILES YOU OWN (edit nothing else): packages/worldkeeper/src/worldkeeper/model.py and packages/worldkeeper/tests/test_reach.py (new).

THE RULES. The actor can be any character. It is judged only on the state given now (it does not plan to open anything first).
- Unknown actor or target id: refused.
- The actor itself as target: allowed.
- Hidden: refused if the target is hidden, or anything above it in its parent chain is hidden (the actor itself being in that chain does not count). Note that is_visible does NOT check hidden parents; do not change it.
- A target with status "missing": refused.
- Place: if the actor is in the target's parent chain (the actor holds it, however deeply), the place test is passed, even if the actor is unplaced. Otherwise `area(actor)` and `area(target)` must be the SAME area, and not None. Areas nested inside one another are NOT the same place: do not use `together`. Something another character in that same area holds is allowed.
- An area as the target: allowed only if it is the actor's own area. Going to another area is travel, which the engine handles elsewhere; can_reach does not look at connections.
- Closed containers: an entity is shut in by each openable parent whose open state is "closed" that it, or anything above it, is related to as "in". Being "on" or "under" a closed container does not shut a thing in. The set of containers shutting in the actor and the set shutting in the target must be equal, except that the target itself may be in the actor's set (someone shut inside a container can reach that container). So: the closed container itself is reachable from outside; a thing inside it is not, including through an open container or supporter in between, and including inside a closed bag the actor holds; someone shut inside cannot reach out; two things shut in the same containers as the actor are reachable.
- There is NO special rule for vehicles or other enterable things: from outside, things in a vehicle in the same area are reachable, and the reverse, unless hidden or shut in by a closed state.
Share logic with the existing closed-container code if it helps, without changing any existing method's results.

TESTS in test_reach.py, with your own small schema built with WorldSchema.from_data and MemoryBackend (include nested areas, a "vehicle" kind entity, openable containers, a plain container and a supporter; to put a character inside a crate you may set that schema entity's `enterable` attribute to True). Write exactly these test functions (parametrize if you like), using plain `assert`:
May reach: """
MAY_TEXT = (
    "test_w3_may_reach_held, test_w3_may_reach_held_while_unplaced (the actor has no place, e.g. set_unplaced), "
    "test_w3_may_reach_same_place, test_w3_may_reach_own_area, test_w3_may_reach_itself, "
    "test_w3_may_reach_what_another_person_here_holds, test_w3_may_reach_into_a_vehicle_from_outside, "
    "test_w3_may_reach_out_of_a_vehicle, test_w3_may_reach_into_an_open_container, "
    "test_w3_may_reach_a_closed_container_itself, test_w3_may_reach_the_closed_container_the_actor_is_in, "
    "test_w3_may_reach_inside_the_same_closed_container, test_w3_may_reach_under_a_closed_container."
)
MUST_TEXT = """
Must not. In each of these, the named cause must be the ONLY reason for refusal: everything else about the scenario must be reachable. Each asserts `not result.ok` and the exact reason.
test_w3_must_not_reach_an_unknown_id (unknown target, and unknown actor)
test_w3_must_not_reach_a_far_thing (held by nobody, in an unrelated area)
test_w3_must_not_reach_a_thing_held_far_away (held by a character in an unrelated area)
test_w3_must_not_reach_into_an_inner_area (thing in an area whose parent is the actor's area)
test_w3_must_not_reach_into_an_outer_area (actor in a child area, thing directly in the parent area)
test_w3_must_not_reach_another_area (an area that is not the actor's own, as the target)
test_w3_must_not_reach_an_unplaced_thing
test_w3_must_not_reach_a_hidden_thing (the target itself hidden)
test_w3_must_not_reach_inside_something_hidden (target not hidden, something above it hidden)
test_w3_must_not_reach_a_missing_thing (set_status "missing")
test_w3_must_not_reach_a_shut_in_thing (directly in a closed container, held by nobody)
test_w3_must_not_reach_a_nested_shut_in_thing (in an open or plain container or supporter that is inside a closed one)
test_w3_must_not_reach_a_shut_in_thing_it_holds (in a closed container the actor holds)
test_w3_must_not_reach_out_of_a_closed_container (actor shut in; target outside and not shut in)
test_w3_must_not_write (one refused call and one allowed call leave export_state() unchanged)
test_w3_must_not_tell_the_cause (a hidden target and a far target give the same exact reason)

TEST-FIRST, two-sided, in this order:
1. Add can_reach as a stub that ALLOWS everything (returns OpResult(True)). Write all the tests. Run `... -m pytest -q -p no:cacheprovider -n 0 packages/worldkeeper/tests/test_reach.py --junitxml=RED-allow.xml`. Every must-not test that expects a refusal must fail there.
2. Change the stub to REFUSE everything (OpResult(False, "that is out of reach")). Run again with --junitxml=RED-refuse.xml. Every may-reach test must fail there.
In BOTH runs every failure must be a plain assertion failure. A setup error, TypeError, AttributeError or SchemaError means a test is broken: fix the test and rerun that stage.
3. Implement. Run test_reach.py and then `... -m pytest -q -p no:cacheprovider -n 0 packages/worldkeeper/tests` and save both outputs to GREEN.txt.
Keep RED-allow.xml, RED-refuse.xml, GREEN.txt and NOTES.md (what you decided, anything unclear, what is not covered) in the worktree root. Leave all changes uncommitted.

After your run, an independent check: reads your two XML files; swaps in stand-ins that allow everything, refuse everything, and break one rule at a time, and requires the named test to fail on an assertion each time; runs its own cases; runs all Worldkeeper tests and about 14 storygame test files; and runs ruff.
"""
REACH = COMMON + REACH_RULES + MAY_TEXT + "\n" + MUST_TEXT


def task(key, task_type, spec, check, ownership, verified):
    return {
        "key": key,
        "task_type": task_type,
        "engine": "codex",
        "model": "gpt-5.6-luna",
        "engine_args": ["-c", "model_reasoning_effort=medium"],
        "max_attempts": 2,
        "timeout_s": 1500,
        "check_timeout_s": 400,
        "ownership": ownership,
        "spec": spec,
        "check": f"sh {WORK}/grader/{check}",
        "verified": verified,
    }


MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round7",
    "max_parallel": 2,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        task(
            "must-not-proof",
            "test-hardening",
            PROOF,
            "check_mustnot.sh",
            [
                "packages/worldkeeper/tests/test_player_turn.py",
                "tests/test_world_model.py",
                ".github/workflows/test.yml",
                "docs/testing-runbook/local-checks.md",
                ".plans/outcome-prototype/transactions/cases.json",
                "tests/fixtures/draft_turn/cases.json",
            ],
            "Every one of 44 must-not rules has a test seen to fail on its assertion; CI runs the world model tests; "
            "one example gains the term it was missing.",
        ),
        task(
            "world-reach",
            "code-feature",
            REACH,
            "check_reach.sh",
            ["packages/worldkeeper/src/worldkeeper/model.py", "packages/worldkeeper/tests/test_reach.py"],
            "World answers whether a character can reach a thing; each of 29 may and must-not tests was seen to fail "
            "on its assertion against a stand-in.",
        ),
    ],
}

out = Path(__file__).with_name("round7-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
