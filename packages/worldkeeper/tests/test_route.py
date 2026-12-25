from worldkeeper import MemoryBackend, World, WorldSchema


def make_world():
    schema = WorldSchema.from_data(
        {
            "entities": [
                {"id": "house", "name": "house", "kind": "area"},
                {"id": "kitchen", "name": "kitchen", "kind": "area", "parent": "house"},
                {"id": "back_hall", "name": "back hall", "kind": "area", "parent": "house"},
                {"id": "outside", "name": "outside", "kind": "area"},
                {"id": "side_yard", "name": "side yard", "kind": "area", "parent": "outside"},
                {"id": "truck", "name": "truck", "kind": "area", "parent": "outside"},
                {"id": "driver_seat", "name": "driver seat", "kind": "area", "parent": "truck"},
            ],
        }
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    return world


THROUGH = {"side_yard": "back_hall"}


def test_a_place_reached_through_another_is_walked_through_it_and_its_outer_places():
    assert make_world().route("kitchen", "side_yard", THROUGH) == ("back_hall", "outside", "side_yard")


def test_a_nested_place_is_walked_outermost_first():
    world = make_world()

    assert world.route("kitchen", "truck", {}) == ("outside", "truck")
    assert world.route("kitchen", "driver_seat", {}) == ("outside", "truck", "driver_seat")


def test_a_sibling_place_is_one_hop():
    assert make_world().route("kitchen", "back_hall", {}) == ("back_hall",)


def test_the_walk_skips_the_place_she_already_stands_in():
    world = make_world()

    assert world.route("back_hall", "side_yard", THROUGH) == ("outside", "side_yard")
    assert world.route("truck", "driver_seat", {}) == ("driver_seat",)


def test_walking_back_inside_enters_the_outer_place_first():
    assert make_world().route("side_yard", "kitchen", {}) == ("house", "kitchen")


def test_no_route_to_the_place_she_is_in_or_to_an_unknown_place():
    world = make_world()

    assert world.route("kitchen", "kitchen", THROUGH) == ()
    assert world.route("kitchen", "nowhere", THROUGH) == ()
    assert world.route("nowhere", "kitchen", THROUGH) == ()


def test_a_loop_in_the_through_map_still_ends():
    assert make_world().route("kitchen", "side_yard", {"side_yard": "back_hall", "back_hall": "side_yard"})
