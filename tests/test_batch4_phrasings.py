"""Blind-17 fixes: the waiting man in 1B, the officer at the door in 1A, and Josephine's photograph by one name."""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.facts import Fact
from storygame.story_package.loader import load_story_package
from tests.scene_harness import authored_handoff, scene_engine

STORY = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(STORY)


def _handoff(scene: str, command: str, turn_index: int, *facts: str):
    state, engine = scene_engine(PACKAGE, scene, turn_index=turn_index)
    for predicate in facts:
        state.facts.assert_fact(Fact(predicate=predicate, subject="story", value="true"))
    return authored_handoff(engine, state, command)


@pytest.mark.parametrize(
    "command",
    [
        "Question the waiting man.",
        "Show my memory card to the waiting man.",
        "Follow the waiting man.",
        "Ask the waiting man what he wants.",
        "Talk to the waiting man.",
    ],
)
def test_the_waiting_man_answers_with_a_glance_at_the_bench_not_model_filler(command: str) -> None:
    handoff = _handoff("1B", command, 3)
    assert handoff is not None, command
    assert "bench" in handoff.delivery_text


def test_asking_the_waiting_man_about_josephine_still_gets_the_full_answer() -> None:
    handoff = _handoff("1B", "Ask the waiting man about Josephine.", 3)
    assert handoff is not None and handoff.candidate.id == "k_sl_1b_b_r2"


@pytest.mark.parametrize(
    "command",
    [
        "Answer the federal officer.",
        "Meet the officer.",
        "Answer the front door.",
        "Open the front door for the officer.",
    ],
)
def test_answering_the_officer_before_he_is_in_the_house_gets_the_door_not_a_denial(command: str) -> None:
    handoff = _handoff("1A", command, 6, "patrol_on_scene")
    assert handoff is not None, command
    assert "denial" not in handoff.delivery_text.lower()
    assert "no federal officer" not in handoff.delivery_text.lower()
    assert "door" in handoff.delivery_text


def test_the_photograph_goes_by_one_name_everywhere() -> None:
    names = {item.name for item in PACKAGE.world.items if "photograph" in item.name.casefold()}
    assert "Josephine's photograph" in names
    assert not any("unknown person" in name for name in names)
