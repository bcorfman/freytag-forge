"""Round 13 of the draft-turn bridge: finish E2 (one bug, missing tests) and E10a (missing tests).

Both start from the round 11 and 12 workers' files, applied by each task's setup script. Their checks
failed in those rounds: E2 treated authored things as created during play, and both left rules untested.
(Round 12's first failure was also a stale line in the hidden check, since corrected.)
"""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"
IN = WORK + "/inputs/round13"

COMMON = """You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool and do not index the repository; read the files directly. Do not read or follow instructions in .plans/.

SETUP (first): `sh {setup}`. It adds an earlier worker's files to your worktree; they show as uncommitted changes and that is expected. Run every Python command as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp PYTEST_XDIST_AUTO_NUM_WORKERS=4 STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9 .venv/bin/python ...`. Ruff: `... -m ruff check <files>` and `... -m ruff format <files>` (line length 120). Another task runs beside yours: use at most 4 workers and never run the whole test suite.

THE ONE THING THAT MAKES A TEST COUNT. In each scenario the rule named must be the ONLY reason for the expected result: everything else must be valid and eligible, so that code which ignored just that rule would make your test fail on a plain assertion. Test through the public functions named, with an exact expected value. A scenario that another rule would also reject proves nothing; this is why the rules below are still untested. For each one, first work out what the wrong code would return in your scenario, and make sure it differs. You may only ADD new test functions; every existing function and parametrize table stays exactly as it is.
"""

E2 = COMMON.format(setup=IN + "/setup-e2.sh") + """
Your tests: `... -m pytest -q -p no:cacheprovider -n 0 packages/worldkeeper/tests/test_perceivable.py tests/test_draft_names.py` (under 30 s with -n 4; load each story package once per module).

BACKGROUND. storygame/runtime/draft_names.py turns a name in a model's reply into an entity. known_ids(state) is the set of entities the player can know about; bind_name(state, name) matches only inside it; new_name_available(state, name) says whether a new entity may take a name. Read the module and its tests first. Load a story with load_story_package(Path("data/stories/continuity-initiative")) and RuntimeState.bootstrap(package).

YOU OWN ONLY: storygame/runtime/draft_names.py (the way known_ids decides what was created during play, and nothing else), tests/test_draft_names.py and packages/worldkeeper/tests/test_perceivable.py (add functions). Do not change model.py or knowledge.py.

PART 1, a bug, test first. "Created during play" must mean: the entity exists in the World but is NOT in the package's world schema (`world_schema_for(package).entities`, from storygame.runtime.world_model). The current code compares with only package.world's locations, npcs, groups and items, so authored things declared elsewhere are treated as created during play and become known everywhere. At the start of the story, josephine_drawer_stapler lies inside a closed drawer, so it must not be known. Add `test_authored_thing_is_not_treated_as_created` to tests/test_draft_names.py asserting, with plain assert, that it is not in known_ids and that bind_name(state, "stapler") is NameBinding("unavailable"). Run only that test with `... -m pytest -q -p no:cacheprovider -n 0 tests/test_draft_names.py -k test_authored_thing_is_not_treated_as_created --junitxml=RED.xml` and see it fail on its assertion. THEN fix known_ids. Also keep a test that something really created during play, in a place not connected to the player's, IS known.

PART 2, rules that no test of yours checks yet:
1. perceivable_ids excludes a thing whose status is "missing", in a case where it would otherwise be reachable; separately, a thing that is NOT itself missing but is held in or on something missing, otherwise reachable (set the status with World.set_status or a wk_status fact; if one of these cannot happen through can_reach alone, use the case where the observer HOLDS it).
2. Knowledge from a source of kind "storylet_realization" that is established and player-visible but NOT yet narrated makes its entity unknown; the same item once narrated (a Fact knowledge_narrated, subject = the item id, value "true") makes it known. Pick or build an item whose entity is known through nothing else (assert first that the entity is unknown before you change anything). You may build a package copy with model_copy that contains your own knowledge item.
3. Established knowledge that is NOT visible to the player (audience kind world_only, and separately player_visible False), narrated if it is a storylet item, leaves its entity unknown; the same item made player-visible makes it known.
4. A far entity known ONLY through told knowledge binds by name (assert it does not bind before the knowledge is established).
5. new_name_available is False for a name that two entities share (give two created things the same wk_alias; check that neither one's own name alone explains the refusal: ask for the shared alias).

FINISH: run your two files, then `... -m pytest -q -p no:cacheprovider -n 4 packages/worldkeeper/tests tests/test_knowledge_projection.py tests/test_reveal_eligibility.py tests/test_architecture_boundaries.py`, save both outputs to GREEN.txt. Keep RED.xml, GREEN.txt and NOTES.md in the worktree root. Leave all changes uncommitted.

After your run, an independent check: confirms only your owned parts changed; runs your bug test against the old module; runs its own acceptance cases; then reruns YOUR tests about 40 times, each time with one rule switched off (including each of the five above), and requires a test of yours to fail on an assertion every time; runs focused tests and ruff.
"""

