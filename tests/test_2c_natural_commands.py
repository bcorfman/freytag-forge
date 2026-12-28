"""Natural ways of offering the case or using the route ticket in 2C reach the authored lines."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.facts import Fact
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

STORY = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(STORY)
IDLE = json.dumps(
    {
        "prose": sw("$player.first waits and listens."),
        "attempt": {"about": [], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
)


def _model(_request: object) -> str:
    return IDLE


def _line(command: str, facts: tuple[str, ...] = ()) -> str:
    state = state_from_snapshot(PACKAGE, load_entry_snapshot(STORY, "2C"), STORY)
    for fact_id in facts:
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    return run_draft_line(state, command, _model).published or ""


@pytest.mark.parametrize(
    "command",
    [
        sw("Offer my data case to $executive.first in exchange for $friend.first."),
        sw("Give my data case to $executive.first for $friend.first."),
        sw("Hand my data case to $executive.first in return for $friend.first."),
        sw("Trade my data case to $executive.first for $friend.first."),
    ],
)
def test_offering_the_case_for_friend_is_answered_by_the_hand_over(command: str) -> None:
    assert sw("puts the data case into $executive.first's hands") in _line(command)


@pytest.mark.parametrize(
    "command",
    [
        sw("Use $friend.first's route ticket at the notched door."),
        "Use my route ticket at the notched door.",
        "Insert my route ticket into the notched door.",
    ],
)
def test_the_route_ticket_at_the_notched_door_opens_it_with_the_token(command: str) -> None:
    assert "fits the transit token into the plate" in _line(command, ("combined_broadcast_rescue_plan_known",))


@pytest.mark.parametrize(
    "command",
    [
        "Insert my transit token into the notched plate.",
        "Use the transit token on the stair door.",
        "Fit the token to the notched lock.",
    ],
)
def test_the_transit_token_in_the_notched_lock_opens_the_door_without_the_model(command: str) -> None:
    assert "fits the transit token into the plate" in _line(command, ("combined_broadcast_rescue_plan_known",))
