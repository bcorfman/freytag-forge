from worldkeeper import MemoryBackend, World, WorldSchema


def make_world():
    schema = WorldSchema.from_data(
        {
            "kinds": [{"id": "stool", "is": ["supporter"], "enterable": True}],
            "entities": [
                {"id": "room", "name": "room", "kind": "area"},
                {"id": "truck", "name": "truck", "kind": "vehicle"},
                {
                    "id": "operator_seat",
                    "name": "operator seat",
                    "kind": "stool",
                    "seat_for": "truck",
                },
                {"id": "a_passenger_seat", "name": "passenger seat", "kind": "stool"},
                {"id": "leader", "name": "leader", "kind": "character"},
                {"id": "companion", "name": "companion", "kind": "character"},
                {"id": "other", "name": "other", "kind": "character"},
            ],
        }
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    for entity_id, parent_id in (
        ("truck", "room"),
        ("operator_seat", "truck"),
        ("a_passenger_seat", "truck"),
        ("leader", "room"),
        ("companion", "room"),
        ("other", "room"),
    ):
        assert world.place(entity_id, parent_id).ok
    return world


def test_truck_character_is_always_seated():
    world = make_world()

    assert world.move("leader", "truck").ok
    assert world.parent("leader") == "operator_seat"
    assert world.current_seat("leader") == "operator_seat"
    assert world.seat_anchor("operator_seat") == "truck"


def test_truck_full_vehicle_refuses():
    world = make_world()
    assert world.move("leader", "truck").ok
    assert world.move("companion", "truck").ok
    before = world.export_state()

    refused = world.move("other", "truck")

    assert not refused.ok
    assert world.export_state() == before
    assert world.parent("other") == "room"


def test_truck_operator_seat_first():
    world = make_world()

    assert world.vehicle_seats("truck") == ("operator_seat", "a_passenger_seat")
    assert world.move("leader", "truck").ok
    assert world.parent("leader") == "operator_seat"
    assert world.move("companion", "truck").ok
    assert world.parent("companion") == "a_passenger_seat"


def test_truck_story_effect_seats_a_character():
    world = make_world()

    applied = world.apply_effects([{"move": "leader", "parent": "truck"}])

    assert applied[0].ok
    assert world.parent("leader") == "operator_seat"

    assert world.move("companion", "truck").ok
    before = world.export_state()
    refused = world.apply_effects([{"move": "other", "parent": "truck"}])

    assert not refused[0].ok
    assert world.export_state() == before
    assert world.parent("other") == "room"


def test_move_to_vehicle_travels_to_a_reachable_vehicle_and_seats_the_person():
    world = make_world()

    result = world.move_to_vehicle("leader", "truck", ("room",))

    assert result.ok
    assert world.parent("leader") == "operator_seat"


def test_move_to_vehicle_refuses_an_unreachable_vehicle_without_moving():
    world = make_world()
    before = world.export_state()

    result = world.move_to_vehicle("leader", "truck", ("other room",))

    assert not result.ok
    assert result.reason == "place_unreachable"
    assert world.export_state() == before
