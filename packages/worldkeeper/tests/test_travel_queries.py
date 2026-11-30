from worldkeeper import MemoryBackend, World, WorldSchema


def make_world():
    schema = WorldSchema.from_data(
        {
            "kinds": [{"id": "seat", "is": ["supporter"], "enterable": True}],
            "entities": [
                {"id": "town", "name": "town", "kind": "area"},
                {"id": "room", "name": "room", "kind": "area", "parent": "town"},
                {"id": "other_room", "name": "other room", "kind": "area", "parent": "town"},
                {"id": "vehicle", "name": "vehicle", "kind": "vehicle"},
                {"id": "other_vehicle", "name": "other vehicle", "kind": "vehicle"},
                {"id": "seat", "name": "seat", "kind": "seat"},
                {"id": "leader", "name": "leader", "kind": "character"},
                {"id": "companion", "name": "companion", "kind": "character"},
                {"id": "far_companion", "name": "far companion", "kind": "character"},
                {"id": "second_companion", "name": "second companion", "kind": "character"},
                {"id": "group", "name": "group", "kind": "group"},
                {"id": "box", "name": "box", "kind": "container"},
                {"id": "inside", "name": "inside", "kind": "thing"},
            ],
        }
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    for entity_id, parent_id in (
        ("vehicle", "room"),
        ("other_vehicle", "other_room"),
        ("seat", "room"),
        ("leader", "room"),
        ("companion", "room"),
        ("far_companion", "other_room"),
        ("second_companion", "room"),
        ("group", "room"),
        ("box", "room"),
        ("inside", "box"),
    ):
        assert world.place(entity_id, parent_id).ok
    assert world.set_companion("companion", "leader").ok
    assert world.set_companion("second_companion", "leader").ok
    return world


def test_travel_companion_enters_a_vehicle_with_the_leader():
    world = make_world()

    assert world.move("leader", "vehicle").ok

    assert world.parent("leader") == "vehicle"
    assert world.parent("companion") == "vehicle"
    assert world.move("leader", "room").ok
    assert world.move("leader", "other_room").ok
    assert world.parent("companion") == "other_room"


def test_travel_companion_stays_off_a_seat_the_leader_takes():
    world = make_world()

    assert world.move("leader", "seat").ok

    assert world.parent("leader") == "seat"
    assert world.parent("companion") == "room"


def test_travel_effect_move_into_a_vehicle_takes_the_companion_into_it():
    world = make_world()

    result = world.apply_effects([{"move": "leader", "parent": "other_vehicle"}])[0]

    assert result.ok
    assert world.parent("leader") == "other_vehicle"
    assert world.parent("companion") == "other_vehicle"


def test_travel_companion_enters_the_vehicle_when_leader_takes_a_seat():
    world = make_world()
    assert world.place("seat", "vehicle").ok

    assert world.move("leader", "seat").ok

    assert world.parent("leader") == "seat"
    assert world.parent("companion") == "vehicle"


def test_travel_leave_keeps_a_named_companion():
    world = make_world()

    assert world.move("leader", "other_room", leave=("companion", "missing")).ok

    assert world.parent("leader") == "other_room"
    assert world.parent("companion") == "room"
    assert world.parent("second_companion") == "other_room"


def test_travel_place_carries_nobody():
    world = make_world()

    assert world.place("leader", "other_room").ok

    assert world.parent("leader") == "other_room"
    assert world.parent("companion") == "room"


def test_travel_queries():
    world = make_world()
    annex = world.create("annex", parent="room", kind="area")
    nested = world.create("nested", parent=annex.id, kind="area")
    nested_group = world.create("nested group", parent=nested.id, kind="group")
    nested_person = world.create("nested person", parent=nested_group.id, kind="character")
    nested_vehicle = world.create("nested vehicle", parent="box", kind="vehicle")
    nested_box_person = world.create("nested box person", parent=nested_vehicle.id, kind="character")
    assert annex.ok and nested.ok and nested_group.ok and nested_person.ok
    assert nested_vehicle.ok and nested_box_person.ok

    assert world.areas_within("room") == tuple(sorted((annex.id, nested.id, "room")))
    assert world.areas_within("vehicle") == ()
    assert world.areas_within("missing") == ()
    assert world.smallest_common_area(nested_person.id, nested_box_person.id) == "room"
    assert world.smallest_common_area(nested_person.id, nested.id) == nested.id
    assert world.smallest_common_area("nested_person", "missing") is None
    assert world.smallest_common_area("leader", "far_companion") == "town"
    assert world.carried_characters("box") == (nested_box_person.id,)
    assert world.carried_characters("missing") == ()
    assert world.carried_characters(nested_group.id) == (nested_person.id,)

    assert world.move("leader", "other_room").ok
    assert world.parent("companion") == "other_room"
    assert world.parent("far_companion") == "other_room"


def test_travel_reachable_areas():
    world = make_world()
    gated = world.create("gated", parent="town", kind="area")
    below = world.create("below", parent=gated.id, kind="area")
    chained = world.create("chained", parent="town", kind="area")
    shut = world.create("shut", parent="town", kind="area")
    assert gated.ok and below.ok and chained.ok and shut.ok

    routes = (
        ("room", gated.id, "open"),
        (gated.id, chained.id, "free"),
        ("room", shut.id, "shut"),
    )
    reachable, closed = world.reachable_areas("room", routes, "leader")
    assert {"room", gated.id, below.id, chained.id} <= reachable
    assert shut.id in closed

    blocked_routes = (
        ("room", gated.id, "free"),
        ("room", gated.id, "shut"),
        (gated.id, chained.id, "free"),
        ("room", shut.id, "shut"),
    )
    reachable, closed = world.reachable_areas("room", blocked_routes, gated.id)
    assert {"room", gated.id, below.id, chained.id} <= reachable
    assert shut.id in closed

    assert world.reachable_areas("missing", routes, "leader") == (frozenset(), frozenset())
    assert world.reachable_areas("room", (("missing", "gated", "free"),), "leader") == (
        frozenset({"room"}),
        frozenset(),
    )
