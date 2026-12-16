from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
from worldkeeper import MemoryBackend, World, WorldSchema

from storygame.runtime.capture import WorldCapture, build_capture_provider
from storygame.runtime.item_facts import ItemFactsProvider
from storygame.runtime.seating import board_vehicle, stand_before_leave
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _world():
    state = RuntimeState.bootstrap(PACKAGE)
    return state, world_for(PACKAGE, state.facts)


def _at_truck():
    state, world = _world()
    assert world.move("player", "outside_house").ok
    assert world.move("player_laptop", "truck_passenger_seat").ok
    return state, world


def test_going_to_vehicle_boards():
    _, world = _at_truck()

    asked = []

    def answer(command, vehicle):
        asked.append((command, vehicle))
        return True

    result = board_vehicle(world, PACKAGE, sw("Go out to $player.first's truck."), answer)

    assert result.steps == (
        sw("$player.first gets into the driver's seat of her truck."),
        sw("$player.first's laptop sits on the center console."),
    )
    assert result.asked is True
    assert asked == [(sw("Go out to $player.first's truck."), sw("$player.first's truck"))]
    assert world.parent("player") == "truck_driver_seat"


def test_only_boarding_command_is_consumed_after_seating():
    _, world = _at_truck()

    result = board_vehicle(
        world,
        PACKAGE,
        sw("Go out to $player.first's truck."),
        lambda *_: True,
        lambda *_: True,
    )

    assert result.command == sw(
        "$player.first gets into the driver's seat of her truck. $player.first's laptop sits on the center console."
    )
    assert result.command_consumed is True
    assert world.parent("player") == "truck_driver_seat"


def test_boarding_command_with_another_action_is_not_consumed():
    _, world = _at_truck()

    result = board_vehicle(
        world,
        PACKAGE,
        sw("Drive $player.first's truck."),
        lambda *_: True,
        lambda *_: False,
    )

    assert result.command == (
        sw(
            "$player.first gets into the driver's seat of her truck. $player.first's laptop sits on the center console. Drive $player.first's truck."  # noqa: E501
        )
    )
    assert result.command_consumed is False


def test_boards_vehicle_and_notices_visible_laptop():
    _, world = _at_truck()

    result = board_vehicle(world, PACKAGE, sw("Get in $player.first's truck."), lambda *_: True)

    assert result.steps == (
        sw("$player.first gets into the driver's seat of her truck."),
        sw("$player.first's laptop sits on the center console."),
    )
    assert result.command == (
        sw(
            "$player.first gets into the driver's seat of her truck. $player.first's laptop sits on the center console. Get in $player.first's truck."  # noqa: E501
        )
    )
    assert world.parent("player") == "truck_driver_seat"


def test_boarding_false_does_not_move():
    _, world = _at_truck()

    result = board_vehicle(world, PACKAGE, sw("Look at $player.first's truck."), lambda *_: False)

    assert result.steps == ()
    assert result.asked is True
    assert world.parent("player") == "outside_house"


def test_boarding_unanswered_records_issue_without_moving():
    _, world = _at_truck()

    result = board_vehicle(world, PACKAGE, sw("Go out to $player.first's truck."), lambda *_: None)

    assert result.steps == ()
    assert result.issues == (sw("boarding question unanswered for '$player.first's truck'"),)
    assert world.parent("player") == "outside_house"


def test_contextual_boarding_uses_the_only_vehicle_in_the_area():
    _, world = _at_truck()
    asked = []

    result = board_vehicle(world, PACKAGE, "Get in.", lambda *args: asked.append(args) or True)

    assert result.steps == (
        sw("$player.first gets into the driver's seat of her truck."),
        sw("$player.first's laptop sits on the center console."),
    )
    assert asked == [("Get in.", sw("$player.first's truck"))]
    assert world.parent("player") == "truck_driver_seat"


def test_contextual_boarding_does_not_ask_inside_the_house():
    _, world = _world()
    initial_parent = world.parent("player")
    asked = []

    result = board_vehicle(world, PACKAGE, "Get in.", lambda *args: asked.append(args) or True)

    assert result.steps == ()
    assert result.asked is False
    assert asked == []
    assert world.parent("player") == initial_parent


