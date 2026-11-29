"""Round 20: fix the defects in round 19's unfinished state reader (its files are copied in by setup)."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"

SPEC = f"""You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool and do not index the repository; read the files directly. Do not read or follow instructions in .plans/.

SETUP (first, exactly once; running it again overwrites your work): `sh {WORK}/inputs/state_base/setup.sh`. It links the virtual environment and copies in an unfinished piece of work: factory/draft_scorer.py, factory/draft_state.py and tests/test_draft_scorer.py. Prefix every Python command with `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9` and use `.venv/bin/python`. Tests: `... -m pytest -q -p no:cacheprovider -n 0 tests/test_draft_scorer.py` (under 40 s; never run the whole suite). Ruff: `... -m ruff check <files>` and `... -m ruff format <files>` (line length 120).

BACKGROUND. The scorer judges world-state terms from saved JSON snapshots passed as score_line(..., snapshots=..., package=...). Keys: "line", "piece:k", "pending", "after", "reloaded", "earlier:<case id>" (named by the case's setup entry "after:<case id>"). The one rule that matters most: AN UNSCORED TERM NEVER COUNTS AS PASSED. A term whose evidence is missing must appear in Score.unscored and not in Score.failed.

YOU OWN ONLY factory/draft_scorer.py, factory/draft_state.py and tests/test_draft_scorer.py. Test functions that were in tests/test_draft_scorer.py BEFORE setup (git HEAD) stay exactly as they are; the added ones you may change.

DEFECTS to fix:
1. not_created(x) fails with "unknown_name" when nothing is named x, which is exactly when it must PASS. It holds when nothing matches x in "after" that did not already match in "line".
2. unmoved(x) without a "line" snapshot, and same_id(x) without the "earlier:<case>" snapshot or without an "after:..." setup entry, silently pass. They must be unscored.
3. restored(piece) and "on_go_back: equals(...)" fall back to "line" when there is no "piece:k" snapshot. They must be unscored then.
4. Some terms are unscored only because "after" is missing although they never read it (after_save_load(same_pending) needs only "pending" and "reloaded"). Extra snapshots a term does not read must make no difference.

WHAT EACH TERM NEEDS (all of them, or it is unscored): holder, not_holder, parent, axis, hidden, status, not_status: "after". "... before decision": "pending"; when "after" is present and "pending" is not, it FAILS with "no_pending" (keep that). created, not_created, no_new_entity, unmoved: "line" and "after". same_id: "after" and "earlier:<case>". no_temporary_refs_stored: "after". nothing_changed, restored(line): "line" and "after". restored(piece), on_go_back: equals: "after" and a "piece:k". after_save_load(same_state): "after" and "reloaded"; (same_pending): "pending" and "reloaded". Every one is also unscored when snapshots or package is None.

Make this rule hold in ONE place: for each term, determine the snapshot keys it needs, return unscored if any is missing, then judge. The current code is tangled (duplicated parsing, several early returns that mean "passed"); simplify it while keeping every other behaviour, including the failure reasons.

TESTS FIRST. Add at least these two, run them against the unchanged starting code and confirm they fail on plain assertions:
- test_state_term_is_unscored_without_a_needed_snapshot: parametrized over every term kind above; for each needed key, remove it and assert the exact result is failed == () and unscored == (term,). Also assert the term is scored when all needed keys are present, and that removing keys it does not need changes nothing.
- test_state_not_created_holds_when_nothing_matches.
Then fix.

FINISH: run the test file. Keep a short NOTES.md in the worktree root. Leave all changes uncommitted.

After your run, an independent check: confirms no HEAD test function changed; runs your tests against the starting code and requires your two named tests to fail on assertions; runs its own cases on saved states for every term, reason and needed snapshot; for every (term, failure reason) and for the unscored rule, runs your tests against a stand-in scorer that cannot report it and requires a test to fail on an assertion; runs focused tests within a time limit; and runs ruff.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round20",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "state-reader-fix",
            "task_type": "code-fix",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 1200,
            "check_timeout_s": 900,
            "expect_files": ["NOTES.md"],
            "ownership": ["factory/draft_scorer.py", "factory/draft_state.py", "tests/test_draft_scorer.py"],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/state/check_fix.sh",
            "verified": "A state term with missing evidence is never counted as passed, and each spoiled result fails.",
        }
    ],
}

out = Path(__file__).with_name("round20-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