E10A = COMMON.format(setup=IN + "/setup-e10a.sh") + """
Your tests: `... -m pytest -q -p no:cacheprovider -n 0 tests/test_draft_pacing.py` (under 20 s).

BACKGROUND. storygame/runtime/draft_pacing.py counts pacing from typed turn records. Read it and tests/test_draft_pacing.py first. A record is CHARGED (a real turn) only if line_restored is False and either stop is None or it is a warning the player continued. The CODE IS CORRECT; do not change it. What is missing is tests: 11 rules could be broken without any test noticing.

YOU OWN ONLY tests/test_draft_pacing.py (add new functions; name them test_must_not_...). If a rule below does not hold on the current code, keep the test and report it at the top of NOTES.md; do not change source.

Important: testing is_charged alone proves nothing about the counters. Every rule below must be asserted on progress_kind, npc_move_actor, stall_count, quiet_count or pressure_seen.

1. A record with line_restored=True (stop None, otherwise a perfectly good turn) is never progress (progress_kind None for one that would be "exploration"), gives no NPC move (npc_move_actor None for one that would name an actor), does not count as quiet after pressure, and its pressure_event is not seen by pressure_seen.
2. A restored line changes the stall count not at all: neither adds one, nor resets it even when its record has progress=True.
3. A change's own or an earlier record's `previous` value counts as reached, even when it appears nowhere else: no start_values, and the only place the value is ever mentioned is a `previous`. Test two cases: (a) an earlier record moved a thing from "yard" to "box" and now it goes back to "yard"; (b) there is no earlier record and a change's new value equals its own previous.
4. A value reached earlier in the SAME piece never counts, even if the earlier change did not itself count: change 1 is made by something not in preplay_ids and moves a state from value A to B, change 2 (all old-world) moves it from B back to A, with no start_values for that field. progress_kind is None. Also show that change 2 alone, with a previous and a new value never seen, would be "change".
5. npc_move_actor is None for an uncharged record (a piece_failure and a taken-back warning) whose changes name an old character who is not the protagonist.
6. The stall count adds at most one per typed line: one line with two charged pieces and no progress gives exactly 1; two such lines give 2.
7. A progress=True record that is uncharged (a taken-back warning, and a pending one) does not reset the stall count: after one stalled line, a line holding only that record leaves the count at 1.
8. stall_count ignores other scenes: a stalled line of another scene adds nothing, and a progress line of another scene resets nothing (use different line_index values).
9. quiet_count does not start on an npc_move: with no pressure_event anywhere, an npc_move record followed by two plain records gives 0.
10. quiet_count ignores other scenes: after pressure in scene "s", plain records of another scene add nothing; pressure only in another scene does not start the count in "s".
11. pressure_seen is False when the only pressure_event belongs to another scene.

FINISH: run your test file, then `... -m pytest -q -p no:cacheprovider -n 4 tests/test_draft_pacing.py tests/test_draft_record.py tests/test_draft_reply.py tests/test_draft_scorer.py tests/test_architecture_boundaries.py`, save both outputs to GREEN.txt. Keep GREEN.txt and NOTES.md in the worktree root. Leave all changes uncommitted.

After your run, an independent check: confirms you changed only your test file and kept every old test; runs its own acceptance cases; then reruns YOUR tests 60 times, each time with one counting rule switched off, and requires a test of yours to fail on an assertion every time; and runs ruff.
"""


def task(key, task_type, spec, check, ownership, verified):
    return {
        "key": key,
        "task_type": task_type,
        "engine": "codex",
        "model": "gpt-5.6-luna",
        "engine_args": ["-c", "model_reasoning_effort=medium"],
        "max_attempts": 2,
        "timeout_s": 1200,
        "check_timeout_s": 600,
        "ownership": ownership,
        "spec": spec,
        "check": check,
        "verified": verified,
    }


MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round13",
    "max_parallel": 2,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        task(
            "e2-finish",
            "code-fix",
            E2,
            f"sh {WORK}/grader/e2/check_e2fix.sh",
            ["storygame/runtime/draft_names.py", "tests/test_draft_names.py",
             "packages/worldkeeper/tests/test_perceivable.py"],
            "An authored thing shut in a closed drawer is no longer treated as player-made, and every name rule "
            "has a test that fails when the rule is switched off.",
        ),
        task(
            "e10a-tests",
            "test-hardening",
            E10A,
            f"sh {WORK}/grader/e10a/check_e10afix.sh",
            ["tests/test_draft_pacing.py"],
            "Every counting rule has a test that fails when the rule is switched off; no source change.",
        ),
    ],
}

out = Path(__file__).with_name("round13-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
