"""Round 25: the tests round 24 did not write, on round 24's unchanged source."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"

SPEC = f"""You are a Python 3.12 test engineer. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool and do not index the repository. Do not read or follow instructions in .plans/.

SETUP (first, exactly once; running it again overwrites your work): `sh {WORK}/inputs/changes_base/setup.sh`. It links the virtual environment and copies in finished source code. Prefix every Python command with `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9` and use `.venv/bin/python`. Tests: `... -m pytest -q -p no:cacheprovider -n 0 <files>` (never the whole suite). tests/test_draft_turn.py must run in under 30 s with -n 0.

YOUR WHOLE JOB IS TO ADD TESTS to tests/test_draft_turn.py. The previous worker wrote the code but added NO tests there, so it was rejected. Do not edit any source file: storygame/, factory/ and packages/ must stay exactly as setup left them. Do not change existing test functions. Finishing without new test functions in tests/test_draft_turn.py is a failure.

THE CODE UNDER TEST: run_draft_line applies reply.changes (storygame/runtime/draft_changes.py). A refused change gives stop "piece_failure", one refusal with a code, step and fields; the caller's saved state (RuntimeStateSqliteStore._payload) is unchanged, published is "" and record.changes is []. Steps: 7 for name_not_available (fields ["changes.<i>.<thing|to|by>"]), actor_invalid, holder_invalid, travel_not_built, opening_not_built, container_closed, out_of_reach, move_refused, change_refused (fields ["changes.<i>"]); 12 for review_not_built and 13 for warning_not_built (fields ["changes"]). Accepted record.changes hold entity IDs, never names, plus previous, axis, previous_under, and engine_added False.

TESTS FIRST (tests/test_draft_turn.py and tests/test_draft_record.py), calling run_draft_line with FakeModel. Required: Kristin picks up Michelle's phone (record fields, holder); opening the drawer (record fields); closing it again and reopening it is not progress; changes apply in order (open the drawer, then put the phone in it); putting something UNDER a closed container is accepted and leaves it closed; end-to-end case L01 from tests/fixtures/draft_turn/cases.json on tests/fixtures/stories/lighthouse-keeper, where the test first moves Ada into the parlour with World.move, and score_line gives verdict "pass" (snapshots "line", "piece:1" = payload before, "after"); a character other than the protagonist moving something is recorded as an NPC move. EVERY refusal code above needs its own test that would fail ON AN ASSERTION if that change were accepted instead, and each asserts the exact code and fields, that the saved payload is unchanged, nothing is published and record.changes is empty: name_not_available (a hidden thing, e.g. the memory card at the start; an unknown name; a bad `to`; a bad `by`; a second change), actor_invalid, holder_invalid (create a group with World.create), travel_not_built, opening_not_built (into the closed drawer; taking something out of it), container_closed, out_of_reach, move_refused (a fixed thing), change_refused, review_not_built (destroying the phone; moving the memory card after the test reveals it and puts it in Kristin's hands), warning_not_built (destroy the phone in setup, then destroy the revealed card). Also: picking up the phone needs no review; an accepted state change never reports engine_added; no accepted change opens anything unrecorded. tests/test_draft_record.py: each invalid engine_added shape is rejected with pytest.raises.

Write one test helper that, given a setup function and a list of changes, asserts the whole refused-piece behaviour including the exact code, step and fields, and one that asserts an accepted piece. For accepted changes assert EVERY field of each change record, the resulting World state (holder, parent, axis_values, status), and the record's progress and progress_kind. Compare every openable's axis values before and after against the recorded state changes. Use plain asserts and assert lengths before indexing, so that a broken engine fails on an assertion, not IndexError or TypeError.

FINISH: run tests/test_draft_turn.py, tests/test_draft_record.py, tests/test_draft_scorer.py, tests/test_architecture_boundaries.py, and ruff check and ruff format on tests/test_draft_turn.py. Write a short NOTES.md in the worktree root that lists each refusal code and the test that covers it. Leave all changes uncommitted.

After your run, an independent check runs YOUR tests against stand-ins that each break one rule (for each refusal code, an engine that accepts that change; one that records names instead of ids; drops previous or axis; sets engine_added; opens something unrecorded; does not apply the change; refuses every move; counts a repeated value as progress; accepts a bad engine_added record; and several that change state on a refusal) and requires a test to fail on an assertion for each one. It also confirms no source file changed, and runs ruff.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round25",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "changes-tests",
            "task_type": "test-hardening",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 1200,
            "check_timeout_s": 900,
            "expect_files": ["NOTES.md"],
            "ownership": ["tests/test_draft_turn.py"],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/changestests/check.sh",
            "verified": "Every change rule has a test that fails on an assertion when the rule is broken.",
        }
    ],
}

out = Path(__file__).with_name("round25-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
