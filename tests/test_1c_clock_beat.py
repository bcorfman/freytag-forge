"""1C: a clock beat sits between the second and the last hint, on its own turn."""

from __future__ import annotations

from storygame.runtime.engine import RuntimeEngine
from tests.test_1c_stall_exit import _provider, _state


def _wait_path(turns: int) -> list[str]:
    state = _state()
    engine = RuntimeEngine(state, _provider)
    return [
        " ".join(s.text for s in engine.turn("Inspect the loading docks for a safe route.").segments)
        for _ in range(turns)
    ]


def test_the_clock_beat_comes_after_the_long_shot_and_before_the_last_chance() -> None:
    turns = _wait_path(6)

    assert "Otherwise that door is looking better every minute" in turns[2]
    assert "Kristin, the clock is ticking." in turns[3] and "He points to his watch." in turns[3]
    assert "Last chance, and the engine's loud." in turns[4]
    assert "the ramp door rolls shut" in turns[5]


def test_each_clock_and_hint_line_prints_exactly_once() -> None:
    everything = " ".join(_wait_path(8))

    for line in ("the clock is ticking", "Last chance, and the engine's loud", "Here's a long shot"):
        assert everything.count(line) == 1, line


def test_the_wait_path_still_leaves_for_2a_on_the_withdrawal_turn() -> None:
    state = _state()
    engine = RuntimeEngine(state, _provider)
    turns = [
        " ".join(s.text for s in engine.turn("Inspect the loading docks for a safe route.").segments) for _ in range(8)
    ]

    assert state.current_scene_id == "2A"
    assert "We are leaving. Now" in turns[7]
