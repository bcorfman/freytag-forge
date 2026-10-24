from pathlib import Path

import pytest

from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import ProposalValidationError
from storygame.runtime.world_model import apply_scene_placements, world_for
from storygame.story_package.loader import load_story_package

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _scene_1c_state() -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = "1C"
    apply_scene_placements(PACKAGE, state.facts, "1C")
    return state


def test_scene_1c_places_the_facility_arrival() -> None:
    state = _scene_1c_state()
    world = world_for(PACKAGE, state.facts)

    assert world.parent("claire") == "freight_terminal"
    assert world.parent("daniel") == "freight_terminal"
    assert world.parent("claire_truck") == "freight_terminal"
    assert "daniel" in world.companions("claire")
    assert "regional_facility" in world.chain("claire_laptop")

    assert world.move("claire", "observation_shaft").ok
    assert world.parent("daniel") == "observation_shaft"

    locations = {location.id: location for location in PACKAGE.world.locations}
    for location_id in (
        "facility_perimeter",
        "janus_archive",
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

    assert world.parent("service_entrance") == "freight_terminal"
    assert not world.move("service_entrance", "claire").ok
    assert "freight_terminal" in world.chain("service_entrance")


def test_scene_1c_declares_the_service_level_area_hierarchy() -> None:
    locations = {location.id: location for location in PACKAGE.world.locations}

    assert locations["service_level"].parent == "freight_terminal"
    assert locations["observation_shaft"].parent == "loading_docks"


def test_scene_1c_can_move_into_the_service_level() -> None:
    state = _scene_1c_state()
    world = world_for(PACKAGE, state.facts)

    assert world.move("claire", "service_level").ok
    assert world.parent("daniel") == "service_level"
    assert "freight_terminal" in world.chain("claire")


def test_scene_1c_narration_allows_related_facility_areas() -> None:
    state = _scene_1c_state()
    proposal = RuntimeEngine(
        state,
        lambda _command: {
            "segments": [
                {
                    "kind": "narration",
                    "text": "Claire and Daniel cross the loading docks toward the observation shaft.",
                }
            ],
            "selected_knowledge_ids": [],
        },
    ).turn("Search the loading docks for a way into the service level.")

    assert proposal.segments[0].text == "Claire and Daniel cross the loading docks toward the observation shaft."


def test_scene_1c_narration_allows_entering_the_service_level() -> None:
    state = _scene_1c_state()
    proposal = RuntimeEngine(
        state,
        lambda _command: {
            "segments": [
                {
                    "kind": "narration",
                    "text": "Claire and Daniel climb down into the service level.",
                }
            ],
            "selected_knowledge_ids": [],
        },
    ).turn("Search the loading docks for a way into the service level.")

    assert proposal.segments[0].text == "Claire and Daniel climb down into the service level."


def test_scene_1c_narration_rejects_a_sibling_facility_area() -> None:
    state = _scene_1c_state()
    with pytest.raises(ProposalValidationError) as caught:
        RuntimeEngine(
            state,
            lambda _command: {
                "segments": [{"kind": "narration", "text": "Claire looks down toward the detention level."}],
                "selected_knowledge_ids": [],
            },
        ).turn("Search the loading docks for a way into the service level.")

    assert caught.value.code == "narration_known_term_leak"


def _neutral_turn(state: RuntimeState) -> None:
    RuntimeEngine(
        state,
        lambda _command: {
            "segments": [{"kind": "narration", "text": "Claire checks the loading docks."}],
            "selected_knowledge_ids": [],
        },
    ).turn("Search the loading docks for guards.")


def test_scene_1c_waits_for_a_supported_incident_outcome_before_2a() -> None:
    state = _scene_1c_state()
    for fact_id in ("facility_proof", "captives_confirmed_alive"):
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))

    for _ in range(8):
        _neutral_turn(state)
    assert state.current_scene_id == "1C"

    state.facts.assert_fact(Fact(predicate="processing_numbers_copied", subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="facility_infiltration_needed", subject="story", value="true"))
    _neutral_turn(state)
    assert state.current_scene_id == "2A"
