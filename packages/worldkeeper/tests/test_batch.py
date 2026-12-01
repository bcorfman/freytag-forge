from dataclasses import FrozenInstanceError, dataclass

import pytest

from worldkeeper import BatchItem, BatchResult, Fact, MemoryBackend, World, WorldSchema


@dataclass(frozen=True)
class _TestFact:
    predicate: str
    subject: str
    object: str | None = None
    value: str | None = None


class _TestBackend:
    def __init__(self, facts=()):
        self.facts = set(facts)

    def matching(self, predicate, subject=None):
        return tuple(
            fact for fact in self.facts if fact.predicate == predicate and (subject is None or fact.subject == subject)
        )

    def matching_all(self):
        return tuple(self.facts)

    def assert_fact(self, fact):
        self.facts.add(fact)

    def retract_fact(self, fact):
        self.facts.discard(fact)

    def clone(self):
        return type(self)(self.facts)


def make_world(backend=None):
    schema = WorldSchema.from_data(
        {
            "entities": [
                {"id": "area", "name": "area", "kind": "area"},
                {"id": "box", "name": "box", "kind": "container"},
                {"id": "table", "name": "table", "kind": "supporter"},
                {"id": "hidden", "name": "hidden", "kind": "container", "hidden": True},
                {"id": "alias_target", "name": "target", "kind": "thing", "aliases": ["token"]},
                {"id": "same_one", "name": "same", "kind": "thing"},
                {"id": "same_two", "name": "same", "kind": "thing"},
            ]
        }
    )
    backend = backend or MemoryBackend()
    world = World(schema, backend, make_fact=_TestFact if isinstance(backend, _TestBackend) else Fact)
    assert world.seed().ok
    return world


def unchanged(world, items):
    before = set(world.backend.matching_all())
    result = world.create_batch(items)
    assert not result.ok
    assert result.reason
    assert set(world.backend.matching_all()) == before
    return result


def test_public_batch_types_and_empty_batch():
    item = BatchItem("chest", "chest", parent_id="area")
    assert item.kind == "thing"
    with pytest.raises(FrozenInstanceError):
        item.name = "changed"
    assert BatchResult(True).ids == {}
    world = make_world()
    before = set(world.backend.matching_all())
    result = world.create_batch(iter(()))
    assert result.ok and result.ids == {}
    assert set(world.backend.matching_all()) == before


def test_batch_creates_in_input_order_independent_parent_order_and_passes_options():
    world = make_world()
    result = world.create_batch(
        [
            BatchItem("locket", "locket", parent_ref="pouch", under=True, fixed=True),
            BatchItem("pouch", "pouch", kind="container", parent_ref="chest"),
            BatchItem("chest", "chest", kind="container", parent_id="area"),
        ]
    )
    assert result.ok
    assert list(result.ids) == ["locket", "pouch", "chest"]
    assert world.name(result.ids["chest"]) == "chest"
    assert world.parent(result.ids["pouch"]) == result.ids["chest"]
    assert world.parent(result.ids["locket"]) == result.ids["pouch"]
    assert world.relation(result.ids["locket"]) == "under"
    assert any(
        fact.predicate == "wk_fixed" and fact.subject == result.ids["locket"] for fact in world.backend.matching_all()
    )
    assert all(
        ref not in (fact.subject, fact.object) and not (fact.value == ref and fact.predicate != "wk_name")
        for ref in result.ids
        for fact in world.backend.matching_all()
    )


def test_batch_accepts_one_shot_iterable_and_existing_parent_id_is_not_a_ref():
    world = make_world()
    items = (item for item in [BatchItem("thing", "new thing", parent_id="area")])
    result = world.create_batch(items)
    assert result.ok and world.parent(result.ids["thing"]) == "area"
    unchanged(world, [BatchItem("child", "child", parent_id="parent_ref_text")])


@pytest.mark.parametrize(
    "items, ref",
    [
        ([BatchItem("x", "x", parent_id="area"), BatchItem("x", "other", parent_id="area")], "x"),
        ([BatchItem("x", "x", parent_id="area", parent_ref="y")], "x"),
        ([BatchItem("x", "x")], "x"),
        ([BatchItem("x", "x", parent_ref="missing")], "x"),
        ([BatchItem("x", "x", parent_id="missing")], "x"),
        ([BatchItem("x", "x", parent_ref="x")], "x"),
        ([BatchItem("a", "a", parent_ref="b"), BatchItem("b", "b", parent_ref="a")], "a"),
    ],
)
def test_batch_rejects_invalid_parent_graph_without_partial_commit(items, ref):
    result = unchanged(make_world(), items)
    assert result.ref == ref


@pytest.mark.parametrize(
    "item",
    [
        BatchItem("x", "area", parent_id="area"),
        BatchItem("x", "token", parent_id="area"),
        BatchItem("x", "same", parent_id="area"),
        BatchItem("x", "hidden child", parent_id="hidden"),
        BatchItem("x", "bad", parent_id="area", kind="not-a-kind"),
        BatchItem("x", "nested", parent_id="area", under=True),
    ],
)
def test_batch_uses_player_turn_create_rules(item):
    unchanged(make_world(), [item])


def test_batch_refusal_after_valid_item_does_not_leave_valid_item():
    world = make_world()
    unchanged(
        world,
        [BatchItem("good", "good", parent_id="area"), BatchItem("bad", "token", parent_id="area")],
    )


def test_batch_ref_is_always_batch_namespace_even_when_it_matches_entity_id():
    world = make_world()
    result = world.create_batch(
        [
            BatchItem("area", "new container", kind="container", parent_id="area"),
            BatchItem("child", "child", parent_ref="area"),
        ]
    )
    assert result.ok
    assert world.parent(result.ids["child"]) == result.ids["area"]


def test_batch_is_deterministic_for_equal_worlds_and_supports_any_fact_store():
    first = make_world()
    second = make_world()
    items = [
        BatchItem("a", "new a", kind="container", parent_id="area"),
        BatchItem("b", "new b", parent_ref="a"),
    ]
    assert first.create_batch(items).ids == second.create_batch(items).ids

    custom_world = make_world(_TestBackend())
    result = custom_world.create_batch(items)
    assert result.ok
    assert custom_world.parent(result.ids["b"]) == result.ids["a"]


def test_batch_commits_facts_recorded_by_create(monkeypatch):
    original_create = World.create

    def create_with_extra_fact(self, *args, **kwargs):
        result = original_create(self, *args, **kwargs)
        if result.ok:
            self.backend.assert_fact(self._fact("wk_extra", result.id, value="kept"))
        return result

    monkeypatch.setattr(World, "create", create_with_extra_fact)
    world = make_world()
    result = world.create_batch([BatchItem("new", "new", parent_id="area")])

    assert result.ok
    assert any(
        fact.predicate == "wk_extra" and fact.subject == result.ids["new"] and fact.value == "kept"
        for fact in world.backend.matching_all()
    )
