"""Small 1A story fixes found by the second round of staging playthroughs."""

from __future__ import annotations

import json

import pytest

from tests.story_words import sw
from tests.test_1a_five_run_fixes import IDLE_FACTS, PACKAGE, REVIEW, _parent, _play, _state


def test_the_outside_card_text_reads_right_even_if_the_prose_already_started_inside() -> None:
    state = _state(11, "side_yard", **IDLE_FACTS)

    text = _play(state, "Wait.")

    assert sw("Something clatters inside $friend.first's house.") in text
    assert "goes back in" not in text
    assert sw("By the time $player.first reaches the workstation") in text


def _model_moving_to(name: str):
    def model(request):
        if request.kind == "review":
            return REVIEW
        return json.dumps(
            {
                "prose": sw("$player.first heads out the back door."),
                "attempt": {"about": [], "relocates": []},
                "clarify": [],
                "additions": [],
                "changes": [{"op": "place", "thing": sw("$player.first"), "to": name, "by": sw("$player.first")}],
                "commitments": [],
                "discovery": None,
            }
        )

    return model


@pytest.mark.parametrize("start", ["kitchen", "back_hall"])
@pytest.mark.parametrize("name", ["the back yard", "back yard", "backyard"])
def test_the_back_yard_is_the_side_yard(start: str, name: str) -> None:
    state = _state(2, start)

    _play(state, "Go into the back yard.", _model_moving_to(name))

    assert _parent(state) == "side_yard"


DEMAND_FACTS = {
    "patrol_on_scene": True,
    "patrol_in_house": True,
    "officer_entered_house": True,
    "officer_demanded_card": True,
}


@pytest.mark.parametrize("place", ["kitchen", "side_yard"])
def test_the_demand_departure_is_an_urgent_call_not_a_description_of_her(place: str) -> None:
    state = _state(9, place, **DEMAND_FACTS)

    text = _play(state, "Wait.")

    assert "I'll be back for that" in text
    assert "license number" in text
    assert "description that is hers" not in text
    assert "the patrol pulls away from the curb" in text or "the patrol pulls away" in text


def test_the_officer_checks_player_against_his_list_when_he_walks_in() -> None:
    state = _state(6, "kitchen", patrol_on_scene=True)

    text = _play(state, "Wait.")

    assert "checks her against a printed list" in text
    assert "lets her be" in text


def test_the_officer_walking_in_elsewhere_is_unchanged() -> None:
    state = _state(6, "side_yard", patrol_on_scene=True)

    text = _play(state, "Wait.")

    assert sw("An officer opens $friend.first's front door") in text
    assert "printed list" not in text


@pytest.mark.parametrize("command", ["Turn on my truck radio.", "Listen to the emergency broadcast on my truck radio."])
def test_listening_to_the_radio_finds_the_loop_once_the_warning_is_known(command: str) -> None:
    state = _state(3, "truck_driver_seat", friend_warning_known=True)

    text = _play(state, command)

    assert "word for word" in text


def test_the_radio_stays_plain_before_the_warning() -> None:
    state = _state(3, "truck_driver_seat")

    text = _play(state, "Turn on my truck radio.")

    assert "word for word" not in text


def test_the_exit_bridge_reads_right_whether_or_not_she_already_started_the_truck() -> None:
    scene = next(item for item in PACKAGE.scenes if item.metadata.scene_id == "1A")
    bridge = scene.metadata.bridge_text["t_1a_1b"]

    assert bridge == sw(
        "$player.first heads for the park by the back streets, avoiding checkpoints and emergency patrols."
    )
