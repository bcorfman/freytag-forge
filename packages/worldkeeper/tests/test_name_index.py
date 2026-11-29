from worldkeeper import Fact, MemoryBackend, World, WorldSchema


class VersionedBackend(MemoryBackend):
    def __init__(self):
        super().__init__()
        self.version = 0

    def assert_fact(self, fact):
        super().assert_fact(fact)
        self.version += 1

    def retract_fact(self, fact):
        super().retract_fact(fact)
        self.version += 1


def make_world(backend):
    schema = WorldSchema.from_data(
        {
            "entities": [{"id": "coin", "name": "coin", "kind": "thing"}],
        }
    )
    return World(schema, backend)


def test_versioned_backend_rebuilds_name_index_after_alias_changes():
    backend = VersionedBackend()
    world = make_world(backend)

    assert world.resolve("coin") == "coin"
    assert world.add_alias("coin", "token").ok
    assert world.resolve("token") == "coin"

    alias = backend.matching("wk_alias", "coin")[0]
    backend.retract_fact(alias)
    assert world.resolve("token") is None


def test_plain_memory_backend_rebuilds_name_index_after_alias_changes():
    backend = MemoryBackend()
    world = make_world(backend)

    assert world.resolve("coin") == "coin"
    assert world.add_alias("coin", "token").ok
    assert world.resolve("token") == "coin"

    backend.retract_fact(backend.matching("wk_alias", "coin")[0])
    assert world.resolve("token") is None


def test_equal_versions_do_not_reuse_another_backend_name_index():
    first = VersionedBackend()
    world = make_world(first)
    assert world.resolve("coin") == "coin"

    second = VersionedBackend()
    second.assert_fact(Fact("wk_kind", "other", value="thing"))
    second.assert_fact(Fact("wk_name", "other", value="other"))
    second.version = first.version
    world.backend = second

    assert world.resolve("other") == "other"
