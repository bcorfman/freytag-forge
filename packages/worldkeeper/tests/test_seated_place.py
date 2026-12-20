from worldkeeper import MemoryBackend, World, WorldSchema


def make_world():
    schema = WorldSchema.from_data(
        {
            "kinds": [
                {"id": "stool", "is": ["supporter"], "enterable": True},
            ],
            "entities": [
                {"id": "room", "name": "room", "kind": "area"},
                {"id": "other_room", "name": "other room", "kind": "area"},
                {"id": "desk", "name": "desk", "kind": "supporter"},
                {"id": "chair", "name": "chair", "kind": "stool", "seat_for": "desk"},
                {"id": "vehicle", "name": "vehicle", "kind": "vehicle"},
                {
                    "id": "vehicle_seat",
                    "name": "vehicle seat",
                    "kind": "stool",
                    "seat_for": "vehicle",
                },
                {"id": "person", "name": "person", "kind": "character"},
            ],
        }
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    for entity_id, parent_id in (
        ("desk", "room"),
        ("chair", "room"),
        ("vehicle", "room"),
        ("vehicle_seat", "vehicle"),
        ("person", "room"),
    ):
        assert world.place(entity_id, parent_id).ok
    return world


def test_restates_seated_place_accepts_seat_anchor_and_area():
    world = make_world()
    assert world.move("person", "chair").ok

    assert world.restates_seated_place("person", "chair")
    assert world.restates_seated_place("person", "desk")
    assert world.restates_seated_place("person", "room")


def test_restates_seated_place_rejects_other_area():
    world = make_world()
    assert world.move("person", "chair").ok

    assert not world.restates_seated_place("person", "other_room")


def test_restates_seated_place_rejects_unseated_entity():
    world = make_world()

    assert not world.restates_seated_place("person", "chair")


def test_restates_seated_place_rejects_unknown_place():
    world = make_world()
    assert world.move("person", "chair").ok

    assert not world.restates_seated_place("person", "unknown_place")


def test_restates_seated_place_rejects_vehicle_seat():
    world = make_world()
    assert world.move("person", "vehicle_seat").ok

    assert not world.restates_seated_place("person", "vehicle_seat")
    assert not world.restates_seated_place("person", "vehicle")
    assert not world.restates_seated_place("person", "room")


def test_restates_seated_place_rejects_unknown_entity():
    world = make_world()

    assert not world.restates_seated_place("unknown_person", "room")
