from pathlib import Path

from storygame.runtime.draft_changes import apply_changes
from storygame.runtime.draft_reply import Change
from storygame.runtime.item_facts import ItemFactsProvider
from storygame.runtime.seating import board_vehicle
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import apply_scene_placements, world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE_ROOT = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(PACKAGE_ROOT)


def _state_at(scene_id="1A"):
    state = RuntimeState.bootstrap(PACKAGE)
    apply_scene_placements(state.package, state.facts, scene_id)
    state.current_scene_id = scene_id
    return state


def test_seat_game_boarding_picks_a_free_seat():
    state = _state_at()
    world = world_for(state.package, state.facts)
    assert world.place("player", "outside_house")
    assert world.place("player_truck", "outside_house")
    assert world.place("truck_driver_seat", "player_truck")
    assert world.place("truck_passenger_seat", "player_truck")
    assert world.move("friend", "truck_driver_seat").ok

    result = board_vehicle(world, state.package, "Get in the truck.", lambda *_: True)

    assert result.issues == ()
    assert world.parent("player") == "truck_passenger_seat"


def test_seat_game_passenger_seat_counts_as_aboard():
    state = _state_at()
    world = world_for(state.package, state.facts)
    assert world.place("player", "outside_house")
    assert world.place("player_truck", "outside_house")
    assert world.place("truck_passenger_seat", "player_truck")
    assert world.move("player", "truck_passenger_seat").ok

    result = board_vehicle(world, state.package, "Get in the truck.", lambda *_: True, lambda *_: True)

    assert result.already_aboard is True
    assert world.parent("player") == "truck_passenger_seat"


def test_seat_game_narrated_move_onto_a_taken_seat_lands():
    state = _state_at()
    world = world_for(state.package, state.facts)
    assert world.place("player", "outside_house")
    assert world.place("player_truck", "outside_house")
    assert world.place("truck_driver_seat", "player_truck")
    assert world.place("truck_passenger_seat", "player_truck")
    assert world.move("friend", "truck_driver_seat").ok
    assert world.move("player", "player_truck").ok
    provider = ItemFactsProvider(
        worker_url="",
        token="",
        state=state,
        item_facts={},
        mode="single_call",
        seed_from_package=True,
        held_by=True,
    )

    _facts, issues = provider.apply_item_facts({sw("$player.first"): {"place": "driver's seat"}})

    assert world.parent("player") == "truck_passenger_seat"
    assert any("taken" in issue and "driver's seat" in issue for issue in issues)


def test_seat_game_draft_refuses_a_taken_seat():
    state = _state_at("1B")
    world = world_for(state.package, state.facts)
    assert world.place("player", "los_angeles_park")
    assert world.place("friend", "los_angeles_park")
    assert world.place("park_bench", "los_angeles_park")
    assert world.place("player", "park_bench", side="right")

    result = apply_changes(
        state,
        (Change("place", sw("$friend.first"), sw("$friend.first"), "park bench", False, None, "right"),),
    )

    assert result.refusals == ({"step": 7, "code": "seat_taken", "fields": ["changes.0"]},)
    assert world.parent("friend") == "los_angeles_park"


def test_seat_game_bench_side():
    state = _state_at("1B")
    world = world_for(state.package, state.facts)

    assert world.seat_positions("park_bench") == ("right", "left")
    assert world.place("player", "park_bench", side="right")
    assert world.seat_side("player") == "right"
