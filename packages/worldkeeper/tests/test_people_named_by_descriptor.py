from worldkeeper import MemoryBackend, World, WorldSchema


def _world():
    schema = WorldSchema.from_data(
        {
            "kinds": [{"id": "people", "is": ["group"]}],
            "entities": [
                {"id": "kitchen", "name": "kitchen", "kind": "area"},
                {"id": "porch", "name": "porch", "kind": "area"},
                {"id": "yard", "name": "yard", "kind": "area"},
                {"id": "hero", "name": "Claire", "kind": "character"},
                {"id": "officer", "name": "Officer Delgado", "kind": "character", "aliases": ["the officer"]},
                {"id": "crew", "name": "the crew", "kind": "people"},
                {"id": "door", "name": "the door", "kind": "thing"},
                {"id": "key", "name": "key", "kind": "thing"},
            ],
        }
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    assert world.move("hero", "kitchen").ok
    assert world.move("officer", "porch").ok
    assert world.move("crew", "yard").ok
    assert world.move("door", "kitchen").ok
    assert world.move("key", "kitchen").ok
    return world


def test_a_person_is_named_by_the_plural_of_an_alias_without_its_article():
    """A command that says 'the officers' names the person whose alias is 'the officer'."""
    world = _world()
    for text in (
        "Question the officers.",
        "Question the federal officers.",
        "Question an officer.",
        "Question officer",
    ):
        assert world.named_in(text, {"officer"}) == {"officer"}, text


def test_a_group_is_named_by_its_name_without_the_article():
    """A command that says 'crew' names the group called 'the crew'."""
    world = _world()
    assert world.named_in("Ask the crew for help.", {"crew"}) == {"crew"}
    assert world.named_in("Ask crew members for help.", {"crew"}) == {"crew"}


def test_the_possessive_still_names_the_person():
    """The old possessive match keeps working next to the new forms."""
    world = _world()
    assert world.named_in("Take the officer's radio.", {"officer"}) == {"officer"}
    assert world.named_in("Take Officer Delgado's radio.", {"officer"}) == {"officer"}


def test_a_thing_is_not_named_by_dropping_its_article_or_adding_a_plural_stem():
    """Only people and groups gain the looser forms; a thing still needs its whole name."""
    world = _world()
    assert world.named_in("Open a door.", {"door"}) == frozenset()
    assert world.named_in("Look at the keyboard.", {"key"}) == frozenset()


def test_a_longer_word_does_not_name_a_person():
    """The match still needs a word boundary, so 'officerless' and 'officers-in-training' differ from 'officers'."""
    world = _world()
    assert world.named_in("An officerless street.", {"officer"}) == frozenset()


def test_people_elsewhere_lists_named_people_in_other_reachable_areas():
    """Someone on the porch is 'elsewhere' for Claire in the kitchen; the crew in the yard only if the yard is reachable."""
    world = _world()
    ids = {"officer", "crew", "hero", "door"}
    assert world.people_elsewhere("hero", ids, {"kitchen", "porch"}) == {"officer"}
    assert world.people_elsewhere("hero", ids, {"kitchen", "porch", "yard"}) == {"officer", "crew"}


def test_people_elsewhere_is_empty_when_everyone_is_in_the_same_area():
    """Nobody is elsewhere once they share the observer's area."""
    world = _world()
    assert world.move("officer", "kitchen").ok
    assert world.people_elsewhere("hero", {"officer", "hero"}, {"kitchen", "porch"}) == frozenset()


def test_people_elsewhere_leaves_out_unknown_ids():
    """An id the world does not know is never reported."""
    world = _world()
    assert world.people_elsewhere("hero", {"nobody"}, {"kitchen", "porch"}) == frozenset()
