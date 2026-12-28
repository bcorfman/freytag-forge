from __future__ import annotations

from pathlib import Path

import pytest

from storygame.story_package.loader import load_story_package
from storygame.story_source.yamlio import load_document
from tests.scene_harness import authored_handoff, scene_engine
from tests.story_words import sw

ROOT = Path(__file__).parents[1]
STORY = ROOT / "data" / "stories" / "continuity-initiative"
SOURCE = STORY / "source"
PACKAGE = load_story_package(STORY)


def test_the_office_door_the_narration_names_is_a_thing_in_the_world() -> None:
    door = load_document(SOURCE / "catalog.yaml")["items"]["executive_office_door"]
    assert door["fixed"] is True
    assert {"$executive's door", "executive office door"} <= set(door["scoped_aliases"])
    scene = load_document(SOURCE / "scenes" / "3B.yaml")
    assert "executive_office_door" in scene["items"]
    assert scene["placements"]["executive_office_door"]["parent"] == "security_corridors"


def test_every_corridor_reveal_ends_on_an_open_door_the_player_can_try() -> None:
    scene = load_document(SOURCE / "scenes" / "3B.yaml")
    texts = [
        variant["text"]
        for storylet in scene["reveals"]
        if storylet["storylet_id"] == "SL-3B-A"
        for variant in storylet["variants"].values()
        if variant.get("commits", {}).get("human_security_control")
    ]
    assert len(texts) == 3
    for text in texts:
        assert "open a hand's width" in text
        assert "stands unwatched, and" not in text


def test_the_bridge_does_not_repeat_the_first_line_of_3c() -> None:
    scene = load_document(SOURCE / "scenes" / "3B.yaml")
    assert "Water rises through the outer access level" not in scene["exit"]["bridge"]


@pytest.mark.parametrize(
    "command",
    [
        sw("Open $executive.first's door."),
        sw("Go through $executive.first's door."),
        "Swipe my badge at the office door.",
    ],
)
def test_trying_the_open_door_earns_the_arrival_in_the_office(command: str) -> None:
    state, engine = scene_engine(PACKAGE, "3B", true_facts=("human_security_control",))
    handoff = authored_handoff(engine, state, command)
    assert handoff is not None, command
    assert handoff.candidate.id == "k_sl_3b_e_r1", command
