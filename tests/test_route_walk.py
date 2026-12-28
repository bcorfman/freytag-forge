"""A plain go-command to one reachable place is walked by the engine, hop by hop, until something stops it."""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.story_words import sw
from tests.test_1a_five_run_fixes import _parent, _state
from tests.test_draft_missing_move import _reply

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
STAYS = sw("$player.first looks toward the door and waits.")


@pytest.fixture(autouse=True)
def _no_beat_due(monkeypatch):
    """Most cases want a quiet turn; the cases about beats set their own."""
    monkeypatch.setattr(RuntimeEngine, "text_beat_due", lambda self: False, raising=False)


def _play(command: str, *, place: str = "kitchen", turn: int = 2, before=None, calls: int = 1):
    state = _state(turn, place)
    if before is not None:
        before(state)
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(STAYS)} for _ in range(calls)])
    result = run_draft_line(state, command, fake)
    return state, fake, result


def _put(person: str, place: str):
    def place_person(state) -> None:
        assert world_for(PACKAGE, state.facts).move(person, place).ok

    return place_person


def test_a_model_that_never_moves_her_still_ends_in_the_named_place() -> None:
    state, fake, result = _play("Go into the back yard.")

    assert _parent(state) == "side_yard"
    assert len(fake.log) == 1
    assert STAYS in result.published


def test_the_walk_starts_from_wherever_she_is() -> None:
    state, _fake, _result = _play("Go into the back yard.", place="back_hall")

    assert _parent(state) == "side_yard"


def test_guards_in_the_way_keeps_her_where_she_is() -> None:
    state, fake, result = _play("Go into the back yard.", before=_put("corridor_guards", "back_hall"))

    assert _parent(state) == "kitchen"
    assert "in the way" in result.published
    assert fake.log[0]["payload"]["command"].startswith("Stay in ")


def test_guards_further_on_stops_her_at_the_last_clear_place() -> None:
    state, fake, result = _play("Go into the back yard.", before=_put("corridor_guards", "outside_house"))

    assert _parent(state) == "back_hall"
    assert "in the way" in result.published
    assert fake.log[0]["payload"]["command"] == "Go to the back hall."


def test_a_neighbour_is_never_in_the_way() -> None:
    state, _fake, result = _play("Go into the back yard.", before=_put("neighbor", "outside_house"))

    assert _parent(state) == "side_yard"
    assert "in the way" not in result.published


def test_a_beat_due_this_turn_stops_her_after_the_first_hop(monkeypatch) -> None:
    monkeypatch.setattr(RuntimeEngine, "text_beat_due", lambda self: True, raising=False)

    state, fake, _result = _play("Go into the back yard.")

    assert _parent(state) == "back_hall"
    assert fake.log[0]["payload"]["command"] == "Go to the back hall."


def test_no_beat_due_lets_her_walk_the_whole_way() -> None:
    state, _fake, _result = _play("Go into the back yard.")

    assert _parent(state) == "side_yard"


def test_a_beat_is_due_on_some_turns_of_a_scene_and_not_on_others(monkeypatch) -> None:
    monkeypatch.undo()
    due = []
    for turn in range(0, 16):
        _state_at, engine = scene_engine(PACKAGE, "1A", turn_index=turn)
        due.append(engine.text_beat_due())

    assert any(due)
    assert not all(due)


def test_a_command_that_is_not_a_go_command_is_never_walked() -> None:
    state, fake, _result = _play("Look at the back yard.")

    assert _parent(state) == "kitchen"
    assert fake.log[0]["payload"]["command"] == "Look at the back yard."


def test_a_go_command_in_the_finale_is_left_to_the_model() -> None:
    state, _engine = scene_engine(PACKAGE, "3C", turn_index=3)
    before = world_for(PACKAGE, state.facts).area("player")
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first stays at the controls."))}])

    run_draft_line(state, "Go to the maintenance network.", fake)

    assert world_for(PACKAGE, state.facts).area("player") == before


def test_only_the_last_two_scenes_opt_out_of_the_walk() -> None:
    opted_out = {item.metadata.scene_id for item in PACKAGE.scenes if not item.metadata.route_walk}

    assert opted_out == {"3B", "3C"}


def test_the_model_is_told_she_walked_to_the_back_yard_this_turn() -> None:
    _state_after, fake, _result = _play("Go into the back yard.")

    lines = fake.log[0]["payload"]["instructions"]
    assert any("walked from the kitchen to the side yard" in line and "already" in line for line in lines)


def test_the_model_is_told_nothing_about_a_walk_for_a_command_that_is_not_walked() -> None:
    _state_after, fake, _result = _play("Look at the back yard.")

    assert not any("walked from" in line for line in fake.log[0]["payload"]["instructions"])
