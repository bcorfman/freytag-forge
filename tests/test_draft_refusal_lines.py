"""The engine's last-resort refusal is chosen by what kind of action the player tried.

Each line starts the action and stops before it takes effect. It never says a thing is absent, never implies partial
success, and never changes the world.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from storygame.runtime.draft_fallback import fallback_line
from storygame.runtime.draft_refusal import REFUSAL_LINES, verb_class
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
BANNED = re.compile(r"\b(nothing|no|almost|halfway|type|try)\b", re.IGNORECASE)

CLASSES = {
    "Check under the drawer.": "look",
    "Search the kitchen.": "look",
    "Feel along the underside of the desk.": "look",
    "Examine the card.": "look",
    "Take the card.": "take",
    "Pick up the mug.": "take",
    "Grab the phone.": "take",
    "Open the drawer.": "use",
    "Plug the card into my laptop.": "use",
    "Turn on the radio.": "use",
    "Force the drawer.": "force",
    "Break the window.": "force",
    "Pry the drawer open.": "force",
    sw("Ask $friend.first about the card."): "talk",
    "Tell the officer to leave.": "talk",
    "Go to the truck.": "go",
    "Climb the stairs.": "go",
    "Please open the drawer.": "use",
    "I try to take the card.": "take",
    "Wait.": "generic",
    "Dance wildly.": "generic",
    "": "generic",
}


@pytest.mark.parametrize(("command", "expected"), CLASSES.items())
def test_the_verb_class_is_found_from_the_first_verb(command: str, expected: str) -> None:
    assert verb_class(command) == expected


def test_every_class_has_lines_with_and_without_a_thing() -> None:
    for name in ("look", "take", "use", "force", "talk", "go", "generic"):
        assert len(REFUSAL_LINES[name].with_thing) >= 2 - (name == "generic")
        assert REFUSAL_LINES[name].without_thing


def test_no_line_denies_or_hedges() -> None:
    for lines in REFUSAL_LINES.values():
        for text in (*lines.with_thing, lines.without_thing):
            assert BANNED.search(text) is None, text


def _state(turn: int = 3):
    state, _engine = scene_engine(PACKAGE, "1A", true_facts=(), turn_index=turn)
    return state


@pytest.mark.parametrize("command", ["Check under the drawer.", "Take the card.", "Open the drawer.", "Wait."])
def test_the_published_line_follows_the_verb_not_the_old_generic_sentence(command: str) -> None:
    line = fallback_line(_state(), (), command=command)
    assert "That did not work" not in line
    assert line.startswith(sw("$player.first"))
    assert line.endswith(".")


def test_different_verbs_give_different_lines() -> None:
    state = _state()
    lines = {
        fallback_line(state, (), command=c) for c in ("Check under the drawer.", "Open the drawer.", "Go to the truck.")
    }
    assert len(lines) == 3


def test_consecutive_turns_do_not_repeat_the_same_line() -> None:
    first = fallback_line(_state(3), (), command="Check under the drawer.")
    second = fallback_line(_state(4), (), command="Check under the drawer.")
    assert first != second


def test_the_thing_the_player_named_is_not_used_as_the_bearing_thing() -> None:
    state = _state()
    for turn in (3, 4):
        state.turn_index = turn
        assert "phone" not in fallback_line(state, (), command="Take the phone.")


def test_no_command_keeps_a_generic_line() -> None:
    line = fallback_line(_state(), (), command=None)
    assert line.startswith(sw("$player.first"))
    assert "That did not work" not in line


def test_missing_name_and_unfinished_lines_are_unchanged() -> None:
    state = _state()
    assert "unicorn" in fallback_line(state, (), missing_name="unicorn", command="Open the drawer.")
    assert fallback_line(state, (), not_done=True, command="Open the drawer.").startswith("That part was not done.")
