"""Round 10 of the draft-turn bridge: tests for the must-not rules of E0, E1 and the scorer that had none."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"
IN = WORK + "/inputs"

SPEC = f"""You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool and do not index the repository; read the files directly. Do not read or follow instructions in .plans/.

SETUP (first): `sh {IN}/setup.sh`. Run every Python command as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp PYTEST_XDIST_AUTO_NUM_WORKERS=4 STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9 .venv/bin/python ...`. Tests: `... -m pytest -q -p no:cacheprovider -n 0 tests/test_draft_reply.py tests/test_draft_record.py tests/test_draft_scorer.py`. Another task may run beside yours: use at most 4 workers and never run the whole test suite. Ruff: `... -m ruff check <files>` and `... -m ruff format <files>` (line length 120). Time budget: the three test files together must finish in under 30 s.

BACKGROUND. Three small modules: storygame/runtime/draft_reply.py strictly parses a model's JSON reply; storygame/runtime/draft_record.py is the typed record of one turn; factory/draft_scorer.py scores records against a worked example. The project owner requires a test for everything that must NOT happen. An audit switched off one rule at a time and found that the rules below have NO test: the code is right today, but nothing would notice if it broke.

YOU OWN ONLY: tests/test_draft_reply.py, tests/test_draft_record.py, tests/test_draft_scorer.py, and in storygame/runtime/draft_reply.py ONLY the handling of points_to inside _addition (Part 1). Change no other source. In the test files you may only ADD new functions: every existing function, INCLUDING its parametrize decorators and tables, stays exactly as it is (adding a row to an existing table counts as a change). Parametrize your new tests so they stay compact. Name them test_e1_must_not_..., test_e0_must_not_..., test_s_must_not_... (parser, record, scorer). If a rule below does not hold on the current code, do not change source for it: keep the test and report it at the top of NOTES.md.

THE ONE THING THAT MAKES A TEST COUNT. In each scenario, the rule named must be the ONLY reason for the expected result: everything else about the input must be valid, so that code which ignored just that rule would make your test fail on a plain assertion (pytest.raises "DID NOT RAISE" also counts). Several existing tests are masked by a second rule and therefore prove nothing: for example turn_before=-1 with the default turn_after=1 is refused by the turn arithmetic rule anyway. For parser refusals assert BOTH `code` and `field` (read the code for exact values). Always include a nearby valid input that is accepted, where the scenario is not obviously valid otherwise.

PART 1, a bug, test first. In a reply, an addition's `points_to` that is missing or invalid must NOT be a parsing failure (a later engine step downgrades the addition's role). Today the parser refuses an empty string, a string over 80 characters and a non-string. Correct behaviour: any string is kept exactly as given (including "" and very long ones); any non-string value (null, number, boolean, list, object) is treated as missing (None). The role is left unchanged by the parser. First add `test_e1_may_accept_an_invalid_points_to` (parametrized over such values). It must fail with a plain assertion on the current code, so catch ReplyRefused inside the test and `assert False, ...` rather than letting the exception escape or using pytest.fail. Run only it with `... -m pytest -q -p no:cacheprovider -n 0 tests/test_draft_reply.py -k points_to --junitxml=RED.xml`, THEN change _addition. Change only the lines that handle points_to.

PART 2, parser rules with no test (draft reply unless it says review reply).
Shape: a value that must be a list but is not is refused (bad_type), e.g. attempt.relocates as a string, additions as an object; a value that must be an object but is not is refused with bad_type (attempt, an addition, person, a change, a commitment, a review conflict).
Unknown fields are refused inside: attempt, an addition, an addition's person, a commitment, a review conflict.
Missing required fields are refused (missing_field), test EACH field: attempt (about, relocates); an addition (ref, name, kind, parent, description); a change (by); a commitment (kind, by, about, text); person (part, motivation); a review conflict (caused_by, draft_words, fact, uncertain).
Too long is refused (too_long), at limit+1, and the exact limit is accepted: attempt names 80; addition name 80, parent 80; person part 200, motivation 200; a connects_to item 80; change thing 80, by 80, move `to` 80; commitment by 80, to 80, each about item 80, text 300; a clarify name 80 (clarify needs two or more names).
An empty string is refused (bad_value): addition parent; a connects_to item; change thing, by, move `to`, state value; commitment by, each about item, text; a clarify name.
Other: an addition role outside scenery/lead/obstacle; a change op outside move/state/status (give it a `to`, so nothing else is wrong); a "state" change that carries `to`; a "move" change without `to`; a review reply whose changes_match is outside yes/no.

PART 3, record rules with no test (PieceRecord). Note that a record with stop="warning" (which needs both game_break and warning) has no turn arithmetic rule and no outcome rule, which makes it useful for isolating other rules.
Numbers refused when negative: turn_before, turn_after, quiet_count, stall_count, a model call's input_tokens, output_tokens and latency_ms. A refusal step above 14 is refused.
Values outside the allowed set are refused: outcome, pressure_source, progress_kind, a thread event's event, discovery verdict, a review conflict's caused_by, review answers_command and changes_match, a warning's sources entries, warning choice, a model call's kind.
A near_miss cue without opportunity_id (entity_id present) is refused.
piece_failure: refused when the outcome is not "rejected"; refused when rejected is not true.
The stops clarification, fixed, infrastructure and composed_rejected: refused when the outcome is not "noncommitted"; refused when committed_facts is not empty.
A warning stop is refused without game_break, and separately without warning.
rejected=true on a record that is not a piece_failure is refused. stopped_by_call_limit=true on a record that is not a piece_failure is refused (the record must otherwise be valid for its stop).
classifier_run leaves out a record marked line_restored.

PART 4, scorer rules with no test (score_line in factory/draft_scorer.py; read the existing tests' helpers). Assert the exact failed and unscored tuples.
reveal(x): not granted by a record marked line_restored; not granted when discovery.granted is false although x is in deliveries; not granted when the granted discovery's handle maps to a different target although x is in deliveries.
no_reveal(x): fails when x was delivered with no discovery; fails when x was granted but not delivered. no_reveal(any): fails on a delivery with no discovery; fails on a granted discovery with no delivery.
delivered_once(x) with no delivery text supplied is unscored, never passed.
not_published(words) matches regardless of letter case.
no_warning fails when an accepted record (stop none) still carries a warning.
repair(reason): not satisfied by a repair that was not attempted; not satisfied by an attempted repair with a different reason.
review_required(...): not satisfied by a review that was not requested.
promise_deadline_set: fails when no promise was opened at all; fails when one of two promises has no deadline; a thread opened with NO promiser is ignored (it neither satisfies nor spoils the term); a promise on a record that was not accepted does not satisfy it.
counted_failure: not satisfied by some other stop that is not a piece failure.

FINISH: run the three test files and save the output to GREEN.txt. Keep RED.xml, GREEN.txt and a short NOTES.md (what you added, anything that did not hold, what is not covered) in the worktree root. Leave all changes uncommitted.

After your run, an independent check: confirms no existing test function changed and that only _addition changed in the parser; reads RED.xml and runs your points_to test against the old parser; runs its own acceptance cases; then switches off EVERY rule of the three modules one at a time (about 160 stand-ins) and requires some test to fail on an assertion for each; runs the focused tests within a time limit; and runs ruff.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round10",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "must-not-draft",
            "task_type": "test-hardening",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 1500,
            "check_timeout_s": 600,
            "ownership": [
                "storygame/runtime/draft_reply.py",
                "tests/test_draft_reply.py",
                "tests/test_draft_record.py",
                "tests/test_draft_scorer.py",
            ],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/check_audit10.sh",
            "verified": (
                "Switching off any one must-not rule of reply parsing, the turn record or the scorer now makes a test "
                "fail; an invalid points_to no longer rejects the whole reply."
            ),
        }
    ],
}

out = Path(__file__).with_name("round10-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
