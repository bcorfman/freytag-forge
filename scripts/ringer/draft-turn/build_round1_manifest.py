"""Round 1 of the draft-turn bridge: E0 (turn record) and E1 (reply parsing)."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"
IN = WORK + "/inputs"

COMMON = f"""You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory.

SETUP (first): `sh {IN}/setup.sh`. Run every Python command as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python ...`. Tests: `.venv/bin/python -m pytest -q -p no:cacheprovider -n 0 <your test file>`. Ruff: `.venv/bin/python -m ruff check <files>` and `.venv/bin/python -m ruff format <files>` (line length 120).

The reference documents are read-only files OUTSIDE your worktree: {IN}/contract.md and {IN}/fun.md. Older copies of similarly named files inside the worktree are out of date; do not use them. This is new, isolated code that nothing else calls yet. Do not import it from existing modules, and import nothing from the storygame runtime in it. It must be story-agnostic: no player verb, story name or story word may appear in the module. Do not edit tests/shard_durations.json or any existing file.

TEST-FIRST, in this order, and the order matters:
1. Create the module with the public interface only, as a deliberately permissive stub that imports cleanly: it accepts everything and enforces nothing (return a placeholder instead of raising).
2. Write the tests. Run them against the stub and save the FULL pytest output to RED.txt in the worktree root. Every failure in it must be an assertion-style failure (for example "DID NOT RAISE" or a wrong value). RED.txt must contain no ImportError, ModuleNotFoundError, SyntaxError or collection error.
3. Implement. Run the tests again and save the full output to GREEN.txt.
Also write NOTES.md (worktree root): what you built, anything in these instructions that was unclear or that you had to decide, and what is not covered. Leave all changes uncommitted.

Your tests must be complete and useful, not numerous: table-driven, one row per rule, each asserting the exact reason. They run in under 5 seconds. Your tests must import the function under test by name from its module. After your run, an independent check plants faults in your module (by wrapping its public function) and requires your tests to fail on each, and runs its own cases against your interface, so follow the names and codes below exactly.
"""

REPLY = COMMON + f"""
TASK E1: strict parsing of the model's reply. You own ONLY: storygame/runtime/draft_reply.py (new), tests/test_draft_reply.py (new), tests/fixtures/draft_turn/cases.json and tests/fixtures/draft_turn/captured-replies.json (byte copies of the two files of those names in {IN}). Your tests read the fixtures from tests/fixtures/draft_turn/, never from outside the worktree.

Interface:
- `class ReplyRefused(ValueError)` with attributes `code: str` and `field: str` (dotted path such as "additions.0.kind"; "" for the whole text).
- `parse_draft_reply(raw: str, *, opportunity_handles: Collection[str] = ()) -> DraftReply`
- `parse_review_reply(raw: str, *, fact_handles: Collection[str] = ()) -> ReviewReply`
- Results are frozen (assignment raises), with attribute access, collections as tuples. DraftReply: prose, attempt(about, relocates), clarify, additions, changes, commitments, discovery. Additions: ref, name, kind, parent, under, fixed, description, role, points_to, person(part, motivation) or None, connects_to. Changes: op, thing, by, plus (to, under) for move or value for state and status. Commitments: kind, by, to, about, text. ReviewReply: answers_command, changes_match, discovery_met, conflicts(caused_by, draft_words, fact, uncertain). Never return a partly parsed result: any problem raises, so no discovery or change survives a refused reply. Never repair, trim prose around JSON, strip code fences or coerce types.

Codes, exactly these:
- bad_json: the text is not exactly one JSON value (surrounding whitespace is fine). Prose before or after, code fences, two objects, an empty string, NaN or Infinity are all bad_json.
- not_object: valid JSON that is not an object.
- duplicate_key: any object at any depth repeats a key.
- unknown_field: a key that is not allowed, at any level.
- missing_field: a required key is absent (including `person` on a character).
- bad_type: wrong JSON type (no coercion: "yes" is not a boolean).
- bad_value: right type but not allowed: an unknown enum value, an empty required string, a rule broken between fields.
- too_long: a string over its limit. too_many: a list over its limit.
- duplicate_ref: two additions share a ref.
- unknown_handle: `discovery` is not null and not in opportunity_handles; a review conflict `fact` not in fact_handles.

Draft reply rules. All seven top-level keys are required: prose (string, may be empty), attempt (object with exactly about and relocates, both lists of non-empty strings), clarify (list of non-empty strings: empty or at least two, one is bad_value), additions, changes, commitments (lists), discovery (string or null).
Additions (at most 4). Required: ref (must match new followed by digits, else bad_value), name (1 to 80), kind (thing, container, supporter, character, group, area), parent (non-empty string), description (string, at most 300). Optional: under (boolean, default false), fixed (boolean, default false), role (scenery, lead, obstacle; default scenery), points_to (non-empty string; may be absent even for a lead or obstacle, that is NOT an error), person (object with exactly part and motivation, strings of at most 200: required when kind is character, bad_value otherwise), connects_to (list of non-empty strings, allowed only when kind is area, else bad_value). Do not check that names, parents, refs used as parents, or points_to refer to anything: that is a later step.
Changes (at most 6). `op` is move, state or status. All need thing and by (non-empty strings). move: to (required), under (optional boolean, default false). state: value (non-empty string). status: value must be destroyed or incapacitated. A key belonging to another op is unknown_field.
Commitments (at most 2). Required: kind (promise or relationship), by, about (list of non-empty strings; empty is bad_value for a promise), text (1 to 300). Optional: to (string or null).
Review reply rules. All four required: answers_command and changes_match ("yes" or "no"), discovery_met ("yes", "no", "uncertain" or null), conflicts (list). Each conflict has exactly caused_by ("command" or "draft"), draft_words (string), fact (non-empty string, must be a supplied handle), uncertain (boolean).
Other name-like strings (thing, to, by, parent, points_to, entries of lists) are at most 80 characters.
When a reply has one problem, report that problem's code.

What your tests must show: every draft reply and review reply in the cases fixture parses (use as offered handles the case's discovery values, except "o99", which must be refused as unknown_handle); every `raw` entry in the cases fixture is refused; every captured reply in captured-replies.json (an old format) is refused; and each rule above refuses with its exact code.
"""

RECORD_FIELDS = """
Interface: `class PieceRecord(pydantic.BaseModel)`, frozen, extra keys forbidden, strict (no coercion: the string "3" is not an integer; lists may be given for collection fields and plain dicts for nested records; `model_validate_json(record.model_dump_json()) == record`). And `classifier_run(records: Sequence[PieceRecord], *, entry_facts: Sequence[str] = ()) -> dict`.

Required fields (no default): line_index int>=1, piece_index int>=1, command str, scene str, freytag_phase str, objective_id str, turn_before int>=0, turn_after int>=0, outcome ("committed" | "rejected" | "noncommitted").
All other fields have defaults:
- branch_id str|None; stop (None | "clarification" | "fixed" | "warning" | "piece_failure" | "infrastructure" | "composed_rejected"), default None; line_restored bool False.
- read by the classifier: rejected bool False; game_break dict|None; committed_facts, grounding_ids, null_grounding_ids, candidates_offered: lists of str, empty; pressure_event, npc_move, story_complete, ending_latched bool False; recovery (nested: cost_committed bool, cost_shown bool) or None; transition_cause ("none"|"earned"|"play"|"forced"|"timer"), default "none"; text str "" (the PUBLISHED prose); matched_candidate str|None.
- the transaction: raw_replies list of str (every reply as received, unusable ones included); parsed_reply dict|None; refusals list of (step int 1..14, code str); additions list of (ref str, id str, kind str, role str, points_to str|None, downgraded bool, origin_turn int); changes list of (op str, thing str, by str, to str|None, value str|None, under bool False); facts_added, facts_removed lists of dict.
- fun state (see fun.md section 14 and the sections it cites): quiet_count, stall_count int>=0 default 0; cues list of (kind "pressure"|"goal"|"closing"|"remembered"|"near_miss", thread_id, entity_id, opportunity_id: str|None); pressure_source ("authored_beat"|"npc_move"|"clock"|None); npc_move_actor str|None; thread_events list of (thread_id str, event "opened"|"pursued_without_result"|"closing_cue_sent"|"paid_off"|"closed_empty"|"dangling", promiser str|None, deadline_turn int|None); progress bool False; progress_kind str|None (find the allowed kinds in fun.md section 4 and name them in NOTES.md; keep the type a string); fact_origins dict str -> ("before_play"|"during_play"); stopped_by_call_limit bool False.
- discovery (nested or None): requested str, verdict ("yes"|"no"|"uncertain"|None), granted bool.
- review (nested or None): requested bool, required_because list of str, answers_command ("yes"|"no"|None), changes_match ("yes"|"no"|None), conflicts list of (caused_by "command"|"draft", fact str, uncertain bool).
- repair (nested or None): attempted bool, reasons list of str, repair_dropped list of str, flattened bool.
- fallback bool False.
- warning (nested or None): sources non-empty list of ("dependency"|"protected_list"), threatened_ids list of str, by str|None, route_remained bool|None, choice ("continue"|"go_back"|None), branch_objective_id str|None.
- off_route bool False; deliveries list of str; repeated_delivery bool False; witnesses dict str -> list of str; tentpole_fired str|None.
- model_calls list of (kind "draft"|"review", usable bool, input_tokens int>=0, output_tokens int>=0, latency_ms int>=0).
- draft_prose str|None (private; never part of the classifier view).
Every nested record also forbids unknown keys.

Consistency rules; a record breaking one fails validation:
1. stop None: outcome "committed" and turn_after == turn_before + 1.
2. stop "piece_failure": outcome "rejected", rejected true, turn_after == turn_before.
3. stop "clarification", "fixed", "infrastructure" or "composed_rejected": outcome "noncommitted", turn_after == turn_before, committed_facts empty.
4. stop "warning": outcome "noncommitted", game_break and warning both present. (Do not constrain its turn numbers.)
5. rejected is true only for "piece_failure". stopped_by_call_limit requires "piece_failure".

classifier_run returns {"entry_facts": [...], "turns": [...]} for the existing, UNCHANGED function factory.outcome_contract.classify_run (read that function: it is the consumer, and you must not edit it). The view leaves out records whose stop is clarification, fixed, infrastructure or composed_rejected, and every record with line_restored true. It keeps counted pieces, warnings and piece failures, in their given order. Each view turn is a plain JSON-style dict (real lists and dicts, not tuples or models) with exactly these keys: turn (1, 2, 3 ... position in the view, NOT the story's turn number), outcome, rejected, game_break, committed_facts, grounding_ids, null_grounding_ids, candidates_offered, pressure_event, npc_move, recovery (None or a dict with cost_committed and cost_shown), transition_cause, story_complete, text, ending_latched, matched_candidate. It never changes its input.

What your tests must show: each field above exists; unknown keys and wrong types are refused; each consistency rule refuses; and, feeding classifier_run output to the real classify_run: a turn with committed facts classifies as world_changed, one with a new grounding id as explored, a run of empty turns as long as pacing_window with offered candidates is confirmed_stuck (a piece failure inside it is neutral), no turn is unknown_telemetry when free stops are interleaved, a warning classifies as game_break, and the view's keys cover every key classify_run reads from a turn, including text, ending_latched and matched_candidate.
"""

RECORD = COMMON + """
TASK E0: the record one command of a typed line leaves behind. You own ONLY: storygame/runtime/draft_record.py (new) and tests/test_draft_record.py (new). Importing factory.outcome_contract in your TEST is expected; your module must not import it.
""" + RECORD_FIELDS


def task(key, spec, owned, verified):
    return {
        "key": key,
        "task_type": "code-feature",
        "engine": "codex",
        "model": "gpt-5.6-luna",
        "engine_args": ["-c", "model_reasoning_effort=medium"],
        "max_attempts": 2,
        "timeout_s": 1800,
        "check_timeout_s": 300,
        "ownership": owned,
        "spec": spec,
        "check": f"sh {WORK}/grader/check.sh {key}",
        "verified": verified,
    }


manifest = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round1",
    "max_parallel": 2,
    "worktrees": True,
    "repo": str(Path(__file__).resolve().parents[3]),
    "tasks": [
        task("reply", REPLY, ["storygame/runtime/draft_reply.py", "tests/test_draft_reply.py", "tests/fixtures/draft_turn/cases.json", "tests/fixtures/draft_turn/captured-replies.json"], "The model's reply is parsed strictly; every example parses, every malformed or old-format reply is refused for its stated reason, and the worker's own tests catch three planted faults."),
        task("record", RECORD, ["storygame/runtime/draft_record.py", "tests/test_draft_record.py"], "The new turn record is strict and consistent, the unchanged pacing classifier reads it correctly, and the worker's own tests catch two planted faults."),
    ],
}
out = Path(__file__).with_name("round1-manifest.json")
out.write_text(json.dumps(manifest, indent=2) + "\n")
print(out)
