"""A command about a person who is in another place gets a located answer, not a model-invented "not here"."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.world_model import apply_world_effects
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
REPLY = json.dumps(
    {
        "prose": "Kristin studies the room.",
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
    """The officer is at the front door, Kristin is in the kitchen: the engine says where he is, no model call."""
    model = _Model()
    result = run_draft_line(_kitchen("patrol_on_scene"), command, model)
    assert model.requests == []
    assert "by the front door" in result.published
    assert "outside" in result.published
    assert "Kristin would have to go to" in result.published
    assert "not here" not in result.published
    assert result.records[-1].committed_facts == []


def test_the_located_answer_does_not_move_kristin_or_the_officer() -> None:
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
    assert any("Reyes" in name or "officer" in name.lower() for name in people), people


@pytest.mark.parametrize(
    "command",
    ["Go outside to the officer.", "Walk out to the officers.", "Head to the front door and find the officer."],
)
def test_a_travel_command_toward_the_officer_is_not_answered_for_the_model(command: str) -> None:
    """A command that moves Kristin is still the model's to narrate."""
    model = _Model()
    run_draft_line(_kitchen("patrol_on_scene"), command, model)
    assert len(model.requests) >= 1


def test_a_command_that_also_names_something_in_the_room_goes_to_the_model() -> None:
    """Showing the officer a thing that is here is not a pure question about a distant person."""
    model = _Model()
    run_draft_line(_kitchen("patrol_on_scene"), "Show the officer the lake photograph.", model)
    assert len(model.requests) >= 1


def test_a_person_a_scene_claim_covers_still_reaches_the_model() -> None:
    """Walt at the gate has an authored opportunity, so asking about him is never short-circuited."""
    model = _Model()
    run_draft_line(_kitchen(), "Talk to Walt Pruitt.", model)
    assert len(model.requests) >= 1
