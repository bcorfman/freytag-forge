"""Hermetic tests for the committed recent-cue evidence bridge."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import ProposalValidationError
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
CARD_REVEAL = "k_sl_1a_b_r0"
POINTER_REVEAL = "k_sl_1a_f_r1"


class _Response:
    def __init__(self, body: object) -> None:
        self.body = json.dumps(body).encode()

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self) -> bytes:
        return self.body


def _state() -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    state.facts.assert_fact(Fact(predicate="back_door_examined", subject="story", value="true"))
    state.active_event_ids.update({"SL-1A-E", "SL-1A-F"})
    return state


def _normal_response(_request: object, **_kwargs: object) -> _Response:
    return _Response(
        {
            "narration": json.dumps(
                {
                    "segments": [{"kind": "narration", "text": sw("$player.first looks at the gap.")}],
                    "selected_knowledge_ids": [],
                }
            )
        }
    )


def _reference_ask(payload: dict[str, object]) -> dict[str, object]:
    user = str(payload["user"])
    command = user.split("COMMAND:\n- ", 1)[1].split("\n", 1)[0]
    if (
        "gap" not in command.casefold()
        and "initials" not in command.casefold()
        and sw("$player.initials.lower") not in command.casefold()
    ):
        return {"reference": {"status": "none"}}
    words = (
        "gap"
        if "gap" in command.casefold()
        else ("initials" if "initials" in command.casefold() else sw("$player.initials.upper"))
    )
    target = next(line.split(":", 1)[0].strip("- ") for line in user.splitlines() if line.startswith("- T"))
    line = next(line.split()[1] for line in user.splitlines() if line.startswith("- E"))
    return {"reference": {"status": "resolved", "words": words, "target": target, "line": line}}


def _has_fact(state: RuntimeState, fact_id: str) -> bool:
    return any(fact.predicate == fact_id and fact.value == "true" for fact in state.facts.asserted)


def _engine(monkeypatch: pytest.MonkeyPatch, state: RuntimeState) -> tuple[RuntimeEngine, CloudflareTurnProvider]:
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", _normal_response)
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn", token="", state=state, reference_ask=_reference_ask
    )
    return RuntimeEngine(state, provider), provider


def _cue_state(monkeypatch: pytest.MonkeyPatch) -> tuple[RuntimeState, RuntimeEngine, CloudflareTurnProvider]:
    monkeypatch.setenv("FREYTAG_SEMANTIC_REVEAL", "0")
    state = _state()
    engine, provider = _engine(monkeypatch, state)
    engine.turn("Open the drawer.")
    engine.turn("Close the drawer.")
    return state, engine, provider


@pytest.mark.parametrize("semantic", ("0", "1"))
@pytest.mark.parametrize("command", ("Search the initials beneath.", sw("Search beneath $player.initials.upper.")))
def test_staged_cue_referent_is_used_by_engine(monkeypatch: pytest.MonkeyPatch, semantic: str, command: str) -> None:
    monkeypatch.setenv("FREYTAG_SEMANTIC_REVEAL", semantic)
    state = _state()
    engine, _provider = _engine(monkeypatch, state)

    first = engine.turn("Go in the house.")
    cue_text = next(item.cue_text for item in PACKAGE.deliveries if item.fact_id == "federal_program_known")
    result = engine.turn(command)

    assert first.selected_knowledge_ids == ()
    assert cue_text in tuple(segment.text for segment in first.segments)
    assert result.selected_knowledge_ids == (CARD_REVEAL,)


def test_accepted_unrelated_turn_expires_cue(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FREYTAG_SEMANTIC_REVEAL", "0")
    state = _state()
    engine, _provider = _engine(monkeypatch, state)

    engine.turn("Go in the house.")
    engine.turn("Read the receipt.")
    result = engine.turn("Search the gap.")

    assert result.selected_knowledge_ids == ()
    assert state.turn_records[-1].reveal_ids == ()


@pytest.mark.nightly
def test_late_scene_cue_survives_saturated_turn_record_ids(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FREYTAG_SEMANTIC_REVEAL", "0")
    state = _state()
    engine, _provider = _engine(monkeypatch, state)
    activate_pacing = engine._activate_pacing
    monkeypatch.setattr(engine, "_activate_pacing", lambda **_kwargs: None)

    for _ in range(30):
        engine.turn("Look around.")

    assert len({record.id for record in state.turn_records[-3:]}) == 1
    state.scene_entered_at_turn = state.turn_index
    monkeypatch.setattr(engine, "_activate_pacing", activate_pacing)

    engine.turn("Open the drawer.")
    engine.turn("Close the drawer.")
    result = engine.turn("Search the gap.")

    assert result.selected_knowledge_ids == (CARD_REVEAL,)
    assert _has_fact(state, "key_evidence_recovered")


def test_transition_record_does_not_provide_recent_cue(monkeypatch: pytest.MonkeyPatch) -> None:
    state, _engine, _provider = _cue_state(monkeypatch)
    state.turn_records[-1] = state.turn_records[-1].model_copy(update={"transition_id": "t_1a_1b"})


def test_scene_entry_turn_does_not_provide_recent_cue(monkeypatch: pytest.MonkeyPatch) -> None:
    state, _engine, _provider = _cue_state(monkeypatch)
    state.scene_entered_at_turn = state.turn_index


def test_rejected_turn_does_not_expire_cue(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FREYTAG_SEMANTIC_REVEAL", "0")
    state = _state()
    rejected = _Response(
        {
            "narration": json.dumps(
                {
                    "segments": [{"kind": "narration", "text": "The memory card is recovered."}],
                    "selected_knowledge_ids": [],
                }
            )
        }
    )
    responses = iter([_normal_response(None), _normal_response(None), rejected, rejected, _normal_response(None)])

    def next_response(_request: object, **_kwargs: object) -> _Response:
        return next(responses)

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", next_response)
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=state,
        reference_ask=_reference_ask,
    )
    engine = RuntimeEngine(state, provider)
    engine.turn("Open the drawer.")
    engine.turn("Close the drawer.")
    record_count = len(state.turn_records)

    with pytest.raises(ProposalValidationError):
        engine.turn("Read the receipt.")

    assert len(state.turn_records) == record_count
    result = engine.turn("Search the gap.")

    assert result.selected_knowledge_ids == (CARD_REVEAL,)


def test_scene_change_expires_cue(monkeypatch: pytest.MonkeyPatch) -> None:
    state, _engine, _provider = _cue_state(monkeypatch)
    target = next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == "1B")
    state.current_scene_id = target.metadata.scene_id
    state.phase = target.metadata.freytag_phase
    state.scene_entered_at_turn = state.turn_index


def test_exact_negatives_keep_their_existing_targets(monkeypatch: pytest.MonkeyPatch) -> None:
    state, engine, _provider = _cue_state(monkeypatch)
    explicit = engine.turn("Search the gap beneath the drawer.")
    assert explicit.selected_knowledge_ids == (CARD_REVEAL,)

    state, engine, _provider = _cue_state(monkeypatch)
    wrong_target = engine.turn("Search the kitchen.")
    assert wrong_target.selected_knowledge_ids == ()
    assert not _has_fact(state, "key_evidence_recovered")


def test_cue_word_does_not_grant_reveal_without_action_evidence(monkeypatch: pytest.MonkeyPatch) -> None:
    _state_value, engine, _provider = _cue_state(monkeypatch)

    result = engine.turn("Smell the gap.")

    assert result.selected_knowledge_ids == ()


def test_snapshot_after_cue_preserves_referent(monkeypatch: pytest.MonkeyPatch) -> None:
    state, _, _provider = _cue_state(monkeypatch)
    snapshot = state.snapshot()
    restored = RuntimeState.bootstrap(PACKAGE)
    restored.restore_snapshot(snapshot)
    engine, _provider = _engine(monkeypatch, restored)

    result = engine.turn("Search the gap.")

    assert result.selected_knowledge_ids == (CARD_REVEAL,)


def test_snapshot_before_cue_has_no_referent(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FREYTAG_SEMANTIC_REVEAL", "0")
    state = _state()
    snapshot = state.snapshot()
    engine, _provider = _engine(monkeypatch, state)
    engine.turn("Open the drawer.")
    restored = RuntimeState.bootstrap(PACKAGE)
    restored.restore_snapshot(snapshot)

    engine, _provider = _engine(monkeypatch, restored)
    result = engine.turn("Search the gap.")

    assert result.selected_knowledge_ids == ()


def test_provider_records_recent_cue_telemetry(monkeypatch: pytest.MonkeyPatch) -> None:
    state, _engine, provider = _cue_state(monkeypatch)

    provider.resolve_turn_reference("Search the gap.")
    provider.assemble_turn_prompt("Search the gap.")

    assert provider.last_reveal_selection["recent_cue_owner"] == "drawer"
