from worldkeeper import MemoryBackend, World, WorldSchema


def _world():
    schema = WorldSchema.from_data(
        {
            "entities": [
                {"id": "kitchen", "name": "kitchen", "kind": "area"},
                {"id": "box", "name": "box", "kind": "container"},
                {"id": "pages", "name": "manuscript pages", "kind": "thing"},
                {"id": "alice", "name": "Alice", "kind": "character"},
                {"id": "loose", "name": "loose thing", "kind": "thing"},
            ]
        }
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    assert world.place("box", "kitchen").ok
    assert world.place("pages", "box").ok
    assert world.place("alice", "kitchen").ok
    return world


def test_floor_area_is_the_area_that_holds_a_thing():
    assert _world().floor_area("pages") == "kitchen"


def test_floor_area_of_a_held_thing_is_the_holders_area():
    world = _world()
    assert world.move("pages", "alice").ok
    assert world.floor_area("pages") == "kitchen"


def test_floor_area_of_an_area_is_itself():
    assert _world().floor_area("kitchen") == "kitchen"


def test_floor_area_is_none_when_not_placed():
    assert _world().floor_area("loose") is None
