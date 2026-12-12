from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.step4_proofs import _reply, _review_reply
from storygame.runtime.world_model import world_for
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


def test_inspection_then_waiting_sees_arrival_on_turn_two() -> None:
    state = _state()

    def provider(command: str) -> dict[str, object]:
        if command == "Inspect signs of activity at the loading docks.":
            return _claim_provider("k_sl_1c_a_r1", command)
        return _provider(command)

    engine = RuntimeEngine(state, provider)
    engine.turn("Inspect signs of activity at the loading docks.")
    turn_two = engine.turn("Watch the loading docks.")

    assert _arrival_text() in {segment.text for segment in turn_two.segments}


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


def test_hooded_woman_reach_is_accepted_from_a_real_model_reply() -> None:
    root = Path("data/stories/continuity-initiative")
    state = state_from_snapshot(PACKAGE, load_entry_snapshot(root, "1C"), root)

    def play(line: str, line_index: int):
        def model(request):
            if request.kind == "review":
                return _review_reply(discovery=True)
            if line_index == 3:
                opportunities = request.payload.get("OPPORTUNITIES") or request.payload.get("opportunities") or []
                discovery = next(
                    opportunity["handle"]
                    for opportunity in opportunities
                    if "hooded woman" in opportunity.get("earn_when", "").casefold()
                )
                return _reply(
                    prose="Kristin crosses to the hooded woman and presses her watch into the woman's hand.",
                    about=["hooded woman", "Kristin's watch"],
                    relocates=["Kristin's watch"],
                    changes=[{"op": "place", "thing": "Kristin's watch", "to": "hooded woman", "by": "Kristin"}],
                    discovery=discovery,
                )
            return _reply(prose="Kristin waits.")

        return run_draft_line(state, line, model, line_index=line_index)

    play("Wait.", 1)
    play("Wait.", 2)
    assert world_for(state.package, state.facts).move("player", "dock_ramp", by="player").ok
    result = play("Give the hooded woman my watch.", 3)

    record = result.records[-1]
    assert all(refusal.code != "name_not_available" for refusal in record.refusals)
    assert record.stop is None
    assert state.current_scene_id == "2A"
    assert world_for(state.package, state.facts).parent("player_watch") == "hooded_woman"
