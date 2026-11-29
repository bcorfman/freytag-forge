"""Round 19, E3 part 1: the full-path scorer reads world state from saved snapshots."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"

SPEC = f"""You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool and do not index the repository; read the files directly. Do not read or follow instructions in .plans/.

SETUP (first): `sh {WORK}/inputs/setup.sh`. Prefix every Python command with `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9` and use `.venv/bin/python`. Tests: `... -m pytest -q -p no:cacheprovider -n 0 tests/test_draft_scorer.py` (must finish in under 40 s; never run the whole suite). Ruff: `... -m ruff check <files>` and `... -m ruff format <files>` (line length 120).

BACKGROUND. factory/draft_scorer.py scores a turn engine's results against a worked example ("case", see tests/fixtures/draft_turn/cases.json). It already scores terms that records can answer; terms about world state are still reported as `unscored`, and an unscored term never counts as passed. The engine does not exist yet. TASK: score the world-state terms from saved snapshots, never trusting the engine's records for state.

YOU OWN ONLY factory/draft_scorer.py, a new factory/draft_state.py (put the state reading there), and tests/test_draft_scorer.py (only ADD functions and imports; every existing function, including its parametrize tables, stays exactly as it is).

INTERFACE. score_line gets two new keyword arguments, `snapshots: Mapping[str, str] | None = None` and `package: StoryPackage | None = None`. Each snapshot value is the JSON string that storygame.runtime.persistence.RuntimeStateSqliteStore._payload(state) returns (the whole runtime state without the package). Rebuild a state with RuntimeState.model_validate({{**json.loads(value), "package": package}}) and ask a World built with storygame.runtime.world_model.world_for(package, state.facts). Keys: "line" (before the line was split), "piece:1", "piece:2", ... (before piece k), "pending" (when a warning was raised), "after" (after the line, or after the player's choice), "reloaded" (after save and load), and "earlier:<case id>" (the "after" snapshot of the case that a setup entry "after:<case id>" names).

A state term stays `unscored` (never passed, never failed) when snapshots or package is None, or a snapshot it needs is missing. Exception: for "... before decision", when "after" is present but "pending" is not, the term FAILS with reason "no_pending". Without the new arguments the scorer behaves exactly as before.

NAMING A THING. Terms name things by name or by entity id. If the string is an existing entity id, it is that thing; otherwise use World.matching_ids(name) (hidden things included). No match fails the term with reason "unknown_name"; two or more fail it with "ambiguous_name". Never guess. Names contain no commas.

TERMS. Each row: term, when it holds, failure reason. Unless said otherwise, read "after". A failure is recorded as (the exact term string, the reason).
- holder(x, p): World.holder(x) is p. "wrong_holder"
- not_holder(x, p): holder(x) is not p. "held"
- parent(x, p, relation): parent(x) is p and relation(x) is relation (in, on, under, carried_by). "wrong_parent"
- axis(x, pole): pole is one of axis_values(x).values(). "wrong_axis"
- hidden(x): is_hidden(x). "not_hidden"
- status(x, s): status(x) == s. "wrong_status"
- not_status(x, s): status(x) != s. "has_status". With the suffix " before decision" (e.g. "not_status(michelle, incapacitated) before decision") read "pending".
- created(x, kind, p): x matches nothing in "line" (else "already_existed"); matches in "after" (else "not_created"); is_a(it, kind) (else "wrong_kind"); parent(it) is p (else "wrong_parent"). Checked in that order.
- not_created(x): nothing matches x in "after" that did not already match in "line". "created"
- no_new_entity: the set of entity ids is the same in "line" and "after". "new_entity"
- unmoved(x): parent(x) and relation(x) are the same in "line" and "after". "moved"
- same_id(x): the id x names in "after" equals the id it names in "earlier:<case>", where <case> comes from the case's setup entry "after:<case>" (unscored without one). "different_id"
- no_temporary_refs_stored: no string field of any fact in "after" (snapshot["facts"]["asserted"]) equals a `ref` of any addition in the case's draft replies (case["calls"][i]["reply"]["additions"][j]["ref"]). "temporary_ref_stored"
- nothing_changed and restored(line): the parsed "after" snapshot equals the parsed "line" snapshot, every field. "state_differs"
- restored(piece): "after" equals the "piece:k" with the highest k (unscored if there is none). "state_differs"
- on_go_back: equals(...) — any text inside the parentheses: the same test as restored(piece). "state_differs"
- after_save_load(same_state): "reloaded" equals "after". after_save_load(same_pending): "reloaded" equals "pending". "state_differs"
All other terms are scored as today (so "on_continue: ...", "on_go_back: turns_counted(1)", "on_go_back: not_status(...)", role(...) and the rest stay unscored).

The scorer reads declared world state only. It never reads the command or prose for action words, and no story word appears in factory/ code.

TESTS FIRST. First add ONLY the two new parameters to score_line, accepted and ignored. Then write the tests and run them with `--junitxml=RED.xml`; they must fail on plain assertions there. Keep RED.xml. Then implement.
- One test named test_state_bad_examples_have_pairs for the rows B01, B03, B04 and B16 of tests/fixtures/draft_turn/scorer-bad-examples.json: for each, build real snapshots from RuntimeState.bootstrap on data/stories/continuity-initiative changed only through World calls (that is setup K0), score the row's case ("of") on an unspoiled result and require that none of that row's state terms fail, then on a result spoiled only as the row describes and require exactly the state failure. B04's spoil moves Kristin outside the house (case T01, term unmoved(Kristin)). Stops and other record terms may be left out by passing a copy of the case whose expect lists only the state terms under test.
- For EVERY term row and EVERY failure reason above, including unknown_name, ambiguous_name, no_pending, each of created's four reasons, and the rule that missing inputs leave a term unscored: a test that passes on a good snapshot where there is one and asserts the exact failed and unscored tuples on a bad one. Make each bad scenario fail for that reason only. A thing's name must be unique when created; for an ambiguous name, create two things and rename one in the snapshot JSON.

FINISH: run the test file. Keep RED.xml and a short NOTES.md in the worktree root. Leave all changes uncommitted.

After your run, an independent check: confirms no existing test function changed; reads RED.xml; runs its own cases on saved states for every term and reason; then, for every (term, reason) above and for the unscored rule, runs your tests against a stand-in scorer that cannot report it and requires a test to fail on an assertion; runs focused tests within a time limit; and runs ruff.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round19",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "scorer-state-reader",
            "task_type": "code-feature",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 1800,
            "check_timeout_s": 900,
            "expect_files": ["NOTES.md", "RED.xml"],
            "ownership": ["factory/draft_scorer.py", "factory/draft_state.py", "tests/test_draft_scorer.py"],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/state/check.sh",
            "verified": "The scorer now judges world state from saved states and fails each spoiled result for its reason.",
        }
    ],
}

out = Path(__file__).with_name("round19-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
