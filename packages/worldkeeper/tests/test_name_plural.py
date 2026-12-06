from worldkeeper import MemoryBackend, World, WorldSchema


def _world(*entities):
    schema = WorldSchema.from_data({"entities": list(entities)})
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    return world


def test_new_loose_matching_ids_world_method():
    """Pins final-word singular/plural lookup in both directions."""
    world = _world(
        {"id": "pages", "name": "manuscript pages", "kind": "thing"},
        {"id": "key", "name": "spare key", "kind": "thing"},
    )

    assert world.matching_ids_loose("manuscript page") == ("pages",)
    assert world.matching_ids_loose("spare keys") == ("key",)


def test_still_exact_match_wins_over_the_plural_form():
    """Pins exact lookup precedence when singular and plural names coexist."""
    world = _world(
        {"id": "key", "name": "key", "kind": "thing"},
        {"id": "keys", "name": "keys", "kind": "thing"},
    )

    assert world.matching_ids_loose("key") == ("key",)


def test_still_one_word_part_of_a_name_stays_unavailable():
    """Pins that loose matching never turns a word into a partial-name match."""
    world = _world({"id": "pages", "name": "manuscript pages", "kind": "thing"})

    assert world.matching_ids_loose("page") == ()
    assert world.matching_ids_loose("pages") == ()


def test_still_unknown_name_stays_unavailable():
    """Pins that an unrelated unknown name remains unavailable."""
    world = _world({"id": "pages", "name": "manuscript pages", "kind": "thing"})

    assert world.matching_ids_loose("unknown") == ()


def test_still_matching_ids_is_unchanged():
    """Pins the exact-only behavior of matching_ids itself."""
    world = _world({"id": "pages", "name": "manuscript pages", "kind": "thing"})

    assert world.matching_ids("manuscript page") == ()
    assert world.matching_ids("manuscript pages") == ("pages",)
