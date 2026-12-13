from worldkeeper import Fact, MemoryBackend, World, WorldSchema


def make_world():
    schema = WorldSchema.from_data(
        {
            "entities": [
                {"id": "house", "name": "house", "kind": "area"},
                {
                    "id": "closed_room",
                    "name": "closed room",
                    "kind": "area",
                    "parent": "house",
                    "contents": ["photograph"],
                },
                {"id": "alice", "name": "Alice", "kind": "character"},
                {"id": "club", "name": "club", "kind": "group"},
                {"id": "box", "name": "box", "kind": "container", "contents": ["token"]},
                {"id": "bag", "name": "bag", "kind": "container"},
                {"id": "vase", "name": "vase", "kind": "thing"},
                {"id": "vehicle", "name": "vehicle", "kind": "vehicle", "enterable": True},
                {
                    "id": "seat",
                    "name": "seat",
                    "kind": "supporter",
                    "enterable": True,
                    "seat_for": "vehicle",
                    "positions": ["driver"],
                },
                {"id": "person_in_vehicle", "name": "driver", "kind": "character"},
                {"id": "console", "name": "console", "kind": "thing"},
                {"id": "other_contents", "name": "other contents", "kind": "thing"},
                {"id": "ancestor", "name": "ancestor", "kind": "container"},
                {"id": "nested_kept", "name": "nested kept", "kind": "thing"},
                {"id": "ancestor_other", "name": "ancestor other", "kind": "thing"},
                {"id": "hidden_start", "name": "hidden start", "kind": "thing", "hidden": True},
                {
                    "id": "axis_thing",
                    "name": "axis thing",
                    "kind": "thing",
                    "axes": [{"poles": ["left", "right"], "initial": "left"}],
                },
            ]
        }
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    for entity_id in ("alice", "club", "box", "bag", "vase", "vehicle", "ancestor", "hidden_start", "axis_thing"):
        assert world.place(entity_id, "house").ok
    assert world.place("seat", "vehicle").ok
    assert world.place("person_in_vehicle", "seat").ok
    assert world.place("console", "vehicle").ok
    assert world.place("other_contents", "vehicle").ok
    assert world.place("nested_kept", "ancestor").ok
    assert world.place("ancestor_other", "ancestor").ok
    return world


def test_held_thing_and_its_contents_stay():
    world = make_world()
    assert world.move("bag", "alice").ok
    assert world.place("closed_room_photograph", "bag").ok
    retired = world.retire_things((), ("house",))
    assert "bag" not in retired
    assert "closed_room_photograph" not in retired


def test_thing_in_closed_area_resets_to_declared_start():
    world = make_world()
    assert world.move("closed_room_photograph", "box").ok
    retired = world.retire_things((), ())
    assert "closed_room_photograph" in retired
    assert world.parent("closed_room_photograph") == "closed_room"
    assert world.relation("closed_room_photograph") == "in"


def test_contents_child_gets_its_declared_parent_back():
    world = make_world()
    token = "box_token"
    assert world.move(token, "bag").ok
    assert token in world.retire_things((), ())
    assert world.parent(token) == "box"


def test_invented_thing_is_deleted_with_its_memory_entry():
    world = make_world()
    created = world.create("temporary", parent="house", player_turn=True)
    assert created.ok
    assert created.id in world.retire_things((), ())
    assert not world.exists(created.id)
    assert not any(fact.value == f"addition:{created.id}" for fact in world.backend.matching("wk_memory"))


def test_thing_in_root_ids_stays():
    world = make_world()
    assert "vase" not in world.retire_things(("vase",), ())
    assert world.parent("vase") == "house"


def test_vehicle_a_person_sits_in_stays_with_its_contents():
    world = make_world()
    retired = world.retire_things((), ())
    assert all(
        entity_id not in retired for entity_id in ("vehicle", "seat", "person_in_vehicle", "console", "other_contents")
    )
    assert world.parent("person_in_vehicle") == "seat"
    assert world.parent("console") == "vehicle"
    assert world.parent("other_contents") == "vehicle"


def test_ancestor_of_a_kept_thing_stays_without_its_other_contents():
    world = make_world()
    assert "ancestor_other" in world.retire_things(("nested_kept",), ())
    assert world.parent("ancestor") == "house"
    assert world.parent("nested_kept") == "ancestor"


def test_things_with_no_place_are_left_alone():
    world = make_world()
    for fact in world._facts("wk_parent", "vase"):
        world.backend.retract_fact(fact)
    retired = world.retire_things((), ())
    assert "vase" not in retired
    assert world.exists("vase")


def test_people_groups_and_areas_are_never_retired():
    world = make_world()
    retired = world.retire_things((), ())
    assert all(entity_id not in retired for entity_id in ("house", "closed_room", "alice", "club"))
    assert world.exists("house")
    assert world.exists("closed_room")
    assert world.exists("alice")
    assert world.exists("club")


def test_retire_twice_changes_nothing():
    world = make_world()
    assert world.move("closed_room_photograph", "box").ok
    assert "closed_room_photograph" in world.retire_things((), ())
    assert world.retire_things((), ("house",)) == ()


def test_story_facts_are_not_touched():
    world = make_world()
    story_fact = Fact("story_seen", "closed_room_photograph", value="true")
    world.backend.assert_fact(story_fact)
    world.move("closed_room_photograph", "box")
    world.retire_things((), ())
    assert story_fact in world.backend.matching("story_seen")
