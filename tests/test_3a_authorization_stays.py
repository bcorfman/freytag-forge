"""Handing the one-use authorization to Michelle in 3A never leaves her holding it."""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.facts import Fact
from storygame.runtime.world_model import apply_world_effects, world_for
from storygame.story_package.loader import load_story_package
from tests.test_draft_turn import reply

STORY = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(STORY)
LINE = "pushes it back into Kristin's hand"


def _hand_over(command: str, *, holds_codes: bool = True, moves: bool = True):
    state = state_from_snapshot(PACKAGE, load_entry_snapshot(STORY, "3A"), STORY)
    state.facts.assert_fact(Fact(predicate="friend_reached", subject="story", value="true"))
    if holds_codes:
        state.facts.assert_fact(Fact(predicate="military_override_codes_available", subject="story", value="true"))
        assert not apply_world_effects(PACKAGE, state.facts)
    moved = reply(
        "Kristin hands Michelle the authorization.",
        attempt={"about": ["one-use authorization"], "relocates": []},
        changes=[{"op": "place", "thing": "one-use authorization", "to": "Michelle", "by": "Kristin"}],
    )
    if not moves:
        moved = reply("Kristin gives Michelle a nod.", attempt={"about": [], "relocates": []})
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": moved}])
    result = run_draft_line(state, command, model, earlier=[], line_index=1)
    return state, result


@pytest.mark.parametrize(
    "command",
    [
        "Give Michelle my one-use authorization.",
        "Give the authorization to Michelle.",
        "Hand Michelle the gate authorization.",
    ],
)
def test_giving_michelle_the_authorization_returns_it_to_kristin(command: str) -> None:
    state, result = _hand_over(command)

    assert LINE in result.published
    assert world_for(PACKAGE, state.facts).holder("override_codes") == "player"


def test_giving_michelle_something_else_is_not_this_claim() -> None:
    _state, result = _hand_over("Give Michelle the signal.", moves=False)

    assert LINE not in result.published
