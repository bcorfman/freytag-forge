"""A thing the player names that exists elsewhere in a reachable place is located, \
never denied.\n\nReplay 10: "Get my laptop from my truck." got "$player.first fi\
nds no laptop here." The laptop is on the truck\'s console, so\nthe refusal now \
says so. Things in unreachable places and hidden things keep the plain "finds no\
 X here" line.\n\
"""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_fallback import fallback_line
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


@pytest.mark.parametrize("name", ["laptop", "my laptop"])
@pytest.mark.parametrize("turn", [10, 11])
def test_a_laptop_in_the_truck_is_located(turn: int, name: str) -> None:
    state, _engine = scene_engine(PACKAGE, "1A", true_facts=("key_evidence_recovered",), turn_index=turn)
    line = fallback_line(state, (), missing_name=name)
    assert sw("center console of $player.first's truck") in line
    assert "finds no" not in line
    assert "looks for the" not in line
    assert "That did not work" not in line


def test_a_hidden_thing_in_this_room_is_still_denied() -> None:
    state, _engine = scene_engine(PACKAGE, "1A", true_facts=(), turn_index=2)
    line = fallback_line(state, (), missing_name="memory card")
    assert "taped" not in line
    assert "drawer" not in line


def test_a_later_scene_thing_is_not_revealed() -> None:
    state, _engine = scene_engine(PACKAGE, "1A", true_facts=(), turn_index=3)
    for name in ("relief valves", "cart of binders", "pump controls"):
        line = fallback_line(state, (), missing_name=name)
        assert name in line
        assert " is " not in line.split(name, 1)[1][:12]


def test_an_unknown_name_keeps_the_plain_line() -> None:
    state, _engine = scene_engine(PACKAGE, "1A", true_facts=(), turn_index=3)
    assert "unicorn" in fallback_line(state, (), missing_name="unicorn")
