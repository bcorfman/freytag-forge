from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.seating import seat_before_use, stand_before_leave
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package import StoryPackageError, load_story_package
from storygame.story_source.diagnostics import SourceError
from tests.story_source.helpers import DELETE, compiled_story_copy, load_compiled_copy, patch_source
from tests.story_words import sw

ROOT = Path(__file__).parents[1]
PACKAGE_ROOT = ROOT / "data/stories/continuity-initiative"
PACKAGE = load_story_package(PACKAGE_ROOT)


def _world():
    state = RuntimeState.bootstrap(PACKAGE)
    return state, world_for(PACKAGE, state.facts)


def _put_player_and_laptop_in_kitchen(world):
    assert world.move("player", "kitchen").ok
    assert world.move("player_laptop", "kitchen").ok


def test_passenger_seat_resolves_in_1a():
    _, world = _world()

    assert world.resolve("passenger seat") == "truck_passenger_seat"
    assert world.parent("truck_passenger_seat") == "player_truck"
    assert world.move("player_laptop", "truck_passenger_seat").ok
    assert world.parent("player_laptop") == "truck_passenger_seat"


def test_overturned_chair_is_righted_then_kristin_sits():
    _, world = _world()
    _put_player_and_laptop_in_kitchen(world)

    result = seat_before_use(world, PACKAGE, "Read the files on my laptop.", lambda *_: True)

    assert result.steps == (
        sw("$player.first set the wooden chair upright."),
        sw("$player.first sat down in the wooden chair."),
        sw("$player.first picks up her laptop."),
    )
    assert result.command == (
        sw("$player.first set the wooden chair upright. $player.first sat down in the wooden chair. ")
        + sw("$player.first picks up her laptop. ")
        + "Read the files on my laptop."
    )
    assert "upright" in world.axis_values("workstation_chair").values()
    assert world.parent("player") == "workstation_chair"


def test_upright_chair_only_seats_kristin():
    _, world = _world()
    _put_player_and_laptop_in_kitchen(world)
    world.set_axis("workstation_chair", "upright")

    result = seat_before_use(world, PACKAGE, "Read the files on my laptop.", lambda *_: True)

    assert result.steps == (
        sw("$player.first sat down in the wooden chair."),
        sw("$player.first picks up her laptop."),
    )
    assert world.parent("player") == "workstation_chair"


def test_laptop_on_chosen_seat_is_picked_up():
    _, world = _world()
    _put_player_and_laptop_in_kitchen(world)
    assert world.move("player_laptop", "workstation_chair").ok
    world.set_axis("workstation_chair", "upright")

    result = seat_before_use(world, PACKAGE, "Read the files on my laptop.", lambda *_: True)

    assert result.steps == (
        sw("$player.first sat down in the wooden chair."),
        sw("$player.first picks up her laptop."),
    )
    assert world.holder("player_laptop") == "player"


def test_laptop_on_a_seat_for_another_furniture_is_picked_up():
    _, world = _world()
    assert world.move("player", "outside_house").ok
    assert world.move("player_laptop", "truck_driver_seat").ok

    result = seat_before_use(
        world,
        PACKAGE,
        sw("Read the files on $friend.first's $key_evidence.noun with my laptop."),
        lambda *_: True,
    )

    assert result.steps == (
        sw("$player.first gets into the driver's seat of her truck."),
        sw("$player.first picks up her laptop."),
    )
    assert world.holder("player_laptop") == "player"


def test_seated_kristin_gets_no_steps():
    _, world = _world()
    _put_player_and_laptop_in_kitchen(world)
    assert world.move("player_laptop", "friend_workstation").ok
    assert world.move("player", "workstation_chair").ok

    result = seat_before_use(world, PACKAGE, "Read the files on my laptop.", lambda *_: True)

    assert result.steps == ()
    assert result.asked is True


