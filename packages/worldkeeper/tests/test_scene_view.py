from worldkeeper import MemoryBackend, World, WorldSchema


def make_world():
    schema = WorldSchema.from_data(
        {
            "kinds": [{"id": "stool", "is": ["supporter"], "enterable": True}],
            "entities": [
                {"id": "lobby", "name": "lobby", "kind": "area"},
                {"id": "hall", "name": "hall", "kind": "area", "parent": "lobby"},
                {
                    "id": "observer",
                    "name": "observer",
                    "kind": "character",
                    "axes": [{"name": "mood", "poles": ["calm", "tense"], "initial": "calm"}],
                },
                {"id": "coin", "name": "coin", "kind": "thing"},
                {"id": "box", "name": "box", "kind": "container", "openable": True, "open": False},
                {"id": "hidden", "name": "hidden", "kind": "thing", "hidden": True},
                {"id": "missing", "name": "missing", "kind": "thing"},
                {"id": "bench", "name": "bench", "kind": "stool", "positions": ["left", "right"]},
                {"id": "guest", "name": "guest", "kind": "character"},
                {"id": "far", "name": "far", "kind": "area", "parent": "hall"},
            ],
        }
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    for entity_id, parent_id in (
        ("observer", "hall"),
        ("coin", "hall"),
        ("box", "hall"),
        ("hidden", "hall"),
        ("missing", "hall"),
        ("bench", "hall"),
        ("guest", "hall"),
    ):
        assert world.place(entity_id, parent_id).ok
    assert world.set_status("missing", "missing").ok
    assert world.set_axis("observer", "tense").ok
    assert world.set_status("observer", "incapacitated").ok
    assert world.set_conditions("observer", ["tired", "alert"]).ok
    return world


def test_scene_view_lists_what_the_observer_perceives():
    world = make_world()

    entries = world.scene_view("observer")

    assert [entry.entity_id for entry in entries] == ["bench", "box", "coin", "guest", "observer"]
    observer = next(entry for entry in entries if entry.entity_id == "observer")
    assert observer.parent_id == "hall"
    assert observer.relation == "in"
    assert observer.axes == (
        ("calm", "tense", ("calm", "tense")),
        ("captive", "free", ("captive", "free")),
    )
    assert observer.status == "incapacitated"
    assert observer.conditions == ("tired", "alert")
    assert world.scene_view("unknown") == ()
    assert world.scene_view("coin") == ()


def test_scene_view_reports_seat_positions():
    world = make_world()
    assert world.move("guest", "bench", side="right").ok

    bench = next(entry for entry in world.scene_view("observer") if entry.entity_id == "bench")

    assert bench.seats == (("left", None), ("right", "guest"))


def test_custody_names_each_holder():
    world = make_world()
    assert world.move("coin", "observer").ok
    assert world.move("box", "observer").ok
    world.backend.assert_fact(world.make_fact("wk_parent", "hidden", value="observer"))
    world.backend.assert_fact(world.make_fact("wk_parent", "missing", value="observer"))

    assert world.custody(["coin", "coin", "box", "hidden", "missing", "observer", "hall"]) == (
        ("box", "observer"),
        ("coin", "observer"),
    )


def test_areas_by_closeness_orders_by_tree_steps():
    world = make_world()

    assert world.areas_by_closeness("hall", ["far", "lobby", "hall", "lobby", "unknown"]) == (
        "far",
        "lobby",
    )
    assert world.areas_by_closeness("observer", ["far", "lobby"]) == ()


def test_placed_people_lists_people_with_a_place_text_in_scene_view_order():
    world = make_world()
    assert world.place("guest", "hall", text="at the door").ok

    assert world.placed_people("observer") == (("guest", "at the door"),)
    assert all(entity_id != "coin" for entity_id, _text in world.placed_people("observer"))

    assert world.place("observer", "hall", text="by the bench").ok
    assert world.placed_people("observer") == (
        ("guest", "at the door"),
        ("observer", "by the bench"),
    )
