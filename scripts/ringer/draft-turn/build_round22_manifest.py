"""Round 22: E3, second task: one draft-turn piece as a transaction, with a fake model seam."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"

SPEC = f"""You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool and do not index the repository; read the files directly. Do not read or follow instructions in .plans/.

SETUP (first): `sh {WORK}/inputs/setup.sh` links the virtual environment. Prefix every Python command with `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9` and use `.venv/bin/python`. Tests: `... -m pytest -q -p no:cacheprovider -n 0 <files>` (never run the whole suite). Your new test file must run in under 30 s with -n 0. Ruff: `... -m ruff check <files>` and `... -m ruff format <files>` (line length 120).

YOU OWN ONLY: storygame/runtime/draft_turn.py (new), factory/draft_fake_model.py (new), storygame/runtime/draft_record.py, factory/draft_scorer.py, tests/test_draft_turn.py (new), tests/test_draft_scorer.py, tests/test_draft_record.py, tests/shard_durations.json (add an entry for tests/test_draft_turn.py). Existing test functions stay exactly as they are, except test_state_bad_examples_have_pairs. Do not edit engine.py or any story data.

WHAT THIS IS. A new, unused-by-players turn path in which one model call returns a "draft reply". You build the transaction for ONE piece of one typed line. Read first: storygame/runtime/draft_reply.py (parser), draft_record.py (the per-piece record), draft_names.py (bind_name), draft_pacing.py (counters), engine.py methods _turn_active and _complete_accepted_turn (how today's turn starts and ends), factory/draft_scorer.py, and tests/fixtures/draft_turn/cases.json (case T01 is your end-to-end proof).

PUBLIC API (use exactly these names).
storygame/runtime/draft_turn.py:
  class DraftTransportError(Exception)   # transport, quota or timeout failure of the model call
  frozen dataclass DraftRequest(kind: str, piece: int, payload: Mapping)
  frozen dataclass DraftLineResult(published: str, records: tuple[PieceRecord, ...])
  run_draft_line(state: RuntimeState, line: str, model: Callable[[DraftRequest], str], *, earlier: Sequence[PieceRecord] = (), line_index: int = 1) -> DraftLineResult
factory/draft_fake_model.py: class FakeModel(calls). `calls` is a case's "calls" list: {{"kind":"draft","piece":1,"reply":{{...}}}} returns json.dumps(reply); {{"kind":"draft","piece":1,"raw":"..."}} returns the raw text; {{"kind":"error","piece":1,"error":"..."}} raises DraftTransportError. FakeModel is callable with a DraftRequest. FakeModel.log is a list of {{"kind", "piece", "usable"}}, one per call, transport errors included (logged as kind "draft", or the request's kind); usable is True only for a "reply" entry. FakeModel.requests keeps every DraftRequest. A call that does not match the next entry's kind or piece, or comes after the last entry, raises AssertionError (a harness fault, never infrastructure). storygame must never import factory.

BEFORE ANY CALL. state.require_turn_allowed(); a story_complete state raises RuntimeStateError. Split with the existing storygame.runtime.command_split.split_command, unchanged; two or more pieces raise NotImplementedError (compound lines are a later task). In all three cases the model is not called and the state is unchanged.

THE TRANSACTION. Work on a copy of the state. The caller's `state` must stay byte-for-byte unchanged (RuntimeStateSqliteStore._payload) until publication, including while the model is being called, and stays unchanged on every refusal, transport error and unexpected exception. Only an accepted piece writes the finished copy back into the caller's state, once, at the end. Any exception other than the ones named below propagates to the caller; do not catch broad exceptions around the model call or the end of the turn.

