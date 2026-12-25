from worldkeeper import MemoryBackend, World, WorldSchema

HOPS = ("back_hall", "outside", "side_yard")


def make_world(*, officer_in: str | None = None, frank_in: str | None = None):
    entities = [
        {"id": "house", "name": "house", "kind": "area"},
        {"id": "kitchen", "name": "kitchen", "kind": "area", "parent": "house"},
        {"id": "back_hall", "name": "back hall", "kind": "area", "parent": "house"},
        {"id": "outside", "name": "outside", "kind": "area"},
        {"id": "side_yard", "name": "side yard", "kind": "area", "parent": "outside"},
        {"id": "claire", "name": "Claire", "kind": "character"},
        {"id": "officer", "name": "officer", "kind": "character"},
        {"id": "frank", "name": "Frank", "kind": "character"},
    ]
    world = World(WorldSchema.from_data({"entities": entities}), MemoryBackend())
    assert world.seed().ok
    for entity_id, place in (("claire", "kitchen"), ("officer", officer_in), ("frank", frank_in)):
        if place is not None:
            assert world.move(entity_id, place).ok
    return world


BLOCKERS = frozenset({"officer"})


def test_a_clear_route_is_walked_to_the_end():
    assert make_world().walk_stop("kitchen", HOPS, closed=frozenset(), blockers=BLOCKERS) == ("side_yard", None, None)


def test_a_closed_place_stops_her_before_it():
    assert make_world().walk_stop("kitchen", HOPS, closed=frozenset({"outside"}), blockers=BLOCKERS) == (
        "back_hall",
        "closed",
        "outside",
    )


def test_a_closed_first_place_leaves_her_where_she_started():
    assert make_world().walk_stop("kitchen", HOPS, closed=frozenset({"back_hall"}), blockers=BLOCKERS) == (
        "kitchen",
        "closed",
        "back_hall",
    )


def test_a_blocking_person_in_the_way_stops_her_before_that_place():
    world = make_world(officer_in="back_hall")

    assert world.walk_stop("kitchen", HOPS, closed=frozenset(), blockers=BLOCKERS) == ("kitchen", "person", "officer")


def test_a_blocking_person_further_on_stops_her_at_the_last_clear_place():
    world = make_world(officer_in="outside")

    assert world.walk_stop("kitchen", HOPS, closed=frozenset(), blockers=BLOCKERS) == ("back_hall", "person", "officer")


def test_a_blocking_person_in_the_place_she_starts_in_does_not_stop_her():
    world = make_world(officer_in="kitchen")

    assert world.walk_stop("kitchen", HOPS, closed=frozenset(), blockers=BLOCKERS) == ("side_yard", None, None)


def test_a_person_who_is_not_a_blocker_never_stops_her():
    world = make_world(frank_in="outside")

    assert world.walk_stop("kitchen", HOPS, closed=frozenset(), blockers=BLOCKERS) == ("side_yard", None, None)


def test_no_hops_means_she_stays_put():
    assert make_world().walk_stop("kitchen", (), closed=frozenset(), blockers=BLOCKERS) == ("kitchen", None, None)
