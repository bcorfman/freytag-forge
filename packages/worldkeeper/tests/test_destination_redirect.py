# ruff: noqa: I001

from worldkeeper import Fact, MemoryBackend, World, WorldSchema


if not hasattr(World, "holding_destination"):

    def _stub_holding_destination(self, entity_id, parent_id, *, under=False):
        return parent_id

    World.holding_destination = _stub_holding_destination


def make_world():
    schema = WorldSchema.from_data(
        {
            "entities": [
                {"id": "archive", "name": "archive", "kind": "area"},
                {"id": "other", "name": "other", "kind": "area"},
                {"id": "alice", "name": "Alice", "kind": "character"},
                {"id": "bob", "name": "Bob", "kind": "character"},
                {"id": "club", "name": "club", "kind": "group"},
                {"id": "box", "name": "box", "kind": "container", "openable": True, "open": True},
                {
                    "id": "closed_box",
                    "name": "closed box",
                    "kind": "container",
                    "openable": True,
                    "open": False,
                },
                {"id": "shelf", "name": "shelf", "kind": "supporter"},
                {"id": "plain", "name": "plain thing", "kind": "thing"},
                {"id": "inside_plain", "name": "inside plain", "kind": "thing"},
                {"id": "closed_plain", "name": "closed plain", "kind": "thing"},
                {"id": "hidden_plain", "name": "hidden plain", "kind": "thing", "hidden": True},
                {"id": "other_plain", "name": "other plain", "kind": "thing"},
                {"id": "item", "name": "item", "kind": "thing"},
            ]
        }
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    for entity_id in ("alice", "bob", "club", "box", "closed_box", "shelf", "plain", "hidden_plain", "item"):
        assert world.place(entity_id, "archive").ok
    assert world.place("inside_plain", "box").ok
    assert world.place("closed_plain", "closed_box").ok
    assert world.place("other_plain", "other").ok
    return world


def test_new_holding_destination_uses_the_things_own_place():
    world = make_world()
    assert world.holding_destination("item", "plain") == "archive"


def test_new_holding_destination_uses_an_open_container():
    world = make_world()
    assert world.holding_destination("item", "inside_plain") == "box"


def test_still_holding_destination_keeps_a_destination_that_can_hold():
    world = make_world()
    for parent in ("box", "shelf", "archive", "alice"):
        assert world.holding_destination("item", parent) == parent


def test_still_holding_destination_keeps_a_character_move():
    world = make_world()
    assert world.holding_destination("alice", "plain") == "plain"


def test_still_holding_destination_keeps_under():
    world = make_world()
    assert world.holding_destination("item", "plain", under=True) == "plain"


def test_still_holding_destination_keeps_a_hidden_destination():
    world = make_world()
    assert world.holding_destination("item", "hidden_plain") == "hidden_plain"


def test_still_holding_destination_keeps_a_destination_held_by_a_character():
    world = make_world()
    assert world.move("plain", "bob").ok
    assert world.holding_destination("item", "plain") == "plain"


def test_still_holding_destination_keeps_a_destination_in_a_closed_container():
    world = make_world()
    assert world.holding_destination("item", "closed_plain") == "closed_plain"


def test_still_holding_destination_keeps_a_destination_whose_place_cannot_hold():
    """A plain-on-plain chain is represented as facts to exercise the guard."""
    world = make_world()
    world.backend.assert_fact(Fact("wk_parent", "inside_plain", value="plain"))
    world.backend.assert_fact(Fact("wk_relation", "inside_plain", value="in"))
    assert world.holding_destination("item", "inside_plain") == "inside_plain"
