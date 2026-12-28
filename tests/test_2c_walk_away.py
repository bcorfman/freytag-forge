"""Walking away from $executive.first before choosing about the case draws a visible answer in 2C."""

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
WARNING = "Choose, or I choose for you"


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
        sw("Walk away from $executive.first."),
        "Turn and walk away.",
        "Leave the corridor.",
        "Head for the doors.",
        "Run past the guards.",
        sw("Walk past $executive.first."),
        sw("Follow $theorist.first away from $executive.first."),
    ],
)
def test_walking_away_before_choosing_is_stopped_by_guards_and_named(command: str) -> None:
    text = _line(command)

    assert WARNING in text
    assert sw("$executive.first") in text


def test_walking_away_after_the_case_is_decided_is_not_stopped() -> None:
    assert WARNING not in _line(sw("Walk away from $executive.first."), ("case_handed_over", "case_decided"))


def test_the_alarm_names_executive_as_the_one_who_chose() -> None:
    source = (STORY / "source/scenes/2C.yaml").read_text(encoding="utf-8")

    assert '"I chose," $executive says' in source


def test_executive_is_introduced_with_who_she_is_and_what_she_wants() -> None:
    entry = next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == "2C").metadata.entry_text

    assert "wife" in entry
    assert "loose end" in entry
    assert "keeps me alive" in entry
