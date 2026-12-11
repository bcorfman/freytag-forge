from __future__ import annotations

import re
from pathlib import Path

import pytest

from storygame.runtime.cloudflare import NarrationProviderError
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.reference_resolution import Clarification, ReferenceResult
from storygame.runtime.state import RuntimeSnapshot, RuntimeState
from storygame.runtime.validation import ProposalValidationError
from storygame.story_package.loader import load_story_package
from storygame.story_package.models import scene_entry_texts
from storygame.story_source.lookup import story_text
from tests.story_words import sw
from tests.test_continuity_1c_incident import _facts

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _story_sentence(address: str, index: int) -> str:
    return re.split(r"(?<=[.!?])\s+", story_text(address))[index]


WITHDRAWAL = (
    "The sweep reaches the loading docks. "
    f"{_story_sentence('beat:transfer_withdrawal_1c.say[0].text', 1)} "
    '"We are leaving. Now," he says. '
    f"{_story_sentence('beat:transfer_withdrawal_1c.say[0].text', 4)} "
    f"{_story_sentence('beat:transfer_withdrawal_1c.say[0].text', 5)}"
)
NUDGE = (
    sw("A siren sounds somewhere below. The sweep is coming closer. $theorist.first grabs $player.first's arm. ")
    + '"We are almost out of time," he says. "The service entrance is still open. '
    f"{_story_sentence('beat:transfer_nudge_1c.say[0].text', 5)}"
)
MISS = (
    sw(f'{_story_sentence("beat:transfer_window_1c.say[0].text", 0)} $theorist.first says, "That chance is gone. ')
    + 'We can still try the service entrance. Follow me through it if you want to try. We will have to risk the sweep."'
)
ADVANTAGE_FALLBACKS = (
    sw(
        "$player.first crosses the open dock while the guards' backs are turned and presses her watch into the hooded woman's hand."  # noqa: E501
    ),
    sw("$theorist.first explains the transfer route and opens the service entrance with the $route_clue.noun."),
)
ACTION = sw("$player.first checks the loading docks.")


def _state() -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = "1C"
    state.phase = next(scene.metadata.freytag_phase for scene in PACKAGE.scenes if scene.metadata.scene_id == "1C")
    state._assert_scene_entry_fact("1C")
    state.active_event_ids.update({"SL-1C-A", "SL-1C-B", "SL-1C-C"})
    return state


def _provider(_command: str) -> dict[str, object]:
    return {"segments": [{"kind": "narration", "text": ACTION}]}


def _recovery_provider(_command: str) -> dict[str, object]:
    return {
        "segments": [{"kind": "narration", "text": _story_sentence("claim:k_sl_1c_d_r1.text", 0)}],
        "selected_knowledge_ids": ["k_sl_1c_d_r1"],
    }


def _run_to_turn(state: RuntimeState, turn: int, provider=_provider) -> list[str]:
    engine = RuntimeEngine(state, provider)
    texts: list[str] = []
    while state.turn_index < turn:
        result = engine.turn("Inspect the loading docks for a safe route.")
        texts.extend(segment.text for segment in result.segments)
    return texts


def _withdrawal_segments(state: RuntimeState) -> tuple[str, ...]:
    source = next(scene.metadata for scene in PACKAGE.scenes if scene.metadata.scene_id == "1C")
    target = next(scene.metadata for scene in PACKAGE.scenes if scene.metadata.scene_id == "2A")
    return (
        ACTION,
        WITHDRAWAL,
        source.bridge_text["t_1c_2a"],
        *scene_entry_texts(target, RuntimeEngine._true_facts(state.facts)),
    )


def test_staller_gets_miss_nudge_withdrawal_and_clean_no_advantage_handoff() -> None:
    state = _state()
    engine = RuntimeEngine(state, _provider)
    responses = []
    for _ in range(8):
        responses.append(engine.turn("Inspect the loading docks for a safe route."))

    by_turn = {
        index: tuple(segment.text for segment in response.segments) for index, response in enumerate(responses, 1)
    }
    assert MISS in by_turn[5]
    assert by_turn[6].count(NUDGE) == 1
    assert WITHDRAWAL in by_turn[8]
    assert state.current_scene_id == "2A"
    assert not {
        "service_level_access_known",
        "possible_friend_reached",
        "trust_theorist",
        "terminal_sweep_closing",
    } & _facts(state)
    assert {"facility_proof", "captives_confirmed_alive"} <= _facts(state)
    all_text = " ".join(text for texts in by_turn.values() for text in texts)
    assert not any(fallback in all_text for fallback in ADVANTAGE_FALLBACKS)
    assert by_turn[8] == _withdrawal_segments(state)
    assert by_turn[8].count(WITHDRAWAL) == 1


