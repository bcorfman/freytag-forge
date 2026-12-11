from worldkeeper import MemoryBackend, World, WorldSchema


def _schema_data():
    return {
        "entities": [
            {"id": "room", "name": "room", "kind": "area"},
            {"id": "hero", "name": "hero", "kind": "character"},
            {
                "id": "target",
                "name": "target",
                "kind": "thing",
                "axes": [{"poles": ["locked", "unlocked"], "initial": "locked"}],
            },
            {
                "id": "other_target",
                "name": "other target",
                "kind": "thing",
                "axes": [{"poles": ["locked", "unlocked"], "initial": "unlocked"}],
            },
            {
                "id": "plain",
                "name": "plain",
                "kind": "thing",
                "axes": [{"poles": ["red", "blue"], "initial": "red"}],
            },
            {"id": "key_a", "name": "key a", "kind": "thing", "opens": ["target"]},
            {"id": "key_b", "name": "key b", "kind": "thing", "opens": ["other_target"]},
        ]
    }


def _world():
    world = World(WorldSchema.from_data(_schema_data()), MemoryBackend())
    assert world.seed().ok
    for entity_id in ("hero", "target", "other_target", "plain", "key_a", "key_b"):
        assert world.move(entity_id, "room").ok
    return world


def test_set_opens_adds_dynamic_tie():
    world = _world()

    result = world.set_opens("plain", "target")

    assert result.ok
    assert world.opens("plain") == ("target",)


def test_set_opens_refuses_unknown_key():
    result = _world().set_opens("missing", "target")

    assert not result.ok


def test_set_opens_refuses_unknown_target():
    result = _world().set_opens("plain", "missing")

    assert not result.ok


def test_set_opens_refuses_non_lockable_target():
    result = _world().set_opens("plain", "hero")

    assert not result.ok


def test_set_opens_refuses_itself():
    result = _world().set_opens("target", "target")

    assert not result.ok


def test_set_opens_survives_rebuild_from_same_facts():
    world = _world()
    assert world.set_opens("plain", "target").ok

    rebuilt = World(world.schema, world.backend)

    assert rebuilt.opens("plain") == ("target",)


def test_set_opens_keys_for_includes_dynamic_tie():
    world = _world()
    assert world.set_opens("plain", "target").ok

    assert world.keys_for("target") == ("key_a", "plain")


def test_set_opens_unlock_uses_tied_key_and_refuses_untied_one():
    world = _world()
    assert world.set_opens("plain", "target").ok
    assert world.move("plain", "hero").ok
    assert world.move("key_b", "hero").ok

    assert world.unlock("plain", "target", by="hero").ok
    assert world.unlock("key_b", "target", by="hero").reason == "key does not open that"
