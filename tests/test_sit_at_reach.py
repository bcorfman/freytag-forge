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


def _capture(state: RuntimeState, answer: bool | None):
    provider = build_capture_provider(state)
    provider.observe_automatically = True
    requested: list[str] = []

    def ask(_state: object, questions: dict[str, object]) -> dict[str, dict[str, float]]:
        requested.extend(key.split(":", 1)[0] for key in questions)
        return {
            key: {"noul": 1.0 if answer else 0.0}
            for key in questions
            if key.split(":", 1)[0] == "sits_at_thing" and answer is not None
        }

    return provider, WorldCapture(provider, ask, fixed_refusal=True, engine_refusal=True), requested


def _state_in_back_hall() -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    world = world_for(PACKAGE, state.facts)
    assert world.move("player", "back_hall").ok
    return state


def test_sitting_at_reachable_workstation_updates_world_and_prompt() -> None:
    state = _state_in_back_hall()
    provider, capture, _requested = _capture(state, True)

    record = capture.before_turn("Sit down at the workstation.")
    world = world_for(PACKAGE, state.facts)
    prompt = provider.assemble_turn_prompt("Sit down at the workstation.")
    narrator_prompt = provider._section_user_prompt(prompt["context"])

    assert world.parent("player") == "workstation_chair"
    assert world.current_seat("player") == "workstation_chair"
    assert record["sitting_steps"] == [
        sw("$player set the wooden chair upright."),
        sw("$player sat down in the wooden chair."),
    ]
    assert "Just before this:" in narrator_prompt


def test_sitting_at_workstation_from_kitchen_still_updates_world() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    provider, capture, _requested = _capture(state, True)

    record = capture.before_turn("Sit down at the workstation.")
    world = world_for(PACKAGE, state.facts)

    assert world.parent("player") == "workstation_chair"
    assert world.current_seat("player") == "workstation_chair"
    assert record["sitting_steps"] == [
        sw("$player set the wooden chair upright."),
        sw("$player sat down in the wooden chair."),
    ]


def test_sitting_question_is_prefetched_from_back_hall() -> None:
    state = _state_in_back_hall()
    _provider, capture, requested = _capture(state, True)

    capture.before_turn("Sit down at the workstation.")

    assert "sits_at_thing" in requested


def test_command_naming_no_thing_in_scene_does_not_ask_sitting_question() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    _provider, capture, requested = _capture(state, True)

    capture.before_turn("Sit down at the moon.")

    assert "sits_at_thing" not in requested


def test_false_sitting_answer_from_back_hall_keeps_kristin_unseated() -> None:
    state = _state_in_back_hall()
    _provider, capture, _requested = _capture(state, False)

    capture.before_turn("Sit down at the workstation.")
    world = world_for(PACKAGE, state.facts)

    assert world.parent("player") == "back_hall"
    assert world.area("player") == "back_hall"
    assert world.current_seat("player") is None
