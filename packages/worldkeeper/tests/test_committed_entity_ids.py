from worldkeeper import MemoryBackend, World, WorldSchema


def _world() -> World:
    schema = WorldSchema.from_data(
        {
            "entities": [
                {"id": "hero", "name": "hero", "kind": "character"},
                {"id": "friend", "name": "friend", "kind": "character"},
                {"id": "clue", "name": "clue", "kind": "thing"},
            ]
        }
    )
    return World(schema, MemoryBackend())


def test_entity_named_by_a_commitment_is_listed():
    world = _world()
    assert world.add_commitment("promise", "hero", "keep the clue", about=("clue",)).ok

    assert world.committed_entity_ids() == frozenset({"clue"})


def test_no_commitments_gives_an_empty_set():
    assert _world().committed_entity_ids() == frozenset()
