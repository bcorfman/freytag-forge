from __future__ import annotations

from pathlib import Path

from storygame.runtime.jev_questions import sits_at_thing_payload
from storygame.runtime.seating import sit_at_thing
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _world():
    state = RuntimeState.bootstrap(PACKAGE)
    world = world_for(PACKAGE, state.facts)
    assert world.move("player", "kitchen").ok
    return world


def _sit(command: str, answer: bool | None):
    world = _world()
    asked: list[tuple[str, str]] = []

    def sits_at(player_input: str, thing_name: str) -> bool | None:
        asked.append((player_input, thing_name))
        return answer

    result = sit_at_thing(world, PACKAGE, command, sits_at)
    return world, result, asked


def test_workstation_name_sits_in_its_chair() -> None:
    world, result, _asked = _sit("Sit down at the workstation.", True)

    steps = (
        sw("$player set the wooden chair upright."),
        sw("$player sat down in the wooden chair."),
    )
    assert world.parent("player") == "workstation_chair"
    assert result.steps == steps
    assert result.command == " ".join((*steps, "Sit down at the workstation."))


def test_chair_name_sits_directly_in_the_chair() -> None:
    world, result, _asked = _sit("Sit in the wooden chair.", True)

    assert world.parent("player") == "workstation_chair"
    assert result.steps == (
        sw("$player set the wooden chair upright."),
        sw("$player sat down in the wooden chair."),
    )


def test_false_answer_does_not_move() -> None:
    world, result, _asked = _sit("Sit down at the workstation.", False)

    assert world.current_seat("player") is None
    assert result.steps == ()
    assert result.asked is True


def test_unanswered_answer_records_issue() -> None:
    world, result, _asked = _sit("Sit down at the workstation.", None)

    assert world.current_seat("player") is None
    assert result.issues == ("sitting question unanswered for 'workstation'",)


def test_command_without_seat_is_not_asked() -> None:
    _world_result, result, asked = _sit("Examine the drawer.", True)

    assert asked == []
    assert result.asked is False


def test_already_seated_is_not_asked() -> None:
    world = _world()
    assert world.move("player", "workstation_chair").ok
    asked: list[tuple[str, str]] = []

    result = sit_at_thing(world, PACKAGE, "Sit down at the workstation.", lambda *args: asked.append(args) or True)

    assert asked == []
    assert result.steps == ()


def test_upright_chair_only_adds_enter_step() -> None:
    world = _world()
    world.set_axis("workstation_chair", "upright")

    result = sit_at_thing(world, PACKAGE, "Sit down at the workstation.", lambda *_: True)

    assert result.steps == (sw("$player sat down in the wooden chair."),)


def test_sitting_question_payload() -> None:
    state, questions = sits_at_thing_payload("Sit down at the workstation.", "workstation")

    assert state == {"command": "Sit down at the workstation.", "thing": "workstation"}
    question = questions["sits_at_thing"]
    assert question["type"] == "noul"
    assert question["instructions"] == "Decide whether the command has the player sit down at or in the thing."
    assert question["criteria"] == {
        "true": "The command has the player sit down, take a seat, or sit at or in the thing.",
        "false": (
            "The command only walks to, looks at, examines, touches, uses, or talks about the thing, "
            "stands up from it, or sits somewhere else."
        ),
    }
