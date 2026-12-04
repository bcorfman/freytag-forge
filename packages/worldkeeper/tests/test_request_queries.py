from worldkeeper import MemoryBackend, World, WorldSchema


def _world():
    schema = WorldSchema.from_data(
        {
            "kinds": [{"id": "seat", "is": ["supporter"], "enterable": True}],
            "entities": [
                {"id": "room", "name": "room", "kind": "area"},
                {"id": "chair", "name": "chair", "kind": "seat"},
                {"id": "truck", "name": "truck", "kind": "vehicle"},
                {"id": "driver_seat", "name": "driver seat", "kind": "seat", "seat_for": "truck"},
                {"id": "passenger_seat", "name": "passenger seat", "kind": "seat", "positions": ["left", "right"]},
                {"id": "alice", "name": "Alice", "kind": "character"},
                {"id": "bob", "name": "Bob", "kind": "character"},
                {"id": "group", "name": "the group", "kind": "group"},
                {"id": "coin", "name": "coin", "aliases": ["token"], "kind": "thing"},
                {"id": "part", "name": "part", "kind": "thing"},
                {"id": "hidden", "name": "hidden thing", "kind": "thing", "hidden": True},
            ],
        }
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    for entity_id, parent_id in (
        ("chair", "room"),
        ("truck", "room"),
        ("driver_seat", "truck"),
        ("passenger_seat", "truck"),
        ("alice", "room"),
        ("bob", "room"),
        ("group", "room"),
        ("coin", "room"),
        ("part", "truck"),
        ("hidden", "room"),
    ):
        assert world.place(entity_id, parent_id, part_of=entity_id == "part").ok
    return world


def test_free_place_for_seats_and_vehicles():
    world = _world()

    assert world.has_free_place("chair")
    assert world.has_free_place("truck")
    assert world.move("alice", "chair").ok
    assert not world.has_free_place("chair")
    assert world.has_free_place("truck")
    assert world.move("bob", "truck").ok
    assert world.has_free_place("truck")
    assert not world.has_free_place("hidden")
    assert not world.has_free_place("missing")


def test_things_that_can_change_hands():
    world = _world()

    assert world.can_change_hands("coin", "alice")
    assert not world.can_change_hands("truck", "alice")
    assert not world.can_change_hands("part", "alice")
    assert world.move("coin", "alice").ok
    assert world.can_change_hands("coin", "alice")
    assert world.can_change_hands("coin", "bob")
    assert not world.can_change_hands("coin", "alice", {"coin"})


def test_named_in_matches_whole_names():
    world = _world()

    assert world.named_in("Take Alice's token.", {"alice", "coin"}) == {"alice", "coin"}
    assert world.named_in("a tokenized thing", {"coin"}) == frozenset()
    assert world.named_in("the token's edge", {"coin"}) == {"coin"}
    assert world.named_in("the hidden thing", {"missing", "coin"}) == frozenset()
    assert world.named_in("the brass token", {"coin"}, replaced_names={"coin": ("brass token",)}) == {"coin"}


def test_named_in_ignores_shorter_names_inside_other_entity_names():
    schema = WorldSchema.from_data(
        {
            "entities": [
                {"id": "park", "name": "park", "kind": "area"},
                {"id": "bench", "name": "park bench", "kind": "thing"},
                {"id": "gate", "name": "gate", "kind": "thing"},
                {"id": "keypad", "name": "gate keypad", "kind": "thing"},
                {"id": "josephine", "name": "Josephine", "kind": "character"},
                {"id": "tablet", "name": "Josephine's tablet", "kind": "thing"},
            ]
        }
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    assert world.named_in("park bench", {"park", "bench"}) == {"bench"}
    assert world.named_in("gate keypad and gate", {"gate", "keypad"}) == {"gate", "keypad"}
    assert world.named_in("Josephine's tablet", {"josephine", "tablet"}) == {"josephine", "tablet"}
