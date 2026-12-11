from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.engine import RuntimeEngine
from storygame.story_package.loader import load_story_package
from storygame.story_source.lookup import story_text
from tests.story_words import sw
from tests.test_continuity_1c_incident import _facts, _state

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _provider(command: str) -> dict[str, object]:
    return {"segments": [{"kind": "narration", "text": f"The action is noted: {command}"}]}


def _claim_provider(knowledge_id: str, command: str) -> dict[str, object]:
    return {
        "segments": [{"kind": "narration", "text": story_text(f"claim:{knowledge_id}.text", package=PACKAGE)}],
        "selected_knowledge_ids": [knowledge_id],
    }


def _arrival_text() -> str:
    return sw(story_text("beat:van_arrives_1c.say[0].text", package=PACKAGE))


def test_waiting_player_gets_the_full_1c_clock() -> None:
    state = _state()
    engine = RuntimeEngine(state, _provider)
    turns = [engine.turn("Watch the loading docks.") for _ in range(8)]
    by_turn = {index: [segment.text for segment in result.segments] for index, result in enumerate(turns, 1)}

    assert _arrival_text() in by_turn[2]
    assert "The van's driver starts the engine for the drive out." in " ".join(by_turn[4])
    assert "That chance is gone." in " ".join(by_turn[5])
    assert "A siren sounds somewhere below." in " ".join(by_turn[6])
    assert "The sweep reaches the loading docks." in " ".join(by_turn[8])
    assert state.current_scene_id == "2A"


def test_watching_the_ramp_twice_still_gets_the_turn_two_arrival() -> None:
    state = _state()
    engine = RuntimeEngine(state, _provider)

    engine.turn("Watch the ramp.")
    result = engine.turn("Watch the ramp.")

    assert _arrival_text() in {segment.text for segment in result.segments}


def test_loading_docks_inspection_prevents_the_automatic_arrival() -> None:
    state = _state()
    calls = 0

    def provider(command: str) -> dict[str, object]:
        nonlocal calls
        calls += 1
        if calls == 1:
            return _claim_provider("k_sl_1c_a_r1", command)
        if calls == 2:
            return _claim_provider("k_sl_1c_b_r1", command)
        return _provider(command)

    engine = RuntimeEngine(state, provider)
    engine.turn("Inspect signs of activity at the loading docks.")
    result = engine.turn("Watch the loading docks.")

    assert "facility_proof" in _facts(state)
    assert _arrival_text() not in {segment.text for segment in result.segments}


def test_inspection_then_waiting_sees_arrival_on_turn_three() -> None:
    state = _state()

    def provider(command: str) -> dict[str, object]:
        if command == "Inspect signs of activity at the loading docks.":
            return _claim_provider("k_sl_1c_a_r1", command)
        return _provider(command)

    engine = RuntimeEngine(state, provider)
    engine.turn("Inspect signs of activity at the loading docks.")
    turn_two = engine.turn("Watch the loading docks.")
    turn_three = engine.turn("Watch the loading docks.")

    assert _arrival_text() not in {segment.text for segment in turn_two.segments}
    assert _arrival_text() in {segment.text for segment in turn_three.segments}


def test_reaching_at_turn_five_beats_the_door_and_reaching_after_door_is_rejected() -> None:
    state = _state()

    def provider(command: str) -> dict[str, object]:
        if "hooded woman" in command.casefold():
            return _claim_provider("k_sl_1c_c_reach_her", command)
        return _provider(command)

    engine = RuntimeEngine(state, provider)
    for _ in range(4):
        engine.turn("Watch the ramp.")
    reached = engine.turn("Reach the hooded woman and give her my watch.")

    reached_text = " ".join(segment.text for segment in reached.segments)
    assert "That chance is gone." not in reached_text
    assert state.current_scene_id == "2A"

    state = _state()
    engine = RuntimeEngine(state, _provider)
    for _ in range(5):
        engine.turn("Watch the ramp.")

    with pytest.raises(Exception, match="not eligible"):
        RuntimeEngine(state, lambda command: _claim_provider("k_sl_1c_c_reach_her", command)).turn(
            "Reach the hooded woman and give her my watch."
        )
