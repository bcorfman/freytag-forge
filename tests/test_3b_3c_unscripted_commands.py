"""Natural commands in 3B and 3C reach the authored lines; the data case is with the player in 3C."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.world_model import apply_scene_placements, world_for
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


def _first_line(scene: str, command: str) -> str:
    state = state_from_snapshot(PACKAGE, load_entry_snapshot(STORY, scene), STORY)
    return run_draft_line(state, command, _model).published or ""


@pytest.mark.parametrize(
    "command",
    [
        "Open the relief valves.",
        "Open the water-main relief valves.",
        "Turn the red valve wheels.",
    ],
)
def test_3b_valves_open_for_every_natural_way_of_saying_so(command: str) -> None:
    assert "spins the relief valves open" in _first_line("3B", command)


@pytest.mark.parametrize(
    "command",
    [
        "Open the surface gates with my authorization.",
        "Use my gate authorization at the surface controls.",
        "Use my authorization on the surface gates.",
    ],
)
def test_3c_authorization_used_before_the_water_is_handled_is_answered_in_the_story(command: str) -> None:
    assert "Not yet" in _first_line("3C", command)


def test_the_data_case_is_with_player_when_3c_begins_even_if_a_3b_command_left_it_in_the_office() -> None:
    state = state_from_snapshot(PACKAGE, load_entry_snapshot(STORY, "3B"), STORY)
    world_for(PACKAGE, state.facts).place("evidence_case", "executive_office")
    assert world_for(PACKAGE, state.facts).parent("evidence_case") == "executive_office"

    apply_scene_placements(PACKAGE, state.facts, "3C")

    assert world_for(PACKAGE, state.facts).parent("evidence_case") == "player"
