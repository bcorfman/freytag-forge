from worldkeeper import MemoryBackend, World, WorldSchema


def _world(*entities):
    schema = WorldSchema.from_data({"entities": list(entities)})
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    return world


def _thing(entity_id, name, *aliases):
    return {"id": entity_id, "name": name, "kind": "thing", "aliases": list(aliases)}


def test_the_words_may_skip_a_middle_word_of_a_longer_name():
    world = _world(
        {"id": "officer", "name": "Officer Delgado", "kind": "character", "aliases": ["federal patrol officer"]},
        _thing("radio", "stolen radio"),
    )

    assert world.extended_name_match("federal officer", ("officer", "radio")) == "officer"


def test_the_order_of_the_words_matters():
    world = _world({"id": "officer", "name": "federal patrol officer", "kind": "character"})

    assert world.extended_name_match("officer federal", ("officer",)) is None


def test_a_single_word_is_left_to_the_existing_lookups():
    world = _world({"id": "officer", "name": "federal patrol officer", "kind": "character"})

    assert world.extended_name_match("officer", ("officer",)) is None


def test_every_word_must_appear_in_the_name():
    world = _world(_thing("radio", "clerk's radio"))

    assert world.extended_name_match("stolen radio", ("radio",)) is None


def test_two_things_that_both_fit_match_nothing():
    world = _world(_thing("pages", "red-penned pages"), _thing("folder", "red filing pages"))

    assert world.extended_name_match("red pages", ("pages", "folder")) is None


def test_hyphens_and_a_final_plural_s_do_not_matter():
    world = _world(_thing("door", "treatment wing door"), _thing("group", "detention captives"))

    assert world.extended_name_match("treatment-wing door", ("door", "group")) == "door"
    assert world.extended_name_match("detention captive", ("door", "group")) == "group"


def test_only_the_candidates_given_are_searched():
    world = _world(_thing("pages", "red-penned pages"))

    assert world.extended_name_match("red pages", ()) is None
