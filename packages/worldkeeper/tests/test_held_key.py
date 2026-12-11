from worldkeeper import MemoryBackend, World, WorldSchema


def _world():
    schema = WorldSchema.from_data(
        {
            "entities": [
                {"id": "room", "name": "room", "kind": "area"},
                {"id": "hero", "name": "hero", "kind": "character"},
                {"id": "other", "name": "other", "kind": "character"},
                {"id": "bag", "name": "bag", "kind": "container"},
                {
                    "id": "target",
                    "name": "target",
                    "kind": "thing",
                    "axes": [{"poles": ["locked", "unlocked"], "initial": "locked"}],
                },
                {"id": "key_a", "name": "key a", "kind": "thing", "opens": ["target"]},
                {"id": "key_z", "name": "key z", "kind": "thing", "opens": ["target"]},
                {"id": "untied", "name": "untied", "kind": "thing"},
            ]
        }
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    for entity_id in ("hero", "other", "bag", "target", "key_a", "key_z", "untied"):
        assert world.move(entity_id, "room").ok
    return world


def test_held_key_returns_first_tied_key_by_sorted_id():
    world = _world()
    assert world.move("key_z", "hero").ok

    assert world.key_held_for("target", "hero") == "key_z"


def test_held_key_finds_key_inside_held_bag():
    world = _world()
    assert world.move("bag", "hero").ok
    assert world.move("key_a", "bag").ok

    assert world.key_held_for("target", "hero") == "key_a"


def test_held_key_ignores_key_lying_in_room():
    world = _world()

    assert world.key_held_for("target", "hero") is None


def test_held_key_ignores_key_held_by_someone_else():
    world = _world()
    assert world.move("key_a", "other").ok

    assert world.key_held_for("target", "hero") is None


def test_held_key_ignores_untied_key():
    world = _world()
    assert world.move("untied", "hero").ok

    assert world.key_held_for("target", "hero") is None


def test_held_key_unknown_ids_and_none_holder_return_none():
    world = _world()

    assert world.key_held_for("missing", "hero") is None
    assert world.key_held_for("target", "missing") is None
    assert world.key_held_for("target", None) is None
