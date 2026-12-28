"""3C "Last One Out": answer $antagonist.first, get everyone out, and $friend.first and $player.first split the work."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.facts import Fact
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from storygame.story_source.yamlio import load_document
from tests.scene_harness import authored_handoff
from tests.story_words import sw

STORY = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(STORY)
SCENE = load_document(STORY / "source" / "scenes" / "3C.yaml")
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
BROADCAST_COMMANDS = [
    "Transmit my data case.",
    "Transmit my data case through the national broadcast controls.",
    "Broadcast my data case.",
    "Start the broadcast with my data case.",
    "Connect my data case to the national broadcast controls.",
    "Broadcast my evidence to the independent networks.",
]


def _model(_request: object) -> str:
    return IDLE


def _start():
    return state_from_snapshot(PACKAGE, load_entry_snapshot(STORY, "3C"), STORY)


def _has(state, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


def _say(state, command: str) -> str:
    return run_draft_line(state, command, _model).published or ""


def test_the_entry_carries_antagonist_on_the_air_and_josephines_prompt() -> None:
    entry = SCENE["entry"]

    assert "terrorists" in entry
    assert "Answer him. Everything is in that case." in entry
    assert "antagonist_cuts_in_3c" not in {beat["id"] for beat in SCENE["beats"]}


@pytest.mark.parametrize("command", BROADCAST_COMMANDS)
def test_every_natural_way_of_putting_the_case_on_the_air_is_answered_by_the_story(command: str) -> None:
    state = _start()
    engine = RuntimeEngine(state, lambda _text: {"segments": []})

    claim = authored_handoff(engine, state, command)

    assert claim is not None and claim.candidate.id in {"k_sl_3c_a_r1", "k_sl_3c_a_r2"}


def test_the_best_path_is_four_turns_and_friend_opens_the_gates() -> None:
    state = _start()
    text = [
        _say(state, "Transmit my data case."),
        _say(state, sw("Take the case back from $executive.first.")),
        _say(state, sw("Give $friend.first the gate authorization.")),
        _say(state, "Hold the barrier."),
    ]

    assert _has(state, "truth_no_longer_containable") and _has(state, "executive_captured")
    assert _has(state, "at_barrier_3c")
    assert "maintenance" in text[1] and "knee-deep" in text[1]
    assert _has(state, "gate_authorization_with_friend") and _has(state, "evacuation_complete")
    assert sw("The barrier is $player.first's.") in text[2]
    assert "the gates are mine" not in text[3]
    assert "counts the captives" in text[3]


def test_taking_the_case_moves_player_and_friend_down_to_the_tunnel() -> None:
    state = _start()
    _say(state, "Transmit my data case.")
    _say(state, sw("Take the case back from $executive.first."))
    world = world_for(PACKAGE, state.facts)

    assert world.parent("player") == "maintenance_network"
    assert world.parent("friend") == "maintenance_network"


def test_holding_the_barrier_without_the_handoff_has_friend_take_the_paper() -> None:
    state = _start()
    _say(state, "Transmit my data case.")
    _say(state, sw("Take the case back from $executive.first."))
    text = _say(state, "Hold the barrier.")

    assert "the gates are mine" in text
    assert _has(state, "gate_authorization_with_friend") and _has(state, "evacuation_complete")


def test_an_idle_player_still_leaves_by_turn_seven() -> None:
    state = _start()
    for _ in range(7):
        _say(state, "Wait.")

    assert _has(state, "evacuation_complete")


def test_the_ending_credits_friend_counting_them_out() -> None:
    additions = {add["text"] for add in SCENE["ending"]["additions"]}

    assert any("counted every one of them through out loud" in text for text in additions)