def test_boarding_omits_a_carried_laptop_notice():
    _, world = _at_truck()
    assert world.move("player_laptop", "player").ok

    result = board_vehicle(world, PACKAGE, "Get in.", lambda *_: True)

    assert result.steps == (sw("$player.first gets into the driver's seat of her truck."),)


def test_boarding_omits_a_laptop_left_in_the_house():
    _, world = _world()
    assert world.move("player", "outside_house").ok
    assert world.move("player_laptop", "friend_home").ok

    result = board_vehicle(world, PACKAGE, "Get in.", lambda *_: True)

    assert result.steps == (sw("$player.first gets into the driver's seat of her truck."),)


def test_already_aboard_is_asked_but_not_consumed():
    _, world = _at_truck()
    assert world.move("player", "truck_driver_seat").ok
    asked = []

    result = board_vehicle(world, PACKAGE, sw("Drive $player.first's truck."), lambda *args: asked.append(args) or True)

    assert result.steps == ()
    assert result.asked is True
    assert asked == [(sw("Drive $player.first's truck."), sw("$player.first's truck"))]


def test_repeated_contextual_boarding_while_seated_is_asked_but_not_consumed():
    _, world = _at_truck()
    assert world.move("player", "truck_driver_seat").ok
    asked = []

    result = board_vehicle(world, PACKAGE, "Get in.", lambda *args: asked.append(args) or True)

    assert result.steps == ()
    assert result.command_consumed is False
    assert result.asked is True
    assert asked == [("Get in.", sw("$player.first's truck"))]


def _synthetic_vehicle_world(vehicle_count=1):
    entities = [
        {"id": "harbor", "name": "harbor", "kind": "area"},
        {"id": "player", "name": "Player", "kind": "character"},
    ]
    items = [
        SimpleNamespace(id="player", seat_for=None, enter_text=None, notice_text=None),
    ]
    for index in range(vehicle_count):
        vehicle_id = f"boat_{index}"
        seat_id = f"boat_seat_{index}"
        cargo_id = f"rope_{index}"
        entities.extend(
            [
                {"id": vehicle_id, "name": f"boat {index}", "kind": "boat"},
                {
                    "id": seat_id,
                    "name": f"boat seat {index}",
                    "kind": "seat",
                    "enterable": True,
                    "seat_for": vehicle_id,
                    "enter_pole": "occupied",
                    "axes": [{"poles": ["empty", "occupied"], "initial": "empty"}],
                },
                {"id": cargo_id, "name": f"rope {index}", "kind": "thing"},
            ]
        )
        items.extend(
            [
                SimpleNamespace(id=vehicle_id, seat_for=None, enter_text=None, notice_text=None),
                SimpleNamespace(
                    id=seat_id,
                    seat_for=vehicle_id,
                    enter_text="Player settled into the boat seat.",
                    notice_text=None,
                ),
                SimpleNamespace(
                    id=cargo_id,
                    seat_for=None,
                    enter_text=None,
                    notice_text="A coil of rope lay in the boat.",
                ),
            ]
        )
    schema = WorldSchema.from_data(
        {
            "kinds": [
                {"id": "boat", "is": ["vehicle"], "enterable": True},
                {"id": "seat", "is": ["supporter"], "enterable": True},
            ],
            "entities": entities,
        }
    )
    world = World(schema, MemoryBackend())
    world.seed()
    assert world.move("player", "harbor").ok
    for index in range(vehicle_count):
        vehicle_id = f"boat_{index}"
        assert world.move(vehicle_id, "harbor").ok
        assert world.move(f"boat_seat_{index}", vehicle_id).ok
        assert world.move(f"rope_{index}", vehicle_id).ok
    package = SimpleNamespace(protagonist_id="player", world=SimpleNamespace(items=tuple(items)))
    return package, world


def test_synthetic_vehicle_named_and_contextual_boarding_is_story_neutral():
    package, world = _synthetic_vehicle_world()
    named = []

    result = board_vehicle(world, package, "Get into the boat 0.", lambda _command, name: named.append(name) or True)

    assert result.steps == ("Player settled into the boat seat.", "A coil of rope lay in the boat.")
    assert named == ["boat 0"]

    package, world = _synthetic_vehicle_world()
    contextual = []
    result = board_vehicle(world, package, "Get in.", lambda _command, name: contextual.append(name) or True)

    assert result.steps == ("Player settled into the boat seat.", "A coil of rope lay in the boat.")
    assert contextual == ["boat 0"]


