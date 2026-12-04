from dataclasses import FrozenInstanceError

import pytest

from worldkeeper import Commitment, MemoryBackend, Remembered, SchemaError, World, WorldSchema


def make_world():
    schema = WorldSchema.from_data(
        {
            "entities": [
                {"id": "room", "name": "room", "kind": "area"},
                {"id": "other", "name": "other", "kind": "area"},
                {"id": "alice", "name": "alice", "kind": "character"},
                {"id": "bob", "name": "bob", "kind": "character"},
                {"id": "thing", "name": "thing", "kind": "thing"},
                {"id": "hidden", "name": "hidden", "kind": "container"},
                {"id": "inside", "name": "inside", "kind": "thing"},
            ]
        }
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    for entity_id in ("alice", "bob", "thing", "hidden"):
        assert world.move(entity_id, "room").ok
    assert world.move("inside", "hidden").ok
    world.backend.assert_fact(world._fact("wk_hidden", "hidden", value="true"))
    return world


def unchanged(world, operation):
    before = set(world.backend.matching_all())
    result = operation()
    assert not result.ok
    assert set(world.backend.matching_all()) == before
    return result


def test_public_types_are_frozen_and_have_the_exact_shape():
    commitment = Commitment("c", "promise", "alice", "bob", ("thing",), "text")
    assert commitment.about == ("thing",)
    assert Remembered("addition", "thing") == Remembered("addition", "thing")
    try:
        commitment.text = "changed"
    except FrozenInstanceError:
        pass
    else:
        assert False


def test_descriptions_validate_replace_and_are_fact_backed():
    world = make_world()
    for text in (None, "", " \t", 3, "x" * 301):
        unchanged(world, lambda text=text: world.set_description("thing", text))
    assert world.set_description("thing", "A small thing.").ok
    assert world.description("thing") == "A small thing."
    before = set(world.backend.matching_all())
    assert world.set_description("thing", "A changed thing.").ok
    assert world.description("thing") == "A changed thing."
    assert set(world.backend.matching_all()) != before
    unchanged(world, lambda: world.set_description("unknown", "text"))
    assert world.description("unknown") is None


def test_authored_descriptions_are_schema_defaults_and_not_seeded_as_facts():
    schema = WorldSchema.from_data(
        {
            "entities": [
                {"id": "thing", "name": "thing", "kind": "thing", "description": "A lasting fact."},
            ]
        }
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    assert world.description("thing") == "A lasting fact."
    assert not world.backend.matching("wk_description", "thing")
    assert world.set_description("thing", "A player note.").ok
    assert world.description("thing") == "A player note."


def test_authored_descriptions_reject_blank_or_long_schema_values():
    for description in ("", " \t", "x" * 301, 3):
        with pytest.raises(SchemaError, match="description"):
            WorldSchema.from_data(
                {"entities": [{"id": "thing", "name": "thing", "kind": "thing", "description": description}]}
            )


def test_descriptions_at_only_returns_present_non_hidden_entities():
    world = make_world()
    for entity_id in ("room", "alice", "thing", "hidden", "inside"):
        assert world.set_description(entity_id, entity_id + " text").ok
    assert world.set_description("bob", "elsewhere").ok
    assert world.move("bob", "other").ok
    assert world.descriptions_at("room") == (
        ("alice", "alice text"),
        ("room", "room text"),
        ("thing", "thing text"),
    )
    assert world.descriptions_at("other") == (("bob", "elsewhere"),)


def test_commitments_validate_all_inputs_and_refusals_leave_facts_unchanged():
    world = make_world()
    invalid = (
        ("promise", "unknown", "text", None, ("thing",)),
        ("promise", "alice", "text", "unknown", ("thing",)),
        ("promise", "alice", "text", None, ()),
        ("promise", "alice", "", None, ("thing",)),
        ("promise", "alice", "x" * 301, None, ("thing",)),
        ("promise", "alice", "text", None, ("unknown",)),
        ("other", "alice", "text", None, ("thing",)),
    )
    for kind, by, text, to, about in invalid:
        unchanged(
            world,
            lambda kind=kind, by=by, text=text, to=to, about=about: world.add_commitment(
                kind, by, text, to=to, about=about
            ),
        )
    assert world.add_commitment("promise", "alice", "text", to="bob", about=iter(("thing",))).ok
    commitment = world.commitments_about("thing")[0]
    assert commitment.kind == "promise"
    assert commitment.by == "alice" and commitment.to == "bob"
    assert commitment.about == ("thing",)
    assert not world.exists(commitment.id)
    assert commitment.id not in world.entity_ids()
    assert world.name(commitment.id) == ""


def test_commitments_about_and_at_filter_links_and_hidden_presence():
    world = make_world()
    assert world.move("alice", "other").ok
    assert world.move("bob", "other").ok
    first = world.add_commitment("relationship", "alice", "first", to="bob", about=("thing",))
    second = world.add_commitment("promise", "alice", "second", about=("hidden",))
    third = world.add_commitment("relationship", "bob", "third", about=("inside",))
    assert first.ok and second.ok and third.ok
    assert tuple(item.text for item in world.commitments_about("alice")) == ("first", "second")
    assert tuple(item.text for item in world.commitments_about("thing")) == ("first",)
    assert tuple(item.text for item in world.commitments_at("room")) == ("first",)
    assert tuple(item.text for item in world.commitments_at("other")) == ("first", "second", "third")


def test_commitment_returns_the_public_commitment_record():
    world = make_world()
    result = world.add_commitment("promise", "alice", "keep it", to="bob", about=("thing",))
    assert result.ok
    assert world.commitment(result.id).text == "keep it"
    assert world.commitment("missing") is None


def test_text_never_changes_names_presence_or_mechanics():
    world = make_world()
    before_ids = world.entity_ids()
    before_visible = world.perceivable_ids("alice")
    assert world.set_description("thing", "name-like text").ok
    assert world.add_commitment("promise", "alice", "change everything", about=("thing",)).ok
    assert world.entity_ids() == before_ids
    assert world.perceivable_ids("alice") == before_visible
    assert world.matching_ids("name-like text") == ()


def test_player_made_additions_and_commitments_are_remembered_in_global_order():
    world = make_world()
    first = world.create("first", "room", player_turn=True)
    assert first.ok
    commitment = world.add_commitment("promise", "alice", "keep it", about=(first.id,))
    assert commitment.ok
    second = world.create("second", "room", player_turn=True)
    assert second.ok
    assert world.remembered("alice") == Remembered("addition", second.id)
    assert world.remembered("bob") == Remembered("addition", second.id)


def test_remembered_requires_presence_excludes_observer_and_unavailable_links(monkeypatch):
    world = make_world()
    created = world.create("created", "room", player_turn=True)
    assert created.ok
    assert world.move(created.id, "other").ok
    assert world.remembered("alice") is None
    assert world.create("nearby", "room", player_turn=True).ok
    nearby = world.matching_ids("nearby")[0]
    assert world.set_status(nearby, "destroyed").ok
    assert world.remembered("alice") is None
    monkeypatch.setattr(world, "perceivable_ids", lambda _observer: frozenset(world.entity_ids()))
    assert world.remembered("alice") == Remembered("addition", created.id)
    assert world.remembered("room") is None


def test_remembered_commitment_needs_a_link_other_than_observer_and_presence(monkeypatch):
    world = make_world()
    result = world.add_commitment("promise", "alice", "for bob", about=("bob",))
    assert result.ok
    monkeypatch.setattr(world, "perceivable_ids", lambda observer: frozenset({observer}))
    assert world.remembered("alice") is None
    monkeypatch.setattr(world, "perceivable_ids", lambda _observer: frozenset({"alice", "bob"}))
    assert world.remembered("alice") == Remembered("commitment", result.id)


def test_memory_export_import_preserves_order_and_later_entries():
    world = make_world()
    for index in range(12):
        assert world.create(f"made {index}", "room", player_turn=True).ok
    assert world.add_commitment("promise", "alice", "last", about=("thing",)).ok
    snapshot = world.export_state()
    rebuilt = World(world.schema, MemoryBackend())
    assert rebuilt.import_state(snapshot).ok
    assert rebuilt.export_state() == snapshot
    assert rebuilt.remembered("alice") == Remembered("commitment", world.commitments_about("thing")[0].id)
    later = rebuilt.create("later", "room", player_turn=True)
    assert later.ok
    assert rebuilt.remembered("alice") == Remembered("addition", later.id)
