"""Acceptance: the engine's opening sentence is not said twice."""

import json
from pathlib import Path

import pytest

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import apply_world_effects, world_for
from storygame.story_package.loader import load_story_package

STORY = Path(__file__).resolve().parents[1] / "data" / "stories" / "continuity-initiative"
ADDED = "Claire opens the kitchen cupboard."


def _play(state, command, prose, change):
    reply = {
        "prose": prose,
        "attempt": {"about": [], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [change],
        "commitments": [],
        "discovery": None,
    }
    return run_draft_line(state, command, lambda request: json.dumps(reply)).published


def _card_in_closed_cupboard():
    state = RuntimeState.bootstrap(load_story_package(STORY))
    for fact in ("key_evidence_recovered", "friend_warning_known"):
        state.facts.assert_fact(Fact(predicate=fact, subject="story", value="true"))
    apply_world_effects(state.package, state.facts)
    world = world_for(state.package, state.facts)
    assert world.reveal("key_evidence").ok
    assert world.move("player", "kitchen", by="player").ok
    assert world.move("key_evidence", "player", by="player").ok
    for command, change in (
        ("Open the cupboard.", {"op": "state", "thing": "cupboard", "value": "open", "by": "Claire"}),
        (
            "Put the memory card in the cupboard.",
            {"op": "place", "thing": "memory card", "to": "cupboard", "by": "Claire"},
        ),
        ("Close the cupboard.", {"op": "state", "thing": "cupboard", "value": "closed", "by": "Claire"}),
    ):
        _play(state, command, "Claire does it.", change)
    assert world_for(state.package, state.facts).holder("key_evidence") is None
    return state


def _take(prose):
    state = _card_in_closed_cupboard()
    published = _play(
        state, "Take the memory card.", prose, {"op": "place", "thing": "memory card", "to": "Claire", "by": "Claire"}
    )
    assert world_for(state.package, state.facts).holder("key_evidence") == "player"
    return published


@pytest.mark.parametrize(
    "prose",
    [
        "Claire opens the kitchen cupboard and takes out Josie's memory card.",
        "Claire opens the cupboard. She takes out Josie's memory card.",
        "Opening the kitchen cupboard, Claire takes out Josie's memory card.",
    ],
)
def test_a_reply_that_says_the_opening_gets_no_second_sentence(prose):
    assert _take(prose).startswith(prose)


@pytest.mark.parametrize(
    "prose",
    [
        "Claire takes the memory card.",
        "Claire reaches into the kitchen cupboard and takes out the memory card.",
        "Claire takes the memory card from the open cupboard.",
        "Claire takes the memory card. She opens her hand to look at it.",
    ],
)
def test_a_reply_that_skips_the_opening_still_gets_the_sentence(prose):
    assert _take(prose).startswith(f"{ADDED} {prose}")