def test_synthetic_vehicle_context_is_ambiguous_with_two_vehicles():
    package, world = _synthetic_vehicle_world(vehicle_count=2)
    asked = []

    result = board_vehicle(world, package, "Get in.", lambda *args: asked.append(args) or True)

    assert result.steps == ()
    assert result.asked is False
    assert asked == []
    assert world.parent("player") == "harbor"


def test_capture_records_boarding_steps_and_prefix():
    state, world = _at_truck()
    provider = ItemFactsProvider(
        worker_url="",
        token="",
        state=state,
        item_facts={},
        mode="off",
        seed_from_package=True,
        held_by=True,
    )
    seen_questions = []

    def ask(_state, questions):
        key = next(iter(questions))
        seen_questions.append(key)
        return {key: {"noul": 1.0 if key == "boards_vehicle" else 0.0}}

    record = WorldCapture(provider, ask).before_turn(sw("Get in $player.first's truck."))

    assert record["boarding_steps"] == [
        sw("$player.first gets into the driver's seat of her truck."),
        sw("$player.first's laptop sits on the center console."),
    ]
    assert record["boarding_asked"] is True
    assert record["boarding_command_consumed"] is False
    assert record["command"].startswith(sw("$player.first gets into the driver's seat of her truck."))
    assert "boards_vehicle" in seen_questions
    assert "only_boards_vehicle" in seen_questions
    assert world.parent("player") == "truck_driver_seat"


def test_capture_consumes_a_command_that_only_boards():
    state, world = _at_truck()
    provider = ItemFactsProvider(
        worker_url="",
        token="",
        state=state,
        item_facts={},
        mode="off",
        seed_from_package=True,
        held_by=True,
    )

    def ask(_state, questions):
        key = next(iter(questions))
        return {key: {"noul": 1.0}}

    record = WorldCapture(provider, ask).before_turn(sw("Go out to $player.first's truck."))

    expected_steps = sw(
        "$player.first gets into the driver's seat of her truck. $player.first's laptop sits on the center console."
    )
    assert record["command"] == expected_steps
    assert record["boarding_command_consumed"] is True
    assert provider.prior_steps == tuple(record["boarding_steps"])
    assert world.parent("player") == "truck_driver_seat"


@pytest.mark.parametrize("only_boards", [True, False])
def test_product_provider_omits_only_consumed_boarding_command_from_prompt(
    monkeypatch: pytest.MonkeyPatch, only_boards: bool
) -> None:
    state, _world = _at_truck()
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "https://worker.example")
    provider = build_capture_provider(state)
    captured: dict[str, object] = {}
    provider._dispatch = lambda system, user: captured.update(system=system, user=user) or {"segments": []}

    def ask(_state, questions):
        key = next(iter(questions))
        return {
            key: {"noul": 1.0 if key == "boards_vehicle" or (key == "only_boards_vehicle" and only_boards) else 0.0}
        }

    WorldCapture(provider, ask).before_turn("Go out to the truck.")
    provider("Go out to the truck.")
    if only_boards:
        assert captured
        user = provider._section_user_prompt(captured["user"])
        assert sw("Already done: $player.first gets into the driver's seat of her truck.") in user
        assert sw("$player.first's laptop sits on the center console.") not in user
        assert provider.last_turn_engine_text is False
    else:
        user = provider._section_user_prompt(captured["user"])
        before = sw("Already done: $player.first gets into the driver's seat of her truck.")

        assert before in user
        assert "- Go out to the truck." not in user
        assert provider.last_turn_engine_text is False


def test_getting_out_of_a_vehicle_moves_to_the_seat_area():
    _, world = _at_truck()
    assert world.move("player", "truck_driver_seat").ok

    result = stand_before_leave(world, PACKAGE, "Get out of the truck.", lambda *_: True)

    assert result.command == sw("$player.first got out of the truck. Get out of the truck.")
    assert result.steps == (sw("$player.first got out of the truck."),)
    assert world.parent("player") == "outside_house"
