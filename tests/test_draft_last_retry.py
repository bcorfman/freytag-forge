"""A draft refused twice gets one last prose-only try before the engine's own refusal line."""

from __future__ import annotations

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from tests.refusal_helpers import is_engine_refusal
from tests.story_words import sw
from tests.test_draft_turn import reply, state_for

COMMAND = "Scream at the ceiling until something answers."
BAD_ADDITION = {
    "ref": "new1",
    "name": "answer",
    "kind": "lead",
    "parent": "kitchen",
    "description": "A reply from above.",
}


def _bad(prose: str):
    return reply(prose, attempt={"about": [], "relocates": []}, additions=[BAD_ADDITION])


def _facts(state):
    return sorted(str(fact) for fact in state.facts.asserted if fact.predicate != "story_elapsed_seconds")


def _model(*replies):
    return FakeModel([{"kind": "draft", "piece": 1, "reply": item} for item in replies])


def test_a_draft_refused_twice_gets_one_prose_only_retry():
    good = reply(
        sw("$player.first screams until her throat burns. The ceiling gives nothing back."), additions=[BAD_ADDITION]
    )
    model = _model(_bad(sw("$player.first screams.")), _bad(sw("$player.first screams again.")), good)

    result = run_draft_line(state_for(), COMMAND, model)

    assert result.published.startswith(sw("$player.first screams until her throat burns"))
    assert "That did not work." not in result.published
    assert len(model.requests) == 3


def test_the_last_retry_asks_for_prose_and_attempt_only():
    model = _model(
        _bad(sw("$player.first screams.")),
        _bad(sw("$player.first screams again.")),
        reply(sw("$player.first screams.")),
    )

    run_draft_line(state_for(), COMMAND, model)

    instructions = " ".join(model.requests[2].payload["instructions"]).lower()
    assert "only prose and attempt" in instructions
    assert "concrete obstacle" in instructions


def test_nothing_from_the_last_retry_changes_the_world():
    state = state_for()
    before = _facts(state)
    smuggled = reply(
        sw("$player.first screams. A voice answers from above."),
        additions=[{**BAD_ADDITION, "kind": "thing"}],
        changes=[{"op": "place", "thing": "answer", "to": sw("$player.first"), "by": sw("$player.first")}],
        commitments=[],
    )
    model = _model(_bad(sw("$player.first screams.")), _bad(sw("$player.first screams again.")), smuggled)

    result = run_draft_line(state, COMMAND, model)

    record = result.records[0]
    assert "That did not work." not in result.published
    assert not record.fallback
    assert _facts(state) == before
    assert not any(item.get("name") == "answer" for item in (record.parsed_reply or {}).get("additions", []))


def test_a_third_refusal_still_ends_with_the_engine_line():
    unreadable = {"kind": "draft", "piece": 1, "raw": "not json at all"}
    model = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _bad(sw("$player.first screams."))},
            {"kind": "draft", "piece": 1, "reply": _bad(sw("$player.first screams again."))},
            unreadable,
        ]
    )

    result = run_draft_line(state_for(), COMMAND, model)

    assert result.records[0].fallback
    assert is_engine_refusal(result.published)


def test_a_failed_last_retry_is_recorded_so_the_log_shows_what_happened():
    """Replay 11 showed a fallback with two calls and no trace of the third try."""
    model = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _bad(sw("$player.first screams."))},
            {"kind": "draft", "piece": 1, "reply": _bad(sw("$player.first screams again."))},
            {"kind": "draft", "piece": 1, "raw": "not json at all"},
        ]
    )

    record = run_draft_line(state_for(), COMMAND, model).records[0]

    assert len(record.model_calls) == 3
    assert record.raw_replies[-1] == "not json at all"


def test_a_last_retry_the_model_refuses_to_answer_is_recorded_too():
    model = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _bad(sw("$player.first screams."))},
            {"kind": "draft", "piece": 1, "reply": _bad(sw("$player.first screams again."))},
            {"kind": "error", "piece": 1, "error": "timed out"},
        ]
    )

    record = run_draft_line(state_for(), COMMAND, model).records[0]

    assert len(record.model_calls) == 3
    assert record.model_calls[-1].usable is False


def test_a_clean_first_draft_never_spends_the_extra_call():
    model = _model(reply(sw("$player.first studies the back door.")))

    run_draft_line(state_for(), "Study the back door.", model)

    assert len(model.requests) == 1
