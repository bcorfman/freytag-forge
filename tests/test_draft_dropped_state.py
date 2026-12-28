import json
from pathlib import Path

from storygame.runtime import draft_judge
from storygame.runtime.contracts import NarrationSegment, ResolvedTurnProposal
from storygame.runtime.draft_changes import apply_changes
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_judge import listed_text_in
from storygame.runtime.draft_repair import repair_payload
from storygame.runtime.draft_reply import Change, parse_draft_reply
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.narration_safety import NarrationSafetyValidator
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import ProposalValidationError
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _state() -> RuntimeState:
    return RuntimeState.bootstrap(PACKAGE)


def _change(op: str = "state", *, thing: str = "back door", value: str = "open") -> dict[str, str]:
    return {"op": op, "thing": thing, "value": value, "by": sw("$player.first")}


def _parsed_change(**kwargs):
    return parse_draft_reply(
        json.dumps(_reply(sw("$player.first looks around the kitchen."), (_change(**kwargs),)))
    ).changes[0]


def _reply(prose: str, changes: tuple[dict[str, str], ...] = ()) -> dict:
    return {
        "prose": prose,
        "attempt": {"about": ["kitchen"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": list(changes),
        "commitments": [],
        "discovery": None,
    }


def test_a_state_change_on_an_unknown_name_is_dropped() -> None:
    state = _state()

    result = apply_changes(state, (_parsed_change(thing="cooling water pressure", value="failing"),))

    assert result.refusals == ()
    assert result.dropped_changes == (
        {"op": "state", "thing": "cooling water pressure", "value": "failing", "reason": "unknown_thing"},
    )


def test_an_undeclared_state_value_is_dropped() -> None:
    state = _state()

    result = apply_changes(state, (_parsed_change(value="failing"),))

    assert result.refusals == ()
    assert result.dropped_changes == (
        {"op": "state", "thing": "back door", "value": "failing", "reason": "undeclared_value"},
    )


def test_an_unknown_place_change_keeps_its_refusal() -> None:
    state = _state()

    result = apply_changes(
        state,
        (Change("place", "cooling water pressure", sw("$player.first"), "kitchen", None, None),),
    )

    assert result.dropped_changes == ()
    assert result.refusals == ({"step": 7, "code": "name_not_available", "fields": ["changes.0.thing"]},)


def test_a_missing_state_value_is_dropped(monkeypatch) -> None:
    state = _state()
    world = world_for(state.package, state.facts)
    original = type(world).axis_for_value
    seen_values = []

    def spy_axis_for_value(instance, thing, value):
        seen_values.append(value)
        return original(instance, thing, value)

    monkeypatch.setattr(type(world), "axis_for_value", spy_axis_for_value)

    result = apply_changes(state, (Change("state", "back door", sw("$player.first"), None, None, None),))

    assert result.refusals == ()
    assert seen_values[-1] == ""
    assert result.dropped_changes == (
        {"op": "state", "thing": "back door", "value": None, "reason": "undeclared_value"},
    )


def test_a_dropped_state_change_needs_no_repair_call() -> None:
    state = _state()
    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": _reply(
                    sw("$player.first looks around the kitchen."),
                    (_change(thing="cooling water pressure", value="failing"),),
                ),
            }
        ]
    )

    result = run_draft_line(state, "Look around the kitchen.", fake)

    assert result.published == sw("$player.first looks around the kitchen.")
    assert len(fake.log) == 1
    assert result.records[0].dropped_changes[0].reason == "unknown_thing"


def test_a_valid_state_change_still_applies() -> None:
    state = _state()
    assert world_for(state.package, state.facts).move("player", "back_hall").ok

    result = apply_changes(state, (_parsed_change(),))

    assert result.refusals == ()
    assert result.dropped_changes == ()
    assert (
        world_for(state.package, state.facts).axis_values(
            world_for(state.package, state.facts).matching_ids_loose("back door")[0]
        )["open"]
        == "open"
    )