Steps, in order:
1. Start the turn as today's _turn_active does: reset last_turn_delivery, add 1 to turn_index, run the engine's pacing pass with realize_complications=True, defer_guarded_events=True, record cue_fact_id and handoff_staged on last_turn_delivery. Reuse a RuntimeEngine instance on the copy (its provider is a stub that must never be called). Set the engine's last_projection with projector.project(copy, "player", "") — the command text is ALWAYS the empty string on this path.
2. The request is DraftRequest("draft", 1, {{"command": <the piece>}}). Do not build more of a request; that is a later task.
3. Call the model. DraftTransportError: stop "infrastructure", outcome "noncommitted", line_restored True, turn_after == turn_before, published "", one model_calls entry with usable False.
4. parse_draft_reply(raw) with no opportunity handles. ReplyRefused: a refusal with step 4, code = the error's code, fields = [error.field] (or [] when empty); the call is not usable. ONE exception: code "unknown_handle" on field "discovery" means the reply asked for a discovery, which is not built: record step 8, code "discovery_not_built", fields ["discovery"], call usable True (parsed_reply and draft_prose may be None here).
5-9. Parts not built yet are refusals, one for EACH non-empty field, in this order: clarify -> (5, "clarification_not_built", ["clarify"]); additions -> (7, "additions_not_built", ["additions"]); changes -> (7, "changes_not_built", ["changes"]); commitments -> (7, "commitments_not_built", ["commitments"]). attempt.relocates is ignored for now.
10. Existing narration safety on the draft prose: build the same ResolvedTurnProposal today's path would (draft prose as a narration segment, plus the verbatim complication segment when last_turn_delivery.complication_verbatim), run validator.validate_effects, apply it to a further copy with apply_world=False, and run narration_validator.validate(..., "") — again an empty command. ProposalValidationError: a refusal with step 10, code = error.code (or "narration_safety"), fields ["prose"].
Steps 11-13 (reveal, review, dependency warnings) cannot apply without changes or discovery; build nothing for them.
14. Commit on the copy and end the turn as today: if staged_handoff_fact_ids, the engine's _prepare_handoff (its fallback may replace the draft prose; that is today's rule); read staged_cue_fact_id/stage BEFORE apply_proposal; apply_proposal (with the canonical event id if any); then _complete_accepted_turn with `before` = the copy's snapshot taken before step 1. The published text is the returned proposal's narration.

NEVER call, directly or through what you call: resolve_references or anything in reference_binding, recent_cue, match_traversal_command, seating, taking, fixed_refusal, item_facts capture, any lexical or model reveal matching, RuntimeEngine.turn or _turn_active, or any provider. (The existing projector calls candidate_matcher._matches_all with an empty command while ranking; that is allowed only because the command is empty.) No code may name a player verb or a story word.

A REFUSED PIECE (stopgap until a repair exists): stop "piece_failure", outcome "rejected", rejected True, turn_after == turn_before, published "" and text "", no second model call, caller state unchanged. Record: the refusals, raw_replies [raw], parsed_reply and draft_prose when the reply parsed, and the one model_calls entry (usable True when the reply parsed). committed_facts, progress, npc_move, deliveries stay empty/false.

RECORD CHANGE: the refusal model in draft_record.py gains `fields: list[str] = []` (strict: only a list of strings). Add must-not tests for it in tests/test_draft_record.py.

EVERY RECORD: line_index as given, piece_index 1, command = the piece, scene and freytag_phase = those at the start, objective_id = the starting scene ID, turn_before = the starting turn_index, quiet_count and stall_count = draft_pacing.quiet_count/stall_count(earlier, starting scene), computed before the piece. model_calls token and latency numbers are 0.
ACCEPTED RECORD ALSO: stop None, outcome "committed", turn_after = turn_before + 1; raw_replies, parsed_reply (a JSON-safe dict of the parsed reply), draft_prose; text == published; about_ids = the IDs that bind_name (against the starting state) gives status "bound" for attempt.about, in order, without duplicates — unknown, hidden and ambiguous names are ignored and never recorded; committed_facts = list of state.turn_records[-1].fact_keys; facts_added / facts_removed = the difference between the facts before and after, each as Fact.model_dump(mode="json"); pressure_event = the finished last_turn_delivery.complication_text is not None, with pressure_source "authored_beat" then, else None; transition_cause "none" if the scene did not change, "timer" if the last turn record has deadline_event_ids, else "forced"; story_complete and ending_latched = the finished story_complete. Set progress_kind from draft_pacing.progress_kind(record, earlier, baseline) and progress = it is not None; npc_move_actor from draft_pacing.npc_move_actor(record, baseline) and npc_move = it is not None. Never compute these another way. baseline: preplay_ids = the entity IDs of the story's world schema (storygame.runtime.world_model.world_schema_for(package).entities), preplay_character_ids = those that are characters, protagonist_id; start_values stays empty (changes are a later task).

