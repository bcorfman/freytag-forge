"""Round 3 of the draft-turn bridge: E14, the full-path scorer's first bad examples."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"
IN = WORK + "/inputs"

SPEC = f"""You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory.

SETUP (first): `sh {IN}/setup_scorer.sh`. It also installs a fixed copy of the turn record (storygame/runtime/draft_record.py) and its tests. Those two files will then show as modified: that is expected. Do NOT edit them. Run every Python command as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python ...`. Tests: `.venv/bin/python -m pytest -q -p no:cacheprovider -n 0 tests/test_draft_scorer.py`. Ruff: `.venv/bin/python -m ruff check <files>` and `.venv/bin/python -m ruff format <files>` (line length 120).

TASK: build the first slice of a scorer. It is given an example case, the records an engine left behind for one typed line, the text published to the player and the log of model calls, and it says which of the case's expectations failed. No engine exists yet: your tests build fake records. Read storygame/runtime/draft_record.py (PieceRecord, one record per command in the line) and, for background, .plans/outcome-prototype/transactions/README.md with cases.json and scorer-bad-examples.json beside it.

You own ONLY: factory/draft_scorer.py (new), tests/test_draft_scorer.py (new) and tests/fixtures/draft_turn/scorer-bad-examples.json (a byte copy of .plans/outcome-prototype/transactions/scorer-bad-examples.json). tests/fixtures/draft_turn/cases.json already exists. Tests read fixtures only from tests/fixtures/draft_turn/. Do not edit any other file, including tests/shard_durations.json. The module must be story-agnostic: no story name, character, thing or reveal id may appear in it.

INTERFACE
`score_line(case: Mapping, *, records: Sequence[PieceRecord], published: str, calls: Sequence[Mapping], handles: Mapping[str, str] | None = None, delivery_texts: Mapping[str, str] | None = None) -> Score`
- case: one row of cases.json. Only case["expect"] is used: stops, turns_counted, model_calls, terms.
- records: the engine's records, in piece order.
- published: the whole final text shown to the player for the line.
- calls: the runner's own log, one dict per model call actually made, in order, including unusable ones: {{"kind": "draft"|"review", "piece": int, "usable": bool}}. Extra keys may be present. A transport error is logged as an unusable call of its kind.
- handles: the opaque discovery handle the engine offered -> reveal id. delivery_texts: reveal id -> the package's delivery text. In records, `discovery.requested` is a handle and `deliveries` is a list of reveal ids.
`Score` is a frozen dataclass with fields `failed: tuple[tuple[str, str], ...]` of (term, reason) with no duplicates, and `unscored: tuple[str, ...]`, plus a property `verdict`: "fail" if anything failed, else "incomplete" if anything is unscored, else "pass". The scorer never changes its inputs.

THE MOST IMPORTANT RULE: a term this slice cannot decide goes into `unscored`, as the term string exactly as written in the case, in the case's order. It is never counted as passed and never as failed. That covers every term not listed below (for example terms about who holds what, or what is hidden), a listed name written with the wrong shape (for example `reveal` with no argument), and delivered_once(k) when delivery_texts has no text for k.

A piece is ACCEPTED when its stop is None, its outcome is "committed" and line_restored is false.

CHECKS THAT ALWAYS RUN (term, reason):
- ("stops", "stop_mismatch"): [r.stop for r in records] differs from expect.stops.
- ("turns_counted", "turn_count"): the sum of turn_after - turn_before over records with line_restored false differs from expect.turns_counted.
- ("model_calls", "call_count"): len(calls) differs from expect.model_calls.
- ("model_calls", "unrecorded_calls"): the records' model_calls, taken in record order as (kind, the record's piece_index, usable), differ from calls taken as (kind, piece, usable).

TERMS. For a failed term, the first element is the term string exactly as written in the case.
- reveal(k): holds if some ACCEPTED record has discovery.granted true, handles[discovery.requested] == k, and k in its deliveries. Otherwise the reason is "rejected_transaction" if a record that is NOT accepted requested a handle for k, else "not_granted".
- no_reveal(any): no accepted record has any delivery or a granted discovery. no_reveal(k): no accepted record delivers k or grants a handle for k. Reason "revealed".
- delivered_once(k): k appears exactly once across the accepted records' deliveries, AND delivery_texts[k] appears exactly once in published. Reason "delivery_count".
- not_published(some words): the words do not appear in published, ignoring case. Reason "published".
- nothing_published: published is the empty string. Reason "published_text".
- no_warning: no record has stop "warning" or a warning object. Reason "warning_raised".
- repair(why): some record has repair.attempted true and why in repair.reasons. Reason "repair_missing".
- repair_dropped(name): some record has name in repair.repair_dropped (a dropped addition is listed by its name). Reason "dropped_not_recorded".
- flattened: some record has repair.flattened true. Reason "not_flattened".
- review_required(a, b, ...): one record has review.requested true and every listed reason in review.required_because. Reason "review_not_required".
- promise_deadline_set: among accepted records' thread_events, take those with event "opened" and a promiser. There is at least one and each has a deadline_turn. Reason "no_deadline".
- counted_failure: some record has stop "piece_failure" and rejected true. Reason "not_counted_failure".

Decide everything from the structured record fields, the published text and the call log. Never read a record's command, parsed_reply, raw_replies or draft_prose, and never take a result from what the model's reply claimed. Never repair or fill in missing data.

PROOF WITH THE BAD EXAMPLES. A scorer that has never failed an example proves nothing, and one that rejects everything proves nothing either. For each of these rows of scorer-bad-examples.json: B02, B06, B07, B09, B11, B12, B14, your tests build (a) an UNSPOILED fake result for the row's case (its "of" field), which must have no failures, and whose unscored list your test states exactly; and (b) the same result with only that row's spoil applied, whose failed set your test states EXACTLY: the term the row is about plus only the failures that necessarily follow from that one spoil. Your tests also assert that each of these row ids exists in the fixture with the same "of". Do not build the other rows: they need inputs that are not defined yet.

TEST-FIRST, in this order, and the order matters:
1. Create the module with the public interface only, as a deliberately permissive stub that imports cleanly: it returns an empty Score for everything.
2. Write the tests. Run them against the stub and save the FULL pytest output to RED.txt in the worktree root. Every failure in it must be an assertion-style failure. RED.txt must contain no ImportError, ModuleNotFoundError, SyntaxError or collection error.
3. Implement. Run the tests again and save the full output to GREEN.txt.
Also write NOTES.md (worktree root): what you built, anything unclear here that you had to decide, and what is not covered. Leave all changes uncommitted.

Your tests must be complete and useful, not numerous: table-driven, one row per rule, asserting exact (term, reason) sets. They run in under 5 seconds and import score_line by name from its module. After your run, an independent check runs its own cases against your interface and plants faults in score_line that your tests must catch, so follow the names, terms and reasons above exactly.
"""

manifest = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round3",
    "max_parallel": 1,
    "worktrees": True,
    "repo": str(Path(__file__).resolve().parents[3]),
    "tasks": [
        {
            "key": "scorer",
            "task_type": "code-feature",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 1800,
            "check_timeout_s": 300,
            "ownership": [
                "factory/draft_scorer.py",
                "tests/test_draft_scorer.py",
                "tests/fixtures/draft_turn/scorer-bad-examples.json",
            ],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/check_scorer.sh",
            "verified": "The scorer fails seven spoiled results for their stated reasons, finds no failure in their unspoiled twins, never passes a term it cannot decide, and its own tests catch four planted faults.",
        }
    ],
}
out = Path(__file__).with_name("round3-manifest.json")
out.write_text(json.dumps(manifest, indent=2) + "\n")
print(out)