def test_already_seated_picks_up_thing_loose_in_vehicle():
    _, world = _world()
    assert world.move("player", "outside_house").ok
    assert world.move("player_laptop", "player_truck").ok
    assert world.move("player", "truck_driver_seat").ok

    result = seat_before_use(
        world,
        PACKAGE,
        sw("Read the files on $friend.first's $key_evidence.noun with my laptop."),
        lambda *_: True,
    )

    assert result.steps == (sw("$player.first picks up her laptop."),)
    assert world.holder("player_laptop") == "player"
    assert world.parent("player") == "truck_driver_seat"


def test_already_seated_at_desk_leaves_thing_on_desk():
    _, world = _world()
    _put_player_and_laptop_in_kitchen(world)
    assert world.move("player_laptop", "friend_workstation").ok
    assert world.move("player", "workstation_chair").ok

    result = seat_before_use(world, PACKAGE, "Read the files on my laptop.", lambda *_: True)

    assert result.steps == ()
    assert world.parent("player_laptop") == "friend_workstation"
    assert world.parent("player") == "workstation_chair"


def test_already_seated_holding_thing_needs_no_pickup():
    _, world = _world()
    _put_player_and_laptop_in_kitchen(world)
    assert world.move("player_laptop", "player").ok
    assert world.move("player", "workstation_chair").ok

    result = seat_before_use(world, PACKAGE, "Read the files on my laptop.", lambda *_: True)

    assert result.steps == ()
    assert world.holder("player_laptop") == "player"
    assert world.parent("player") == "workstation_chair"


def test_kristin_in_an_enterable_thing_gets_no_steps():
    _, world = _world()
    _put_player_and_laptop_in_kitchen(world)
    assert world.move("player", "workstation_chair").ok

    result = seat_before_use(world, PACKAGE, "Look at the wooden chair.", lambda *_: False)

    assert result.steps == ()
    assert result.command == "Look at the wooden chair."


def test_no_seat_nearby_gets_no_steps():
    _, world = _world()
    assert world.move("player", "outside_house").ok
    assert world.move("player_laptop", "kitchen").ok

    result = seat_before_use(world, PACKAGE, sw("Inspect $friend.first's phone."), lambda *_: True)

    assert result.steps == ()
    assert result.asked is False


def test_seating_names_unrelated_command_is_not_asked():
    _, world = _world()
    _put_player_and_laptop_in_kitchen(world)
    asked = []

    result = seat_before_use(
        world,
        PACKAGE,
        "Read the identification numbers on the prisoners below.",
        lambda *args: asked.append(args) or True,
    )

    assert result.steps == ()
    assert result.asked is False
    assert result.issues == ()
    assert asked == []


def test_seating_names_possessive_head_still_asks_and_seats():
    _, world = _world()
    _put_player_and_laptop_in_kitchen(world)

    result = seat_before_use(world, PACKAGE, sw("Search my laptop for $friend.first's files."), lambda *_: True)

    assert result.steps == (
        sw("$player.first set the wooden chair upright."),
        sw("$player.first sat down in the wooden chair."),
        sw("$player.first picks up her laptop."),
    )
    assert result.asked is True


def test_seating_nearby_nested_area_does_not_use_seat():
    _, world = _world()
    assert world.move("player", "dock_ramp").ok
    assert world.move("player_laptop", "dock_ramp").ok
    assert world.move("workstation_chair", "freight_terminal").ok

    result = seat_before_use(world, PACKAGE, "Read the files on my laptop.", lambda *_: True)

    assert result.steps == ()
    assert result.asked is False
    assert world.parent("player") == "dock_ramp"


def test_truck_laptop_uses_driver_seat_and_is_picked_up():
    _, world = _world()
    assert world.move("player", "outside_house").ok
    assert world.move("player_laptop", "player_truck").ok

    result = seat_before_use(
        world,
        PACKAGE,
        sw("Read the files on $friend.first's $key_evidence.noun with my laptop."),
        lambda *_: True,
    )

    assert result.steps == (
        sw("$player.first gets into the driver's seat of her truck."),
        sw("$player.first picks up her laptop."),
    )
    assert world.parent("player") == "truck_driver_seat"
    assert world.holder("player_laptop") == "player"


