"""The 1A exit tells the truth about the officer who is still blocking the door.\n\
\nFull-run review (1A commands 10 to 14): $officer.full demanded the card and st\
ood between $player.first and the door, yet the\ncard-reading cue said she "gets\
 to the truck before the patrol comes back" and the patrol-returns cue announced\
 a\npatrol turning onto the street while he was still inside.\n\
"""

from __future__ import annotations

from pathlib import Path

from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
BLOCKED = (
    "key_evidence_recovered",
    "card_challenged",
    "officer_demanded_card",
    "patrol_in_house",
    "patrol_on_scene",
    "player_marked_by_patrol",
)
FREE = ("key_evidence_recovered", "patrol_departed")


def _published(true_facts: tuple[str, ...], turn_index: int, turns: int) -> str:
    _state, engine = scene_engine(PACKAGE, "1A", true_facts=true_facts, turn_index=turn_index)
    engine._activate_pacing()  # noqa: SLF001 - stage the real cues.
    texts = []
    for _ in range(turns):
        texts.extend(segment.text for segment in engine.turn("Wait.").segments)
    return " ".join(texts)


def test_a_player_blocked_by_the_officer_slips_past_him_to_the_truck() -> None:
    text = _published(BLOCKED, turn_index=11, turns=1)
    assert "sidesteps" in text
    assert "before the patrol comes back" not in text


def test_a_player_who_is_free_still_reaches_the_truck_before_the_patrol() -> None:
    text = _published(FREE, turn_index=11, turns=1)
    assert "She gets to the truck before the patrol comes back" in text


def test_the_patrol_does_not_turn_onto_the_street_while_the_officer_is_inside() -> None:
    text = _published(BLOCKED, turn_index=11, turns=2)
    assert "turns onto" not in text


def test_the_patrol_still_returns_once_the_house_is_empty() -> None:
    text = _published(FREE, turn_index=11, turns=2)
    assert "the patrol car that left is turning back toward" in text