SCORER (factory/draft_scorer.py): score two more terms. "accepted": every record has stop None, outcome "committed" and is not line_restored; otherwise fail ("accepted", "not_accepted"). "no_review": no record has review with requested True; otherwise fail ("no_review", "review_required"). With NO records, both are unscored (an unscored term never counts as passed).
ALSO FIX A WRONG TEST: in test_state_bad_examples_have_pairs, the row B01 is backwards. B01 means "grant the reveal but leave the card hidden", so the term must be holder(Michelle's memory card, Kristin): it passes when Kristin holds the card and fails with "wrong_holder" when she does not. Change only what that row needs.

TESTS (tests/test_draft_turn.py; call run_draft_line and use FakeModel; also assert the new scorer terms in tests/test_draft_scorer.py). Write them first. Include an end-to-end T01 test: snapshots "line" and "piece:1" are the payload before the line, "after" the payload after it; score_line(case, records=..., published=..., calls=fake.log, snapshots=..., package=...) must give verdict "pass" with nothing failed or unscored. Include one accepted piece on the second story tests/fixtures/stories/lighthouse-keeper. EVERY rule about what must NOT happen needs its own test that would FAIL ON AN ASSERTION if the code did the forbidden thing. In particular: each unbuilt field is not accepted; unusable replies are not accepted; unsafe prose is not accepted (prose naming a hidden authored thing, e.g. the memory card at the start of continuity-initiative); a refusal and, separately, a transport error change NOTHING in the state (compare whole saved payloads, so that facts, turn, staged cue and handoff, delivered cues, last_turn_delivery and fired events are all covered) and publish nothing; the caller's state is unchanged while the model runs (look from inside the model call); a non-transport exception from the model is not turned into an infrastructure stop; an exception at the end of the turn leaves the state unchanged; a compound line and a finished story never call the model; unbound or hidden about names are never recorded; and each new scorer term fails on its spoiled records and is unscored with no records. Use pytest.raises or plain asserts so failures are assertion failures, not TypeError or IndexError (assert lengths before indexing).

FINISH: run tests/test_draft_turn.py, tests/test_draft_scorer.py, tests/test_draft_record.py and tests/test_architecture_boundaries.py, and ruff on your files. Keep a short NOTES.md in the worktree root. Leave all changes uncommitted.

After your run, an independent check: confirms ownership and that existing tests are unchanged; runs its own cases against the API and record rules above; runs YOUR tests against stand-ins that each break one must-not rule (for example: accept a refused field, change one part of the state on a refusal or transport error, publish on refusal, change the caller's state during the call, turn safety off, never fail a new scorer term) and requires an assertion failure for each; scans the new code for forbidden calls and story words; runs the focused tests within 90 s; and runs ruff.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round22",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "transaction",
            "task_type": "code-feature",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 1500,
            "check_timeout_s": 900,
            "expect_files": ["NOTES.md"],
            "ownership": [
                "storygame/runtime/draft_turn.py",
                "factory/draft_fake_model.py",
                "storygame/runtime/draft_record.py",
                "factory/draft_scorer.py",
                "tests/test_draft_turn.py",
                "tests/test_draft_scorer.py",
                "tests/test_draft_record.py",
                "tests/shard_durations.json",
            ],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/turn/check.sh",
            "verified": "T01 scores pass end to end; every refusal and transport error changes nothing.",
        }
    ],
}

out = Path(__file__).with_name("round22-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
