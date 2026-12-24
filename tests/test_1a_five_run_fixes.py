"""Fixes found by five scripted staging playthroughs of scene 1A.

Idle players got a card-falls line that put an officer at a door he had already left, and left them in the kitchen
"in the truck". "Drive to the park." depended on the model claiming the street-not-clear hold, "Talk to Walt." lost
his clue when the model did not claim it, the placement text said the pages were stacked, and "Call Michelle on my
phone." had no phone to call on.
"""

from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
REVIEW = json.dumps({"discovery_met": "yes", "answers_command": "yes", "changes_match": "yes", "conflicts": []})


def _model(request):
    if request.kind == "review":
        return REVIEW
    return json.dumps(
        {
            "prose": "Kristin waits.",
            "attempt": {"about": [], "relocates": []},
            "clarify": [],
            "additions": [],
            "changes": [],
            "commitments": [],
            "discovery": None,
        }
    )


def _state(turn: int, place: str | None = None, **facts: bool):
    state, engine = scene_engine(PACKAGE, "1A", true_facts=facts, turn_index=turn)
    if place is not None:
        assert world_for(PACKAGE, state.facts).move("player", place).ok
    state.fired_event_ids |= {
        event.id for event in PACKAGE.pacing.events if event.scene_id == "1A" and (event.at_turn or 0) < turn
    }
    engine._activate_pacing()
    return state


def _model_about(name: str):
    def model(request):
        if request.kind == "review":
            return REVIEW
        return json.dumps(
            {
                "prose": "Kristin tries.",
                "attempt": {"about": [name], "relocates": []},
                "clarify": [],
                "additions": [],
                "changes": [],
                "commitments": [],
                "discovery": None,
            }
        )

    return model


def _play(state, command: str, model=_model) -> str:
    return run_draft_line(state, command, model, earlier=[]).published


def _parent(state) -> str:
    return world_for(PACKAGE, state.facts).parent("player")


IDLE_FACTS = {"patrol_departed": True, "home_search_window_narrowing": True}


def test_the_pages_are_strewn_not_stacked() -> None:
    scene = next(item for item in PACKAGE.scenes if item.metadata.scene_id == "1A")
    text = scene.metadata.item_placements["manuscript_pages"].text
    assert "stack" not in text
    assert "strewn" in text


def test_idle_card_falls_names_no_officer_and_puts_kristin_in_the_truck() -> None:
    state = _state(11, **IDLE_FACTS)
    text = _play(state, "Wait.")
    assert "already at the front door" not in text
    assert "runs for her truck" in text
    assert _parent(state) == "truck_driver_seat"


def test_card_falls_from_the_side_yard_goes_back_in_first() -> None:
    state = _state(11, "side_yard", **IDLE_FACTS)
    text = _play(state, "Wait.")
    assert "goes back in" in text
    assert _parent(state) == "truck_driver_seat"


def test_card_unread_default_line_puts_kristin_in_the_truck() -> None:
    state = _state(11, key_evidence_recovered=True, friend_lead_actionable=False, **IDLE_FACTS)
    _play(state, "Wait.")
    assert _parent(state) == "truck_driver_seat"


def test_drive_to_the_park_gets_the_hold_without_the_model_claiming_it() -> None:
    state = _state(8, "truck_driver_seat", friend_lead_actionable=True, patrol_on_scene=True, patrol_in_house=True)
    assert "still at the house" in _play(state, "Drive to the park.")


def test_the_hold_never_competes_with_the_exit_turn() -> None:
    storylet = next(item for item in PACKAGE.storylet_routes.storylets if item.id == "SL-1A-K")
    assert {"fact_id": "patrol_return_pressure", "equals": False} in [
        condition.model_dump() for condition in storylet.activation_conditions
    ]


def test_talk_to_walt_gets_his_clue_without_the_model_claiming_it() -> None:
    state = _state(8, "truck_driver_seat", friend_warning_known=True, patrol_on_scene=True, patrol_in_house=True)
    assert "Near 3:40" in _play(state, "Talk to Walt.")


def test_kristin_has_a_phone_to_call_michelle_on() -> None:
    scene = next(item for item in PACKAGE.scenes if item.metadata.scene_id == "1A")
    assert "player_phone" in scene.metadata.item_placements
    state = _state(3)
    assert _parent(state) == "kitchen"
    world = world_for(PACKAGE, state.facts)
    assert world.parent("player_phone") == "player"


def test_the_calendar_line_waits_for_a_quiet_turn() -> None:
    event = next(item for item in PACKAGE.pacing.events if item.id == "kitchen_walls_after_door_1a")
    assert event.waits_for_quiet_turn is True
