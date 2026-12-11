import pytest

from worldkeeper import MemoryBackend, SchemaError, World, WorldSchema


def _schema_data(**overrides):
    entities = [
        {"id": "room", "name": "room", "kind": "area"},
        {"id": "hero", "name": "hero", "kind": "character"},
        {"id": "bag", "name": "bag", "kind": "container"},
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
    for entity_id, changes in overrides.items():
        next(entity for entity in entities if entity["id"] == entity_id).update(changes)
    return {"entities": entities}


def _world():
    world = World(WorldSchema.from_data(_schema_data()), MemoryBackend())
    assert world.seed().ok
    for entity_id in ("hero", "bag", "target", "other_target", "plain", "key_a", "key_b"):
        assert world.move(entity_id, "room").ok
    return world


def test_lock_schema_accepts_key_opening_lockable_target():
    schema = WorldSchema.from_data(_schema_data())

    assert schema.entities["key_a"].opens == ("target",)


def test_lock_schema_rejects_unknown_open_target():
    with pytest.raises(SchemaError, match="key_a.*missing"):
        WorldSchema.from_data(_schema_data(key_a={"opens": ["missing"]}))


def test_lock_schema_rejects_non_lockable_target():
    with pytest.raises(SchemaError, match="key_a.*plain"):
        WorldSchema.from_data(_schema_data(key_a={"opens": ["plain"]}))


def test_lock_schema_rejects_key_opening_itself():
    with pytest.raises(SchemaError, match="key_a.*key_a"):
        WorldSchema.from_data(_schema_data(key_a={"opens": ["key_a"]}))


def test_lock_queries_report_open_targets_and_lock_state():
    world = _world()

    assert world.opens("key_a") == ("target",)
    assert world.opens("missing") == ()
    assert world.keys_for("target") == ("key_a",)
    assert world.keys_for("missing") == ()
    assert world.is_lockable("target")
    assert not world.is_lockable("plain")
    assert world.lock_state("target") == "locked"
    assert world.lock_state("plain") is None


def test_lock_unlock_and_lock_work_when_key_is_held():
    world = _world()
    assert world.move("key_a", "hero").ok

    assert world.unlock("key_a", "target", by="hero").ok
    assert world.lock_state("target") == "unlocked"
    assert world.lock("key_a", "target", by="hero").ok
    assert world.lock_state("target") == "locked"


def test_lock_refuses_unheld_key():
    world = _world()

    result = world.unlock("key_a", "target", by="hero")

    assert not result.ok and result.reason == "key is not held"


def test_lock_refuses_key_for_different_target():
    world = _world()
    assert world.move("key_b", "hero").ok

    result = world.unlock("key_b", "target", by="hero")

    assert not result.ok and result.reason == "key does not open that"


def test_lock_refuses_when_already_in_requested_state():
    world = _world()
    assert world.move("key_a", "hero").ok
    assert world.move("key_b", "hero").ok

    assert world.unlock("key_b", "other_target", by="hero").reason == "already unlocked"
    assert world.lock("key_a", "target", by="hero").reason == "already locked"
    assert world.unlock("key_a", "target", by="hero").ok
    assert world.unlock("key_a", "target", by="hero").reason == "already unlocked"


def test_lock_only_tied_key_works():
    world = _world()
    assert world.move("key_a", "hero").ok
    assert world.move("key_b", "hero").ok

    assert world.unlock("key_b", "target", by="hero").reason == "key does not open that"
    assert world.unlock("key_a", "target", by="hero").ok


def test_lock_key_inside_held_container_counts_as_held():
    world = _world()
    assert world.move("bag", "hero").ok
    assert world.move("key_a", "bag").ok

    assert world.holder("key_a") == "hero"
    assert world.unlock("key_a", "target", by="hero").ok


def test_lock_unknown_ids_refuse_without_raising():
    world = _world()

    results = (
        world.unlock("missing", "target", by="hero"),
        world.unlock("key_a", "missing", by="hero"),
        world.lock("missing", "target", by="hero"),
        world.lock("key_a", "missing", by="hero"),
    )

    assert all(not result.ok for result in results)


def test_lock_state_survives_rebuilt_world_from_same_facts():
    world = _world()
    assert world.move("key_a", "hero").ok
    assert world.unlock("key_a", "target", by="hero").ok

    rebuilt = World(world.schema, world.backend)

    assert rebuilt.lock_state("target") == "unlocked"