def test_a_blocked_phrase_shown_in_things_is_allowed() -> None:
    state = _state()
    proposal = ResolvedTurnProposal(
        segments=(NarrationSegment(kind="narration", text="The emergency broadcasts crackle."),)
    )
    engine = RuntimeEngine(state, lambda _request: proposal)

    NarrationSafetyValidator().validate(
        state,
        state,
        proposal,
        engine.projector,
        "",
        listed_names=("The emergency broadcasts are active.",),
    )


def test_listed_text_in_includes_nested_thing_and_place_text() -> None:
    payload = {
        "scene": {
            "things": [{"name": "wrist tags", "description": "same transfer date, already past"}],
            "people": [{"name": sw("$player.first")}],
        },
        "PLACES": {"loading dock": {"description": "the emergency broadcasts are active"}},
    }

    listed = listed_text_in(payload)

    assert "wrist tags" in listed
    assert sw("$player.first") in listed
    assert "same transfer date, already past" in listed
    assert "the emergency broadcasts are active" in listed


def test_a_listed_entity_name_is_allowed() -> None:
    state = _state()
    proposal = ResolvedTurnProposal(segments=(NarrationSegment(kind="narration", text="The wrist tags glint."),))
    engine = RuntimeEngine(state, lambda _request: proposal)

    try:
        NarrationSafetyValidator().validate(state, state, proposal, engine.projector, "")
    except ProposalValidationError as error:
        assert error.code == "narration_known_term_leak"
    else:
        raise AssertionError("unlisted entity name was accepted")

    NarrationSafetyValidator().validate(state, state, proposal, engine.projector, "", listed_names=("wrist tags",))


def test_a_blocked_phrase_not_in_the_request_is_still_refused() -> None:
    state = _state()
    proposal = ResolvedTurnProposal(
        segments=(NarrationSegment(kind="narration", text="The emergency broadcasts crackle."),)
    )
    engine = RuntimeEngine(state, lambda _request: proposal)

    try:
        NarrationSafetyValidator().validate(state, state, proposal, engine.projector, "")
    except ProposalValidationError as error:
        assert error.code == "narration_known_term_leak"
    else:
        raise AssertionError("unlisted blocked phrase was accepted")


def test_the_repair_names_the_blocked_words() -> None:
    state = _state()
    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": _reply(sw("$player.first hears the emergency broadcasts.")),
            },
            {"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first looks around the kitchen."))},
        ]
    )

    run_draft_line(state, "Look around the kitchen.", fake)

    assert fake.log[1]["payload"]["repair"]["problems"] == [
        {"field": "prose", "problem": 'Do not write "emergency broadcasts".'}
    ]


def test_repair_uses_the_generic_reason_without_a_blocked_term() -> None:
    payload = repair_payload(
        {"instructions": []},
        previous_reply="draft",
        refusals=[{"step": 10, "code": "narration_known_term_leak", "fields": ["prose"]}],
    )

    assert payload["repair"]["problems"] == [
        {"field": "prose", "problem": "The prose says something it may not say here."}
    ]


def test_repair_only_names_terms_for_narration_leaks() -> None:
    payload = repair_payload(
        {"instructions": []},
        previous_reply="draft",
        refusals=[{"step": 7, "code": "name_not_available", "fields": ["prose"], "term": "secret"}],
    )

    assert payload["repair"]["problems"] == [{"field": "prose", "problem": "That name is not available."}]


def test_narration_safety_without_a_code_uses_the_fallback(monkeypatch) -> None:
    original_validated_proposal = draft_judge._validated_proposal
    calls = 0

    def raise_uncoded_error(*_args, **_kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise ProposalValidationError("uncoded narration failure", term="secret")
        return original_validated_proposal(*_args, **_kwargs)

    monkeypatch.setattr(draft_judge, "_validated_proposal", raise_uncoded_error)
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first looks around the kitchen."))},
            {"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first looks around the kitchen."))},
        ]
    )

    result = run_draft_line(_state(), "Look around the kitchen.", fake)

    assert result.records[0].refusals[0].code == "narration_safety"
