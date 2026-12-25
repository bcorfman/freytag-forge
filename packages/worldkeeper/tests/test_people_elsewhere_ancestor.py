from worldkeeper import MemoryBackend, World, WorldSchema


def make_world(*, hero_in: str, frank_in: str):
    entities = [
        {"id": "house", "name": "house", "kind": "area"},
        {"id": "kitchen", "name": "kitchen", "kind": "area", "parent": "house"},
        {"id": "outside", "name": "outside", "kind": "area"},
        {"id": "side_yard", "name": "side yard", "kind": "area", "parent": "outside"},
        {"id": "hero", "name": "hero", "kind": "character"},
        {"id": "frank", "name": "Frank", "kind": "character"},
    ]
    world = World(WorldSchema.from_data({"entities": entities}), MemoryBackend())
    assert world.seed().ok
    assert world.move("hero", hero_in).ok
    assert world.move("frank", frank_in).ok
    return world


AREAS = {"house", "kitchen", "outside", "side_yard"}


def test_a_person_in_the_wider_place_around_the_observer_is_not_elsewhere():
    world = make_world(hero_in="side_yard", frank_in="outside")

    assert world.people_elsewhere("hero", {"frank"}, AREAS) == frozenset()


def test_a_person_in_another_part_of_the_map_is_still_elsewhere():
    world = make_world(hero_in="kitchen", frank_in="outside")

    assert world.people_elsewhere("hero", {"frank"}, AREAS) == {"frank"}


def test_a_person_in_a_smaller_place_inside_the_observers_place_is_still_elsewhere():
    world = make_world(hero_in="outside", frank_in="side_yard")

    assert world.people_elsewhere("hero", {"frank"}, AREAS) == {"frank"}
