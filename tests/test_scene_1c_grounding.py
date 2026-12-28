from pathlib import Path

import pytest

from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import ProposalValidationError
from storygame.runtime.world_model import apply_scene_placements, world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _scene_1c_state() -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = "1C"
    apply_scene_placements(PACKAGE, state.facts, "1C")
    return state


def test_scene_1c_places_the_facility_arrival() -> None:
    state = _scene_1c_state()
    world = world_for(PACKAGE, state.facts)

    assert world.parent("player") == "freight_terminal"
    assert world.parent("theorist") == "freight_terminal"
    assert world.parent("player_truck") == "freight_terminal"
    assert "theorist" in world.companions("player")
    assert "regional_facility" in world.chain("player_laptop")

    assert world.move("player", "loading_docks").ok
    assert world.parent("theorist") == "loading_docks"

    locations = {location.id: location for location in PACKAGE.world.locations}
    for location_id in (
        "facility_perimeter",
        "secret_system_archive",
        "purge_chamber",
        "detention_level",
        "broadcast_relay",
        "facility_escape",
        "freight_terminal",
    ):
        assert locations[location_id].parent == "regional_facility"


def test_scene_1c_declares_the_service_entrance() -> None:
    state = _scene_1c_state()
    world = world_for(PACKAGE, state.facts)

    assert world.parent("service_entrance") == "loading_docks"
    assert not world.move("service_entrance", "player").ok
    assert "loading_docks" in world.chain("service_entrance")


def test_scene_1c_declares_the_service_level_area_hierarchy() -> None:
    locations = {location.id: location for location in PACKAGE.world.locations}

    assert locations["service_level"].parent == "freight_terminal"
    assert locations["dock_ramp"].parent == "loading_docks"


def test_scene_1c_narration_allows_related_facility_areas() -> None:
    state = _scene_1c_state()
    proposal = RuntimeEngine(
        state,
        lambda _command: {
            "segments": [
                {
                    "kind": "narration",
                    "text": sw("$player.first and $theorist.first cross the loading docks toward the dock ramp."),
                }
            ],
            "selected_knowledge_ids": [],
        },
    ).turn("Search the loading docks for a way into the service level.")

    assert proposal.segments[0].text == sw(
        "$player.first and $theorist.first cross the loading docks toward the dock ramp."
    )


def test_scene_1c_narration_allows_entering_the_service_level() -> None:
    state = _scene_1c_state()
    proposal = RuntimeEngine(
        state,
        lambda _command: {
            "segments": [
                {
                    "kind": "narration",
                    "text": sw("$player.first and $theorist.first climb down into the service level."),
                }
            ],
            "selected_knowledge_ids": [],
        },
    ).turn("Search the loading docks for a way into the service level.")

    assert proposal.segments[0].text == sw("$player.first and $theorist.first climb down into the service level.")


def test_scene_1c_narration_rejects_a_sibling_facility_area() -> None:
    state = _scene_1c_state()
    with pytest.raises(ProposalValidationError) as caught:
        RuntimeEngine(
            state,
            lambda _command: {
                "segments": [{"kind": "narration", "text": sw("$player.first looks down toward the detention level.")}],
                "selected_knowledge_ids": [],
            },
        ).turn("Search the loading docks for a way into the service level.")

    assert caught.value.code == "narration_known_term_leak"


def _neutral_turn(state: RuntimeState) -> None:
    RuntimeEngine(
        state,
        lambda _command: {
            "segments": [{"kind": "narration", "text": sw("$player.first checks the loading docks.")}],
            "selected_knowledge_ids": [],
        },
    ).turn("Search the loading docks for guards.")


def test_scene_1c_withdrawal_reaches_2a_without_supported_advantage() -> None:
    state = _scene_1c_state()
    for fact_id in ("facility_proof", "captives_confirmed_alive"):
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))

    for _ in range(8):
        _neutral_turn(state)
    assert state.current_scene_id == "2A"
    assert "facility_infiltration_needed" in {
        fact.predicate for fact in state.facts.asserted if fact.subject == "story" and fact.value == "true"
    }

    assert state.current_scene_id == "2A"
