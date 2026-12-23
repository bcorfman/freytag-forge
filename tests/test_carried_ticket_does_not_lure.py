"""The folded ticket the player carries into 3A must not point at a door that no longer matters.

Replay 13 (3A): the ticket's description named "the notched door", so the model invented one on the stair landing and
the player lost four turns on it. The door stays in the 2C delivery text, where it is real.
"""

from __future__ import annotations

from pathlib import Path

from storygame.story_package.loader import load_story_package

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _ticket_description() -> str:
    item = next(item for item in PACKAGE.world.items if item.id == "route_ticket")
    return item.description or ""


def test_the_ticket_description_does_not_name_a_door() -> None:
    description = _ticket_description().casefold()
    assert "notched" not in description
    assert "door" not in description


def test_the_ticket_still_points_to_her_holding_block() -> None:
    assert "holding block" in _ticket_description()


def test_the_door_stays_in_the_2c_delivery_text() -> None:
    root = Path("data/stories/continuity-initiative/source/scenes/2C.yaml")
    assert "notched door" in root.read_text(encoding="utf-8")
