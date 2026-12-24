"""The prompt-size audit measures a scene from where the player starts it, however many facts it establishes."""

from __future__ import annotations

from pathlib import Path

from storygame.audit_budget import deep_turn_budget
from storygame.story_package.loader import load_story_package

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def test_scene_1a_all_alternates_prompt_is_larger_than_the_one_per_storylet_prompt() -> None:
    # Establishing every alternate asserts the card facts, whose world effect moves the player to the truck.
    # The audit must still measure the scene from the kitchen, so the extra alternates add to the prompt.
    result = deep_turn_budget(PACKAGE, "1A")

    assert result["narration_chars_all_alternates"] > result["narration_chars"]
