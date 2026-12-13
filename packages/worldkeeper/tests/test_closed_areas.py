from worldkeeper import MemoryBackend, World, WorldSchema


def make_world():
    schema = WorldSchema.from_data(
        {
            "entities": [
                {"id": "root", "name": "root", "kind": "area"},
                {"id": "closed", "name": "closed", "kind": "area", "parent": "root"},
                {"id": "child", "name": "child", "kind": "area", "parent": "closed"},
                {"id": "other", "name": "other", "kind": "area"},
                {"id": "hero", "name": "hero", "kind": "character"},
            ]
        }
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    assert world.place("hero", "root").ok
    return world


def routes():
    return (("root", "closed", "shut"), ("root", "other", "shut"))


def test_closed_area_is_neither_reachable_nor_shut():
    world = make_world()
    reachable, shut = world.reachable_areas("root", routes(), "hero", closed={"closed"})
    assert "closed" not in reachable
    assert "closed" not in shut


def test_a_child_of_a_closed_area_is_still_reachable():
    world = make_world()
    reachable, _ = world.reachable_areas("root", routes(), "hero", closed={"closed"})
    assert "child" in reachable


def test_no_closed_argument_matches_the_old_result():
    world = make_world()
    expected = world.reachable_areas("root", routes(), "hero")
    assert world.reachable_areas("root", routes(), "hero", closed=frozenset()) == expected