def test_stall_exit_resume_preserves_action_complication_bridge_and_entry(monkeypatch: pytest.MonkeyPatch) -> None:
    state = _state()
    engine = RuntimeEngine(state, _provider)
    for _ in range(7):
        engine.turn("Inspect the loading docks for a safe route.")

    monkeypatch.setattr(engine.validator, "validate", lambda *_args: ("forced_dependency",))
    pending = engine.turn("Inspect the loading docks for a safe route.")

    assert pending.game_break is not None
    resumed = engine.resolve_break("proceed")
    assert resumed is not None
    assert tuple(segment.text for segment in resumed.segments) == _withdrawal_segments(state)
    assert tuple(segment.text for segment in resumed.segments).count(WITHDRAWAL) == 1
    assert state.current_scene_id == "2A"


@pytest.mark.parametrize("recovery_turn", [6, 7, 8])
def test_recovery_on_deadline_turn_prevents_nudge_or_withdrawal(recovery_turn: int) -> None:
    state = _state()
    engine = RuntimeEngine(state, _provider)
    responses = []
    for _ in range(5):
        responses.append(engine.turn("Inspect the loading docks for a safe route."))
    for _ in range(5, recovery_turn - 1):
        responses.append(engine.turn("Inspect the loading docks for a safe route."))
    recovery = RuntimeEngine(state, _recovery_provider).turn(sw("Follow $theorist.first through the service entrance."))
    responses.append(recovery)

    texts = [segment.text for response in responses for segment in response.segments]
    assert state.current_scene_id == "2A"
    assert texts.count(NUDGE) == (0 if recovery_turn == 6 else 1)
    assert WITHDRAWAL not in texts
    assert "facility_infiltration_needed" in _facts(state)
    assert "terminal_sweep_closing" in _facts(state)


@pytest.mark.parametrize("save_turn", [5, 6])
def test_save_load_after_miss_and_nudge_preserves_stall_exit(save_turn: int) -> None:
    original = _state()
    _run_to_turn(original, save_turn)
    saved = RuntimeSnapshot.model_validate_json(original.snapshot().model_dump_json())
    restored = _state()
    restored.restore_snapshot(saved)
    texts = _run_to_turn(restored, 8)
    assert WITHDRAWAL in texts
    assert restored.current_scene_id == "2A"


def test_rejected_turn_does_not_advance_stall_exit_clock() -> None:
    state = _state()
    before = state.snapshot()

    def rejected(_command: str) -> dict[str, object]:
        return {
            "segments": [{"kind": "narration", "text": sw("$player.first waits.")}],
            "selected_knowledge_ids": ["k_sl_1c_d_r1"],
        }

    with pytest.raises(ProposalValidationError):
        RuntimeEngine(state, rejected).turn(sw("Follow $theorist.first through the service entrance."))
    assert state.snapshot() == before


def test_clarification_does_not_advance_stall_exit_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    state = _state()
    before = state.snapshot()
    clarification = Clarification("Inspect the loading docks.", "docks", (("loading_docks", "docks"),), 0)
    monkeypatch.setattr(
        "storygame.runtime.engine.resolve_references",
        lambda *_args, **_kwargs: ReferenceResult(
            command="Inspect the loading docks.",
            question=clarification,
            outcome="ambiguous",
            original="Inspect the docks.",
            resolutions=(),
        ),
    )

    RuntimeEngine(state, _provider).turn("Inspect the docks.")
    assert state.snapshot() == before


def test_transport_error_does_not_advance_stall_exit_clock() -> None:
    state = _state()
    before = state.snapshot()

    def transport_error(_command: str) -> object:
        raise NarrationProviderError("temporary service failure", error_code="TRANSIENT")

    with pytest.raises(NarrationProviderError):
        RuntimeEngine(state, transport_error).turn("Inspect the loading docks for a safe route.")
    assert state.snapshot() == before
