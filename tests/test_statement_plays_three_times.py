"""The emergency statement plays three times without being asked for, then becomes background noise."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
REPLY = json.dumps({"prose": "She waits.", "attempt": {"about": [], "relocates": []}})
CLOSING = "ran out of it a few passes ago"


def _wait(state, turns: int) -> list[str]:
    return [run_draft_line(state, "Wait.", lambda _request: REPLY).published for _ in range(turns)]


def test_the_whole_statement_plays_once_on_the_street() -> None:
    texts = _wait(RuntimeState.bootstrap(PACKAGE), 4)
    assert "Attention, Los Angeles residents." in texts[1]
    assert sum("Attention, Los Angeles residents." in text for text in texts) == 1


@pytest.mark.parametrize("facts", [(), ("theorist_identified",), ("card_returned_1a", "officer_along")])
def test_the_park_plays_it_again_and_then_lets_it_fade(facts) -> None:
    state, _ = scene_engine(PACKAGE, "1B", true_facts=facts)
    texts = _wait(state, 3)
    assert "starts the emergency statement again" in texts[0]
    assert CLOSING in texts[1]
    assert sum(CLOSING in text for text in texts) == 1


@pytest.mark.parametrize("scene", ["3A", "3B"])
def test_the_tea_is_explained_once(scene) -> None:
    state, _ = scene_engine(PACKAGE, scene, true_facts=("friend_reached",))
    assert sum("It was the tea" in text for text in _wait(state, 5)) == 1
