from pathlib import Path

import pytest

from storygame.runtime.item_facts import ItemFactsProvider
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
BOARDING_ISSUE = (
    sw(
        "item_facts for '$player.first' placed her in the vehicle \"$player.first's truck\" but the command did not board it; "  # noqa: E501
    )
    + "kept at the vehicle's area"
)


def _seeded_provider() -> ItemFactsProvider:
    return ItemFactsProvider(
        worker_url="",
        token="",
        state=RuntimeState.bootstrap(PACKAGE),
        item_facts={},
        mode="off",
        seed_from_package=True,
    )


def test_unboarded_protagonist_stays_outside_and_laptop_moves_to_passenger_seat():
    provider = _seeded_provider()
    world = provider._world()
    assert world.move("player", "outside_house").ok
    assert world.move("player_laptop", "outside_house").ok

    _facts, issues = provider.apply_item_facts(
        {
            sw("$player.first"): {"place": sw("$player.first's truck")},
            sw("$player.first's laptop"): {"place": "passenger seat"},
        },
        player_input="Walk over to the truck and look through the window.",
    )

    assert world.parent("player") == "outside_house"
    assert world.parent("player") != "truck_driver_seat"
    assert world.parent("player_laptop") == "truck_passenger_seat"
    assert issues == [BOARDING_ISSUE]


def test_unboarded_protagonist_in_a_room_moves_to_the_vehicle_area():
    provider = _seeded_provider()
    world = provider._world()
    assert world.move("player", "kitchen").ok

    _facts, issues = provider.apply_item_facts(
        {sw("$player.first"): {"place": sw("$player.first's truck")}},
        player_input="Walk over to the truck.",
    )

    assert world.parent("player") == "outside_house"
    assert world.parent("player") != "truck_driver_seat"
    assert issues == [BOARDING_ISSUE]


def test_unboarded_protagonist_cannot_board_from_a_direct_seat_report():
    provider = _seeded_provider()
    world = provider._world()
    assert world.move("player", "outside_house").ok

    _facts, issues = provider.apply_item_facts(
        {sw("$player.first"): {"place": "driver's seat"}},
        player_input="Look through the truck window.",
    )

    assert world.parent("player") == "outside_house"
    assert world.parent("player") != "truck_driver_seat"
    assert issues == [BOARDING_ISSUE]


@pytest.mark.parametrize("reported_place", (sw("$player.first's truck"), "driver's seat"))
def test_already_boarded_protagonist_keeps_engine_boarding(reported_place: str):
    provider = _seeded_provider()
    world = provider._world()
    assert world.move("player", "truck_driver_seat").ok

    _facts, issues = provider.apply_item_facts(
        {sw("$player.first"): {"place": reported_place}},
        player_input="Look around the truck.",
    )

    assert world.parent("player") == "truck_driver_seat"
    assert issues == []


def test_non_protagonist_can_still_move_into_a_vehicle():
    provider = _seeded_provider()
    world = provider._world()
    assert world.move("friend", "outside_house").ok

    _facts, issues = provider.apply_item_facts(
        {sw("$friend.first"): {"place": sw("$player.first's truck")}},
        player_input=sw("Move $friend.first to the truck."),
    )

    assert world.parent("friend") == "truck_passenger_seat"
    assert issues == []
