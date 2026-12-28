"""Going to her truck on foot is a route walk: out of the house, then into the seat, until something stops her."""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw
from tests.test_1a_five_run_fixes import _parent, _state
from tests.test_draft_missing_move import _reply

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
STAYS = sw("$player.first looks toward the door and waits.")
GO = "Go out to the truck."


@pytest.fixture(autouse=True)
def _no_beat_due(monkeypatch):
    """Most cases want a quiet turn; the cases about beats set their own."""
    monkeypatch.setattr(RuntimeEngine, "text_beat_due", lambda self: False)


def _play(command: str = GO, *, place: str = "kitchen", before=None, **facts: bool):
    state = _state(2, place, **facts)
    if before is not None:
        before(state)
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(STAYS)}])
    result = run_draft_line(state, command, fake)
    return state, fake, result


def _put(person: str, place: str):
    def place_person(state) -> None:
        assert world_for(PACKAGE, state.facts).move(person, place).ok

    return place_person


def _seat_her(state) -> None:
    world = world_for(PACKAGE, state.facts)
    assert world.move("player", "outside_house").ok
    assert world.move("player", "truck_driver_seat").ok


def test_a_model_that_never_moves_her_still_ends_in_the_drivers_seat() -> None:
    state, fake, result = _play()

    assert _parent(state) == "truck_driver_seat"
    assert len(fake.log) == 1
    assert result.published.count("driver's seat") == 1


def test_she_boards_from_the_yard_too() -> None:
    state, _fake, _result = _play(place="outside_house")

    assert _parent(state) == "truck_driver_seat"


def test_a_beat_due_this_turn_stops_her_outside_the_house(monkeypatch) -> None:
    monkeypatch.setattr(RuntimeEngine, "text_beat_due", lambda self: True)

    state, fake, result = _play()

    assert _parent(state) == "outside_house"
    assert fake.log[0]["payload"]["command"] == "Go to outside the house."
    assert "driver's seat" not in result.published


def test_guards_in_the_way_keep_her_where_she_is() -> None:
    state, fake, result = _play(before=_put("corridor_guards", "outside_house"))

    assert _parent(state) == "kitchen"
    assert "in the way" in result.published
    assert fake.log[0]["payload"]["command"].startswith("Stay in ")


def test_the_officer_out_front_does_not_stop_her_boarding() -> None:
    state, _fake, result = _play(before=_put("officer", "outside_house"), patrol_on_scene=True)

    assert _parent(state) == "truck_driver_seat"
    assert "in the way" not in result.published


def test_the_officer_inside_with_her_does_not_stop_her_either() -> None:
    state, _fake, _result = _play(before=_put("officer", "kitchen"), patrol_in_house=True)

    assert _parent(state) == "truck_driver_seat"


def test_already_in_the_truck_nothing_changes() -> None:
    state, fake, _result = _play(before=_seat_her)

    assert _parent(state) == "truck_driver_seat"
    assert fake.log[0]["payload"]["command"] == GO


def test_driving_is_left_to_the_existing_vehicle_rules() -> None:
    state, fake, _result = _play("Drive to the park.", before=_seat_her)

    assert _parent(state) == "truck_driver_seat"
    assert fake.log[0]["payload"]["command"] == "Drive to the park."


def test_the_walk_does_not_decide_a_command_that_only_names_the_truck_in_passing() -> None:
    state, fake, _result = _play("Look at the truck.")

    assert _parent(state) == "kitchen"
    assert fake.log[0]["payload"]["command"] == "Look at the truck."


def test_a_reply_that_lists_a_move_the_walk_already_made_needs_no_repair() -> None:
    state = _state(2, "kitchen")
    first = _reply(STAYS, relocates=(sw("$player.first"),))
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": first}])

    result = run_draft_line(state, "Walk to the truck.", fake)

    assert _parent(state) == "truck_driver_seat"
    assert result.records[0].repair is None
    assert len(fake.log) == 1


def test_the_model_is_told_she_walked_to_the_truck_this_turn() -> None:
    _state_after, fake, _result = _play()

    lines = fake.log[0]["payload"]["instructions"]
    assert any("walked from the kitchen to" in line and "already" in line for line in lines)


def test_the_model_is_told_nothing_about_a_walk_when_she_does_not_move() -> None:
    _state_after, fake, _result = _play(before=_put("corridor_guards", "outside_house"))

    assert not any("walked from" in line for line in fake.log[0]["payload"]["instructions"])


def test_the_model_is_told_she_is_now_seated_when_the_walk_boarded_her() -> None:
    _state_after, fake, _result = _play()

    lines = fake.log[0]["payload"]["instructions"]
    assert any("walked from the kitchen to" in line and "now in the driver's seat" in line for line in lines)


def test_the_model_is_told_the_game_writes_the_getting_in_line() -> None:
    _state_after, fake, _result = _play()

    lines = fake.log[0]["payload"]["instructions"]
    assert any("walked from the kitchen to" in line and "the game adds" in line for line in lines)


def test_a_place_walk_is_not_told_the_game_writes_a_getting_in_line() -> None:
    _state_after, fake, _result = _play("Go into the back yard.")

    lines = fake.log[0]["payload"]["instructions"]
    assert not any("the game adds" in line for line in lines)
