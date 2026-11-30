import pytest

from worldkeeper import MemoryBackend, World, WorldSchema


def make_world():
    schema = WorldSchema.from_data(
        {
            "kinds": [{"id": "stool", "is": ["supporter"], "enterable": True}],
            "entities": [
                {"id": "room", "name": "room", "kind": "area"},
                {"id": "vehicle", "name": "vehicle", "kind": "vehicle"},
                {"id": "bench", "name": "bench", "kind": "stool", "positions": ["left", "right"]},
                {"id": "chair", "name": "chair", "kind": "stool"},
                {"id": "seat_a", "name": "seat a", "kind": "stool"},
                {"id": "seat_b", "name": "seat b", "kind": "stool"},
                {"id": "leader", "name": "leader", "kind": "character"},
                {"id": "companion", "name": "companion", "kind": "character"},
                {"id": "other", "name": "other", "kind": "character"},
            ],
        }
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    for entity_id, parent_id in (
        ("vehicle", "room"),
        ("bench", "room"),
        ("chair", "room"),
        ("seat_a", "vehicle"),
        ("seat_b", "vehicle"),
        ("leader", "room"),
        ("companion", "room"),
        ("other", "room"),
    ):
        assert world.place(entity_id, parent_id).ok
    assert world.set_companion("companion", "leader").ok
    return world


def test_seat_holds_one_person():
    world = make_world()

    assert world.seat_positions("chair") == ()
    assert world.has_room("chair", "leader")
    assert world.move("leader", "chair").ok
    before = world.export_state()

    result = world.move("other", "chair")

    assert not result.ok
    assert world.parent("other") == "room"
    assert world.export_state() == before
    assert not world.has_room("chair", "other")
    assert world.seat_destination("other", "chair") == "room"
    assert world.vehicle_aboard("leader") is None


def test_companion_takes_the_other_seat_in_a_vehicle():
    world = make_world()

    assert world.move("leader", "seat_a").ok
    assert world.move("companion", "room").ok
    assert world.set_companion("companion", "leader").ok
    assert world.move("companion", "seat_b").ok
    assert world.move("leader", "seat_a").ok

    assert world.parent("leader") == "seat_a"
    assert world.parent("companion") == "seat_b"
    assert world.vehicle_aboard("companion") == "vehicle"
    assert world.seat_destination("other", "seat_a") == "vehicle"


def test_companion_takes_the_other_side_of_a_bench():
    world = make_world()

    assert world.move("leader", "bench", side="right").ok
    assert world.parent("companion") == "bench"
    assert world.seat_side("leader") == "right"
    assert world.seat_side("companion") == "left"

    refused = world.move("other", "bench", side="right")
    assert not refused.ok
    assert world.parent("other") == "room"
    assert world.set_unplaced("companion", "elsewhere").ok
    assert world.move("leader", "bench", side="left").ok
    assert world.seat_side("leader") == "left"
    assert world.seat_side("companion") is None


def test_companion_stays_beside_a_single_chair():
    world = make_world()

    assert world.move("leader", "chair").ok

    assert world.parent("companion") == "room"
    assert world.seat_destination("companion", "chair") == "room"


def test_only_operator_seat_free_companion_stays_unseated_in_vehicle():
    schema = WorldSchema.from_data(
        {
            "kinds": [{"id": "stool", "is": ["supporter"], "enterable": True}],
            "entities": [
                {"id": "room", "name": "room", "kind": "area"},
                {"id": "vehicle", "name": "vehicle", "kind": "vehicle"},
                {"id": "operator_seat", "name": "operator seat", "kind": "stool", "seat_for": "vehicle"},
                {"id": "leader", "name": "leader", "kind": "character"},
                {"id": "companion", "name": "companion", "kind": "character"},
            ],
        }
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    for entity_id, parent_id in (
        ("vehicle", "room"),
        ("operator_seat", "vehicle"),
        ("leader", "room"),
        ("companion", "room"),
    ):
        assert world.place(entity_id, parent_id).ok
    assert world.set_companion("companion", "leader").ok

    assert world.move("leader", "vehicle").ok

    assert world.parent("leader") == "vehicle"
    assert world.parent("companion") == "vehicle"
    assert world.parent("companion") != "operator_seat"


def test_seat_side_and_effect_move_refusals_leave_state_unchanged():
    world = make_world()
    assert world.move("leader", "bench", side="left").ok
    before = world.export_state()

    refused = world.apply_effects([{"move": "other", "parent": "bench", "side": "left"}])[0]

    assert not refused.ok
    assert world.export_state() == before
    assert world.seat_side("other") is None
    assert world.seat_side("missing") is None


def test_invalid_seat_positions_are_schema_errors():
    for positions, kind in (([], "stool"), (["left", "left"], "stool"), ([1], "stool"), (["left"], "container")):
        kinds = [{"id": "stool", "is": ["supporter"], "enterable": True}]
        if kind == "container":
            kinds = []
        with pytest.raises(ValueError):
            WorldSchema.from_data(
                {
                    "kinds": kinds,
                    "entities": [
                        {"id": "room", "name": "room", "kind": "area"},
                        {"id": "seat", "name": "seat", "kind": kind, "positions": positions},
                    ],
                }
            )
