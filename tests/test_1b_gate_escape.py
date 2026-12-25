"""Once the gate escape has happened, 1B stops saying the pursuit is still on."""

from __future__ import annotations

from pathlib import Path

from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _turn_four_text(facts: tuple[str, ...]) -> str:
    state, engine = scene_engine(PACKAGE, "1B", true_facts=facts, turn_index=3)
    state.fired_event_ids.add("stranger_glances_1b")
    result = engine.turn("Wait.")
    return " ".join(segment.text for segment in result.segments)


def test_the_pursuit_line_prints_while_the_pursuit_is_on() -> None:
    assert "The pursuit is not over." in _turn_four_text(())


def test_the_pursuit_line_stays_quiet_after_the_gate_escape() -> None:
    assert "pursuit is not over" not in _turn_four_text(("park_pursuit_resolved",))
