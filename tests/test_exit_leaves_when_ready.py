"""A scene exit may opt in to leaving on the turn it is ready, skipping the minimum-turns floor."""

from __future__ import annotations

from pathlib import Path

from storygame.story_package.loader import load_story_package
from storygame.story_source.c_scene import build_transition
from storygame.story_source.convert_scene import _exit_record
from tests.scene_harness import scene_engine

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
READY = ("transport_route_departure_ready",)


def _exit(**extra: object) -> dict[str, object]:
    return {
        "scene": "1B",
        "exit": {
            "id": "t_1b_1c",
            "to": "1C",
            "priority": 10,
            "when_all": ["transport_route_departure_ready"],
            "needs": [],
            "bridge": "They go.",
            **extra,
        },
    }


def _package_with_flag(flag: bool):
    pacing = PACKAGE.pacing.model_copy(
        update={
            "transitions": tuple(
                transition.model_copy(update={"leaves_when_ready": flag}) if transition.id == "t_1b_1c" else transition
                for transition in PACKAGE.pacing.transitions
            )
        }
    )
    return PACKAGE.model_copy(update={"pacing": pacing})


def _scene_after_wait(flag: bool) -> str:
    package = _package_with_flag(flag)
    state, engine = scene_engine(package, "1B", true_facts=READY, turn_index=2)
    engine.turn("Wait.")
    return state.current_scene_id


def test_the_flag_is_off_unless_the_exit_asks_for_it() -> None:
    assert build_transition(_exit()).leaves_when_ready is False


def test_an_exit_can_ask_to_leave_when_ready() -> None:
    assert build_transition(_exit(leaves_when_ready=True)).leaves_when_ready is True


def test_the_flag_survives_conversion_back_to_a_scene_document() -> None:
    on = _exit_record(build_transition(_exit(leaves_when_ready=True)))
    off = _exit_record(build_transition(_exit()))

    assert on["leaves_when_ready"] is True
    assert "leaves_when_ready" not in off


def test_a_ready_exit_with_the_flag_leaves_before_the_floor() -> None:
    assert _scene_after_wait(True) == "1C"


def test_a_ready_exit_without_the_flag_waits_for_the_floor() -> None:
    assert _scene_after_wait(False) == "1B"
