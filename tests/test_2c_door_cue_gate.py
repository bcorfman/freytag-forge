"""The notched-plate cue in 2C only prints for a player who holds the bench token."""

from __future__ import annotations

from pathlib import Path

from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
CUE = "three square notches"
EARLIER = ("decision_case_2c", "carts_rolling_2c", "purge_window_2c", "purge_alarm_decided_2c")
FORCED = "works the seam with a thin strip of metal"


def _text(facts: tuple[str, ...], turn_index: int, fired: tuple[str, ...] = ()) -> str:
    state, engine = scene_engine(PACKAGE, "2C", true_facts=facts, turn_index=turn_index)
    state.fired_event_ids.update(EARLIER, fired)
    result = engine.turn("Wait.")
    return " ".join(segment.text for segment in result.segments)


def test_the_cue_prints_for_a_player_who_found_the_bench_token() -> None:
    assert CUE in _text(("case_decided", "bench_clues_recovered"), 5)


def test_the_cue_stays_quiet_without_the_bench_token() -> None:
    assert CUE not in _text(("case_decided",), 5)


def test_theorist_still_forces_the_door_at_turn_eight_without_the_token() -> None:
    assert FORCED in _text(("case_decided",), 7, ("door_cue_decided_2c",))
