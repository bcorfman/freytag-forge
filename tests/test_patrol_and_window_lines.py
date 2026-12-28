"""Opus's review of the 1A patrol lines and the 2A/2B timed lines (run 2).

The patrol lines must be true wherever $player.first is, the officer must leave the way he came, and the 2A/2B timed
lines must not describe a missed window or an undecided plate after the player has already settled it.
"""

from __future__ import annotations

from pathlib import Path

from storygame.runtime.facts import Fact
from storygame.story_package.loader import load_story_package
from storygame.story_source.yamlio import load_document
from tests.scene_harness import scene_engine
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
SCENES = Path("data/stories/continuity-initiative/source/scenes")


def _beat(scene: str, beat_id: str) -> dict:
    return next(beat for beat in load_document(SCENES / f"{scene}.yaml")["beats"] if beat["id"] == beat_id)


def _has(state, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


def _turn_text(scene: str, facts: tuple[str, ...], turn_index: int, *, fired: tuple[str, ...] = ()) -> str:
    state, engine = scene_engine(PACKAGE, scene, true_facts=facts, turn_index=turn_index)
    state.fired_event_ids.update(fired)
    state.fired_event_ids.update(
        event.id for event in PACKAGE.pacing.events if event.scene_id == scene and event.at_turn < turn_index
    )
    engine._activate_pacing()  # noqa: SLF001 - stage the real cues.
    return " ".join(segment.text for segment in engine.turn("Wait.").segments)


def test_the_returning_patrol_lines_are_true_wherever_player_is() -> None:
    says = _beat("1A", "patrol_returns_1a")["say"]
    assert says[0]["text"] == "Down the street, the patrol car that left is turning back toward $friend's house."
    assert says[1]["text"] == (
        "A second patrol car pulls up outside $friend's house, and the officer's radio answers it with "
        "her truck's license number."
    )
    assert says[2]["text"] == "A federal emergency patrol turns onto $friend's street."
    assert "trailing" not in _beat("1A", "patrol_returns_1a")


def test_the_officer_who_came_in_leaves_by_the_front_door() -> None:
    text = _turn_text("1A", ("patrol_on_scene", "patrol_in_house", "officer_entered_house"), turn_index=9)
    assert "walks out the front door" in text


def test_the_patrol_that_never_came_in_just_pulls_away() -> None:
    text = _turn_text("1A", ("patrol_on_scene",), turn_index=9)
    assert "The patrol pulls away from the curb." in text
    assert "front door" not in text


def test_the_search_line_does_not_claim_the_patrol_is_still_here() -> None:
    text = _beat("1A", "home_search_narrows_1a")["say"][0]["text"]
    assert text == "Other patrols are checking parked vehicles down the block."


def test_a_player_with_access_gets_no_lost_patience_line_and_no_escort_nudge() -> None:
    beat = _beat("2A", "inspection_window_2a")
    assert [entry.get("text") for entry in beat["say"]][1] == (
        "The supervisor glances at his watch and waves them on down the corridor."
    )
    assert beat["say"][0]["when"] == {"restricted_corridor_access": False}
    assert _beat("2A", "inspection_nudge_2a")["when"]["restricted_corridor_access"] is False
    text = _turn_text("2A", ("restricted_corridor_access",), turn_index=4)
    assert "patience ends" not in text
    assert "checks his watch again" not in text
    later = _turn_text("2A", ("restricted_corridor_access", "inspection_window_missed"), turn_index=5)
    assert sw("tells $player.first to prove what is wrong") not in later


def test_the_inspection_window_still_closes_on_a_player_without_access() -> None:
    state, engine = scene_engine(PACKAGE, "2A", true_facts=(), turn_index=4)
    engine._activate_pacing()
    engine.turn("Wait.")
    assert _has(state, "inspection_window_missed")


def test_the_nudge_does_not_keep_the_thumbnail_on_a_plate_that_is_decided() -> None:
    says = _beat("2B", "audit_nudge_2b")["say"]
    assert says[0]["when"] == {"case_taken": True, "theorist_name_kept": False, "theorist_name_erased": False}
    text = _turn_text("2B", ("case_taken", "audit_window_missed", "theorist_name_erased"), turn_index=5)
    assert "thumbnail has not left" not in text
