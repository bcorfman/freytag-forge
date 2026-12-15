from worldkeeper import MemoryBackend, World, WorldSchema


def _world():
    schema = WorldSchema.from_data(
        {
            "kinds": [{"id": "stool", "is": ["supporter"], "enterable": True}],
            "entities": [
                {"id": "room", "name": "room", "kind": "area"},
                {"id": "other", "name": "other", "kind": "area"},
                {"id": "person", "name": "person", "kind": "character"},
                {"id": "crowd", "name": "crowd", "kind": "group"},
                {"id": "plain", "name": "plain", "kind": "thing"},
                {"id": "stool", "name": "stool", "kind": "stool"},
                {"id": "container", "name": "container", "kind": "container", "enterable": True},
                {"id": "far-thing", "name": "far thing", "kind": "thing"},
            ],
        }
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    for entity_id, parent_id in (
        ("person", "room"),
        ("crowd", "room"),
        ("plain", "room"),
        ("stool", "room"),
        ("container", "room"),
        ("far-thing", "other"),
    ):
        assert world.place(entity_id, parent_id).ok
    return world


def test_unplaceable_move_reason_rules():
    world = _world()

    assert world.unplaceable_move_reason("person", None) == "no_such_place"
    assert world.unplaceable_move_reason("crowd", None) == "no_such_place"
    assert world.unplaceable_move_reason("person", "nope-not-an-id") == "no_such_place"
    assert world.unplaceable_move_reason("plain", None) is None
    assert world.unplaceable_move_reason("plain", "far-thing") is None
    assert world.unplaceable_move_reason("person", "plain") == "cannot_hold_person"
    assert world.unplaceable_move_reason("crowd", "plain") == "cannot_hold_person"
    assert world.unplaceable_move_reason("person", "stool") is None
    assert world.unplaceable_move_reason("person", "container") is None
    assert world.unplaceable_move_reason("person", "far-thing") is None
    assert world.unplaceable_move_reason("person", "other") is None
    assert world.unplaceable_move_reason("person", "room") is None
    world.exists = lambda _entity_id: True
    assert world.unplaceable_move_reason("person", None) == "no_such_place"
