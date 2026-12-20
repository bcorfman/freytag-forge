from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.capture import WorldCapture, build_capture_provider
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


@pytest.fixture(autouse=True)
def fake_worker_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "https://w.example")


def _capture(state: RuntimeState, answers: dict[str, bool | None]):
    provider = build_capture_provider(state)
    provider.observe_automatically = True
    requested: list[str] = []

    def ask(_state: object, questions: dict[str, object]) -> dict[str, dict[str, float]]:
        requested.extend(key.split(":", 1)[0] for key in questions)
        return {
            key: {"noul": 1.0 if answers.get(key.split(":", 1)[0]) else 0.0}
            for key in questions
            if answers.get(key.split(":", 1)[0]) is not None
        }

    return provider, WorldCapture(provider, ask, fixed_refusal=True, engine_refusal=True), requested


def test_sitting_at_workstation_updates_world_and_record() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    provider, capture, _requested = _capture(state, {"sits_at_thing": True})

    record = capture.before_turn("Sit down at the workstation.")
    world = world_for(PACKAGE, state.facts)

    assert world.parent("player") == "workstation_chair"
    assert world.current_seat("player") == "workstation_chair"
    assert "upright" in world.axis_values("workstation_chair").values()
    assert record["steps"] == [
        sw("$player set the wooden chair upright."),
        sw("$player sat down in the wooden chair."),
    ]

    assert sw("$player.first stays sitting in the wooden chair.") in provider._system_prompt(opening=False)


def test_examine_after_sitting_keeps_kristin_seated_without_sitting_question() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    provider, capture, requested = _capture(state, {"sits_at_thing": True})
    capture.before_turn("Sit down at the workstation.")
    requested.clear()

    capture.before_turn("Examine the drawer.")
    world = world_for(PACKAGE, state.facts)

    assert world.current_seat("player") == "workstation_chair"
    assert "sits_at_thing" not in requested


def test_false_sitting_answer_does_not_move_kristin() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    _provider, capture, _requested = _capture(state, {"sits_at_thing": False})

    record = capture.before_turn("Sit down at the workstation.")
    world = world_for(PACKAGE, state.facts)

    assert world.area("player") == "kitchen"
    assert world.current_seat("player") is None
    assert record["steps"] == []


def test_command_without_seat_does_not_ask_sitting_question() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    _provider, capture, requested = _capture(state, {"sits_at_thing": True})

    capture.before_turn("Examine the drawer.")

    assert "sits_at_thing" not in requested