def test_laptop_on_workstation_is_not_picked_up():
    _, world = _world()
    assert world.move("player", "kitchen").ok
    assert world.move("player_laptop", "friend_workstation").ok
    world.set_axis("workstation_chair", "upright")

    result = seat_before_use(world, PACKAGE, "Read the files on my laptop.", lambda *_: True)

    assert result.steps == (sw("$player.first sat down in the wooden chair."),)
    assert world.parent("player_laptop") == "friend_workstation"


def test_a_no_answer_gets_no_steps():
    _, world = _world()
    _put_player_and_laptop_in_kitchen(world)
    asked = []

    def unanswered(command, name):
        asked.append((command, name))
        return None

    result = seat_before_use(world, PACKAGE, "Read the files on my laptop.", unanswered)

    assert result.steps == ()
    assert result.asked is True
    assert result.issues == (sw("seating question unanswered for '$player.first's laptop'"),)
    assert asked == [("Read the files on my laptop.", sw("$player.first's laptop"))]


def test_question_is_not_asked_when_the_thing_is_elsewhere():
    _, world = _world()
    assert world.move("player", "kitchen").ok

    asked = []
    result = seat_before_use(
        world,
        PACKAGE,
        "Carry my laptop out to the truck.",
        lambda command, name: asked.append((command, name)) or True,
    )

    assert result.steps == ()
    assert result.asked is False
    assert asked == []


def test_loader_rejects_a_seat_without_its_lines(tmp_path):
    root = compiled_story_copy(tmp_path)
    patch_source(root, "source/catalog.yaml", "items.workstation_chair.enter_text", DELETE)

    with pytest.raises((StoryPackageError, SourceError), match="enter_text"):
        load_compiled_copy(root)


def test_seated_kristin_stands_before_leaving():
    _, world = _world()
    _put_player_and_laptop_in_kitchen(world)
    assert world.move("player", "workstation_chair").ok
    asked = []

    def answer(command, seat_name, within_reach):
        asked.append((command, seat_name, within_reach))
        return True

    result = stand_before_leave(world, PACKAGE, "Go out to the truck.", answer)

    assert result.command == sw("$player.first stood up from the wooden chair. Go out to the truck.")
    assert result.steps == (sw("$player.first stood up from the wooden chair."),)
    assert result.asked is True
    assert result.issues == ()
    assert world.parent("player") == "kitchen"
    assert asked == [
        (
            "Go out to the truck.",
            "wooden chair",
            (
                "drawer markings",
                "drawer",
                "reading glasses",
                "mug of tea",
                "workstation",
                "manuscript pages",
                "Kristin's watch",
                "wooden chair",
            ),
        )
    ]


def test_seated_kristin_stays_on_a_no():
    _, world = _world()
    _put_player_and_laptop_in_kitchen(world)
    assert world.move("player", "workstation_chair").ok

    result = stand_before_leave(world, PACKAGE, "Read the files on my laptop.", lambda *_: False)

    assert result.command == "Read the files on my laptop."
    assert result.steps == ()
    assert result.asked is True
    assert world.parent("player") == "workstation_chair"


def test_standing_kristin_is_not_asked_to_stand():
    _, world = _world()
    _put_player_and_laptop_in_kitchen(world)
    asked = []

    result = stand_before_leave(world, PACKAGE, "Go out to the truck.", lambda *args: asked.append(args) or True)

    assert result.steps == ()
    assert result.asked is False
    assert asked == []


def test_loader_rejects_a_seat_without_its_leave_line(tmp_path):
    root = compiled_story_copy(tmp_path)
    patch_source(root, "source/catalog.yaml", "items.workstation_chair.leave_text", DELETE)

    with pytest.raises((StoryPackageError, SourceError), match="leave_text"):
        load_compiled_copy(root)
