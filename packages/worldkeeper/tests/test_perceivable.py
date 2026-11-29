from worldkeeper import MemoryBackend, World, WorldSchema


def make_world():
    schema = WorldSchema.from_data(
        {
            "entities": [
                {"id": "room", "name": "room", "kind": "area"},
                {"id": "other", "name": "other", "kind": "area"},
                {"id": "alice", "name": "Alice", "kind": "character"},
                {"id": "thing", "name": "coin", "kind": "thing"},
                {"id": "other_coin", "name": "coin", "kind": "thing"},
                {"id": "hidden", "name": "coin", "kind": "thing", "hidden": True},
                {"id": "missing", "name": "missing", "kind": "thing"},
                {"id": "box", "name": "box", "kind": "container", "openable": True, "open": False},
                {"id": "carried_box", "name": "carried box", "kind": "container", "openable": True, "open": False},
                {"id": "inside", "name": "inside", "kind": "thing"},
                {"id": "carried_inside", "name": "carried inside", "kind": "thing"},
                {"id": "below_hidden", "name": "below hidden", "kind": "thing"},
                {"id": "below_missing", "name": "below missing", "kind": "thing"},
                {"id": "hidden_box", "name": "hidden box", "kind": "container", "hidden": True},
                {"id": "missing_box", "name": "missing box", "kind": "container"},
                {"id": "group", "name": "group", "kind": "group"},
                {"id": "tool", "name": "tool", "kind": "thing", "aliases": ["implement"], "owner": "alice"},
            ]
        }
    )
    world = World(schema, MemoryBackend(), resolver=lambda *_: "thing")
    assert world.seed().ok
    for entity_id in (
        "alice",
        "thing",
        "hidden",
        "missing",
        "box",
        "carried_box",
        "inside",
        "carried_inside",
        "below_hidden",
        "below_missing",
        "hidden_box",
        "tool",
        "missing_box",
    ):
        assert world.place(entity_id, "room").ok
    for entity_id in ("other_coin", "group"):
        assert world.place(entity_id, "other").ok
    assert world.place("inside", "box").ok
    assert world.place("carried_inside", "carried_box").ok
    assert world.place("below_hidden", "hidden_box").ok
    assert world.place("below_missing", "missing_box").ok
    assert world.move("carried_box", "alice").ok
    assert world.set_status("missing", "missing").ok
    assert world.set_status("missing_box", "missing").ok
    return world


def test_matching_ids_uses_all_forms_and_never_resolver():
    world = make_world()
    assert set(world.matching_ids("coin")) == {"hidden", "other_coin", "thing"}
    assert world.matching_ids("implement") == ("tool",)
    assert world.matching_ids("Alice's tool") == ("tool",)
    assert world.matching_ids("room floor") == ("room",)
    assert world.matching_ids("Alice's hands") == ("alice",)
    assert world.matching_ids("") == ()
    assert world.matching_ids(None) == ()


def test_perceivable_filters_boundaries_and_includes_carried_nested_contents():
    world = make_world()
    before = world.export_state()
    visible = world.perceivable_ids("alice")
    assert "alice" in visible
    assert "thing" in visible
    assert "carried_box" in visible
    assert "carried_inside" in visible
    for entity_id in ("hidden", "below_hidden", "missing", "below_missing", "inside", "other_coin"):
        assert entity_id not in visible
    assert world.perceivable_ids("thing") == frozenset()
    assert world.perceivable_ids("group") == frozenset()
    assert world.export_state() == before


def test_perceivable_does_not_include_an_unreachable_open_or_closed_boundary():
    world = make_world()
    assert "inside" not in world.perceivable_ids("alice")


def test_matching_ids_includes_hidden_and_all_shared_matches_without_resolver(monkeypatch):
    world = make_world()
    monkeypatch.setattr(world, "resolve", lambda name: "alice")
    assert set(world.matching_ids("coin")) == {"hidden", "other_coin", "thing"}


def test_perceivable_observer_must_be_a_known_character():
    world = make_world()
    assert world.perceivable_ids("not-an-id") == frozenset()


def test_perceivable_excludes_reachable_missing_entity():
    world = make_world()
    assert world.can_reach("alice", "thing").ok
    assert world.set_status("thing", "missing").ok
    assert "thing" not in world.perceivable_ids("alice")


def test_perceivable_excludes_held_entity_inside_missing_container():
    world = make_world()
    assert "carried_inside" in world.perceivable_ids("alice")
    assert world.set_status("carried_box", "missing").ok
    assert "carried_inside" not in world.perceivable_ids("alice")


def test_perceivable_ids_removes_a_reachable_missing_entity():
    world = make_world()
    expected = world.perceivable_ids("alice") - {"thing"}
    assert world.can_reach("alice", "thing").ok
    assert world.set_status("thing", "missing").ok

    assert world.perceivable_ids("alice") == expected


def test_perceivable_ids_removes_reachable_contents_of_a_missing_held_container():
    world = make_world()
    expected = world.perceivable_ids("alice") - {"carried_box", "carried_inside"}
    assert "carried_inside" in world.perceivable_ids("alice")
    assert world.set_status("carried_box", "missing").ok

    assert world.perceivable_ids("alice") == expected


def test_must_not_see_a_placed_thing_marked_missing(monkeypatch):
    world = make_world()
    assert "thing" in world.perceivable_ids("alice")
    original_parent = world.parent("thing")
    reachable = world.can_reach("alice", "thing")
    world.backend.assert_fact(world.make_fact(predicate="wk_status", subject="thing", value="missing"))
    monkeypatch.setattr(world, "can_reach", lambda *_: reachable)

    assert world.parent("thing") == original_parent
    assert "thing" not in world.perceivable_ids("alice")


def test_must_not_see_inside_a_held_thing_marked_missing(monkeypatch):
    world = make_world()
    assert "carried_inside" in world.perceivable_ids("alice")
    assert world.parent("carried_inside") == "carried_box"
    assert world.parent("carried_box") == "alice"
    reachable = world.can_reach("alice", "carried_inside")
    world.backend.assert_fact(world.make_fact(predicate="wk_status", subject="carried_box", value="missing"))
    monkeypatch.setattr(world, "can_reach", lambda *_: reachable)

    assert world.parent("carried_inside") == "carried_box"
    assert world.parent("carried_box") == "alice"
    assert "carried_inside" not in world.perceivable_ids("alice")
