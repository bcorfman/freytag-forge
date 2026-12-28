"""A command about a person who is in another place gets a located answer, not a model-invented "not here"."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.world_model import apply_world_effects
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
REPLY = json.dumps(
    {
        "prose": sw("$player.first studies the room."),
        "attempt": {"about": [], "relocates": [], "makes": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
)


class _Model:
    def __init__(self) -> None:
        self.requests: list = []

    def __call__(self, request) -> str:
        self.requests.append(request)
        return REPLY


def _kitchen(*facts: str):
    state, _engine = scene_engine(PACKAGE, "1A", true_facts=facts, turn_index=6)
    apply_world_effects(PACKAGE, state.facts)
    return state


@pytest.mark.parametrize(
    "command",
    [
        "Question the federal officers.",
        "Question the officers.",
        "Question the officer.",
        "Question the patrol officer.",
        "Talk to the officer.",
        "Ask the officers what they want.",
    ],
)
def test_a_command_about_the_officer_outside_is_answered_without_the_model(command: str) -> None:
    """The officer is at the front door, $player.first is in the kitchen: the engine says where he is, no model call."""
    model = _Model()
    result = run_draft_line(_kitchen("patrol_on_scene"), command, model)
    assert model.requests == []
    assert "by the front door" in result.published
    assert "outside" in result.published
    assert sw("$player.first would have to go there to do that.") in result.published
    assert "not here" not in result.published
    assert result.records[-1].committed_facts == []


def test_the_located_answer_does_not_move_player_or_the_officer() -> None:
    """Asking about the officer changes nothing in the world."""
    state = _kitchen("patrol_on_scene")
    run_draft_line(state, "Question the officers.", _Model())
    from storygame.runtime.world_model import world_for

    world = world_for(PACKAGE, state.facts)
    assert world.area("player") == "kitchen"
    assert world.area("officer") == "outside_house"


def test_a_command_about_the_officer_in_the_kitchen_goes_to_the_model() -> None:
    """Once the officer is in the same room the model narrates normally and the officer is in its request."""
    model = _Model()
    run_draft_line(_kitchen("patrol_on_scene", "patrol_in_house"), "Question the officers.", model)
    assert len(model.requests) >= 1
    people = [person["name"] for person in model.requests[0].payload["scene"]["people"]]
    assert any(sw("$officer.last") in name or "officer" in name.lower() for name in people), people


@pytest.mark.parametrize(
    "command",
    ["Go outside to the officer.", "Walk out to the officers.", "Head to the front door and find the officer."],
)
def test_a_travel_command_toward_the_officer_is_not_answered_for_the_model(command: str) -> None:
    """A command that moves $player.first is still the model's to narrate."""
    model = _Model()
    run_draft_line(_kitchen("patrol_on_scene"), command, model)
    assert len(model.requests) >= 1


def test_a_command_that_also_names_something_in_the_room_goes_to_the_model() -> None:
    """Showing the officer a thing that is here is not a pure question about a distant person."""
    model = _Model()
    run_draft_line(_kitchen("patrol_on_scene"), "Show the officer the lake photograph.", model)
    assert len(model.requests) >= 1


def test_a_person_a_scene_claim_covers_still_reaches_the_model() -> None:
    """$neighbor.first at the gate has an authored opportunity, so asking about him is never short-circuited."""
    model = _Model()
    run_draft_line(_kitchen(), sw("Talk to $neighbor.full."), model)
    assert len(model.requests) >= 1


@pytest.mark.parametrize(
    "command",
    [
        "Wave at the officer.",
        "Shout to the officer.",
        "Call out to the patrol officer.",
        "Watch the officer through the window.",
        "Listen to the officers.",
    ],
)
def test_signalling_or_watching_a_distant_person_still_reaches_the_model(command: str) -> None:
    """Only close-contact commands are refused; calling, waving and watching across a distance are the model's."""
    model = _Model()
    run_draft_line(_kitchen("patrol_on_scene"), command, model)
    assert len(model.requests) >= 1


@pytest.mark.parametrize(
    "command",
    ["Question the officer at the front door.", "Question the officers outside.", "Ask the officer outside the house."],
)
def test_words_that_say_where_the_person_is_do_not_defeat_the_located_answer(command: str) -> None:
    """Naming the person's own place or the things at it is not a reason to call the model."""
    model = _Model()
    result = run_draft_line(_kitchen("patrol_on_scene"), command, model)
    assert model.requests == []
    assert "by the front door" in result.published


@pytest.mark.parametrize(
    "command",
    [
        sw("Ask $theorist.first over the radio what he sees."),
        sw("Radio $theorist.first and ask what he sees."),
        "Tell the captives over the speakers to run.",
    ],
)
def test_a_command_through_a_radio_or_speaker_reaches_the_model(command: str) -> None:
    """In the broadcast chamber $theorist.first and the captives are elsewhere, but a radio or speaker reaches them."""
    state, _engine = scene_engine(PACKAGE, "3C", turn_index=3)
    model = _Model()
    run_draft_line(state, command, model)
    assert len(model.requests) >= 1


def test_the_located_answer_calls_an_unnamed_person_by_the_short_name() -> None:
    """The subject is 'The officer', the alias that starts with 'the', not the longest alias."""
    result = run_draft_line(_kitchen("patrol_on_scene"), "Question the officers.", _Model())
    assert result.published.startswith("The officer is outside the house, by the front door.")


def test_people_in_two_places_get_one_clause_each() -> None:
    """When the named people are in different areas the answer says where each one is."""
    from storygame.runtime.draft_fallback import people_elsewhere_line

    state, _engine = scene_engine(PACKAGE, "3C", turn_index=3)
    line = people_elsewhere_line(state, ("captives", "executive"))
    assert "maintenance" in line.casefold()
    assert "office" in line.casefold()


def test_repeating_the_command_varies_the_second_sentence() -> None:
    """Three turns in a row give three different closing sentences."""
    from storygame.runtime.draft_fallback import people_elsewhere_line

    endings = set()
    for turn in (6, 7, 8):
        state = _kitchen("patrol_on_scene")
        state.turn_index = turn
        endings.add(people_elsewhere_line(state, ("officer",)).split("front door.")[-1])
    assert len(endings) == 3
