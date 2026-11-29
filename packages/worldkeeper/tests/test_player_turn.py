from worldkeeper import MemoryBackend, World, WorldSchema


def make_world():
    schema = WorldSchema.from_data(
        {
            "entities": [
                {"id": "room", "name": "Room", "kind": "area"},
                {"id": "hidden_room", "name": "Hidden room", "kind": "area", "hidden": True},
                {"id": "nested_room", "name": "Nested room", "kind": "area", "parent": "hidden_room"},
                {
                    "id": "box",
                    "name": "box",
                    "kind": "container",
                    "openable": True,
                    "open": True,
                },
                {"id": "table", "name": "table", "kind": "supporter"},
                {"id": "pat", "name": "Pat", "kind": "character", "aliases": ["P"]},
                {"id": "key", "name": "key", "kind": "thing", "owner": "pat", "aliases": ["token"]},
                {"id": "hidden_key", "name": "hidden key", "kind": "thing", "hidden": True},
            ]
        }
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    return world


def assert_refusal_is_unchanged(world, operation, reason):
    before = world.export_state()
    result = operation()
    assert not result.ok and result.reason == reason
    assert world.export_state() == before


def test_w1_player_turn_rejects_every_resolvable_name_form_without_resolver():
    calls = []
    world = World(make_world().schema, MemoryBackend(), resolver=lambda name, ids: calls.append(name) or "room")
    assert world.seed().ok
    assert world.add_alias("hidden_key", "learned").ok
    world.schema.entities["room"].aliases = ("parlor",)
    for name in (
        "Room",
        "learned",
        "Pat's key",
        "room floor",
        "Pat's hand",
        "hidden key",
    ):
        assert_refusal_is_unchanged(
            world, lambda name=name: world.create(name, player_turn=True), "that name is not available"
        )
    assert calls == []

    ambiguous = WorldSchema.from_data(
        {"entities": [{"id": "one", "name": "same", "kind": "thing"}, {"id": "two", "name": "same", "kind": "thing"}]}
    )
    ambiguous_world = World(ambiguous, MemoryBackend())
    assert ambiguous_world.seed().ok
    assert ambiguous_world.resolve("same") is None
    assert_refusal_is_unchanged(
        ambiguous_world, lambda: ambiguous_world.create("same", player_turn=True), "that name is not available"
    )


def test_w1_default_create_keeps_ambiguous_name_behavior():
    schema = WorldSchema.from_data(
        {"entities": [{"id": "one", "name": "same", "kind": "thing"}, {"id": "two", "name": "same", "kind": "thing"}]}
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    assert world.create("same", player_turn=False).ok


def test_w2_player_turn_rejects_hidden_parent_chains_but_not_closed_parents():
    world = make_world()
    for under in (False, True):
        for parent in ("hidden_room", "nested_room", "hidden_key"):
            assert_refusal_is_unchanged(
                world,
                lambda parent=parent, under=under: world.create(
                    "new " + parent + str(under), parent, under=under, player_turn=True
                ),
                "that place is not available",
            )
    assert world.set_axis("box", "closed").ok
    assert world.create("inside closed", "box", player_turn=True).ok


def test_w2_stays_shut_away_tracks_both_states_and_placement_relations():
    world = make_world()

    def in_both_states(parent, under=False):
        before = World(world.schema, world.backend.clone())
        return world.stays_shut_away(parent, before, under=under)

    assert world.set_axis("box", "closed").ok
    assert in_both_states("box")
    before = World(world.schema, world.backend.clone())
    assert world.set_axis("box", "open").ok
    assert not world.stays_shut_away("box", before)
    assert world.set_axis("box", "closed").ok
    before = World(world.schema, world.backend.clone())
    assert world.set_axis("box", "open").ok
    assert not world.stays_shut_away("box", before)
    before = World(world.schema, world.backend.clone())
    assert world.set_axis("box", "closed").ok
    assert not world.stays_shut_away("box", before)
    assert not in_both_states("box", under=True)

    assert world.set_axis("box", "open").ok
    assert world.move("table", "box").ok
    assert world.set_axis("box", "closed").ok
    before = World(world.schema, world.backend.clone())
    assert world.stays_shut_away("table", before, under=False)
    assert world.move("table", "room").ok
    assert not world.stays_shut_away("table", before)
    assert not world.stays_shut_away("new_parent", before)


def test_w4_fixed_created_things_refuse_move_and_survive_round_trip():
    world = make_world()
    fixed = world.create("fixed coin", "room", fixed=True)
    movable = world.create("movable coin", "room")
    assert fixed.ok and movable.ok
    assert_refusal_is_unchanged(world, lambda: world.move(fixed.id, "box"), "fixed things cannot move")
    assert world.move(movable.id, "box").ok
    rebuilt = World(world.schema, MemoryBackend())
    assert rebuilt.import_state(world.export_state()).ok
    assert any(fact.predicate == "wk_fixed" and fact.subject == fixed.id for fact in rebuilt.backend.matching_all())
    assert not rebuilt.move(fixed.id, "room").ok


def test_w8_import_accepts_complete_created_entity_snapshots_only():
    world = make_world()
    created = world.create("round trip", "room", fixed=True)
    snapshot = world.export_state()
    rebuilt = World(world.schema, MemoryBackend())
    assert rebuilt.import_state(snapshot).ok
    assert rebuilt.export_state() == snapshot
    assert rebuilt.name(created.id) == "round trip"
    assert rebuilt.parent(created.id) == "room"
    assert any(fact.predicate == "wk_fixed" and fact.subject == created.id for fact in rebuilt.backend.matching_all())

    incomplete = {
        "schema": 1,
        "facts": [
            fact for fact in snapshot["facts"] if fact["subject"] != created.id or fact["predicate"] != "wk_name"
        ],
    }
    empty = World(world.schema, MemoryBackend())
    before = empty.export_state()
    result = empty.import_state(incomplete)
    assert not result.ok and result.reason == f"unknown world subject: {created.id}"
    assert empty.export_state() == before


def test_w9_unavailable_ids_unions_fact_status_and_pole_sources():
    world = make_world()
    world.backend.assert_fact(world._fact("destroyed", "fact_only"))
    world.backend.assert_fact(world._fact("incapacitated", "incapacitated_only"))
    assert world.set_status("key", "destroyed").ok
    assert world.set_axis("pat", "captive").ok
    poles = {"pat": "captive", "key": "missing", "hidden_key": "destroyed"}
    assert world.unavailable_ids(poles) == frozenset({"fact_only", "incapacitated_only", "key", "pat"})
    assert "hidden_key" not in world.unavailable_ids({"hidden_key": "missing"})


def test_w8_import_refuses_list_subject_without_changes():
    world = make_world()
    before = world.export_state()
    snapshot = {**before, "facts": [{**before["facts"][0], "subject": ["room"]}]}

    result = world.import_state(snapshot)

    assert not result.ok and result.reason == "unknown world subject: ['room']"
    assert world.export_state() == before


def test_w8_import_refuses_dict_subject_without_changes():
    world = make_world()
    before = world.export_state()
    snapshot = {**before, "facts": [{**before["facts"][0], "subject": {"id": "room"}}]}

    result = world.import_state(snapshot)

    assert not result.ok and result.reason == "unknown world subject: {'id': 'room'}"
    assert world.export_state() == before


def test_w8_import_refuses_number_subject_without_changes():
    world = make_world()
    before = world.export_state()
    snapshot = {**before, "facts": [{**before["facts"][0], "subject": 7}]}

    result = world.import_state(snapshot)

    assert not result.ok and result.reason == "unknown world subject: 7"
    assert world.export_state() == before


def test_w8_import_refuses_created_subject_with_list_kind_without_changes():
    world = make_world()
    before = world.export_state()
    snapshot = {
        **before,
        "facts": [
            {"predicate": "wk_name", "subject": "created", "object": None, "value": "created"},
            {"predicate": "wk_kind", "subject": "created", "object": None, "value": ["thing"]},
        ],
    }

    result = world.import_state(snapshot)

    assert not result.ok and result.reason == "unknown world subject: created"
    assert world.export_state() == before


def test_w8_import_refuses_created_subject_with_dict_kind_without_changes():
    world = make_world()
    before = world.export_state()
    snapshot = {
        **before,
        "facts": [
            {"predicate": "wk_name", "subject": "created", "object": None, "value": "created"},
            {"predicate": "wk_kind", "subject": "created", "object": None, "value": {"kind": "thing"}},
        ],
    }

    result = world.import_state(snapshot)

    assert not result.ok and result.reason == "unknown world subject: created"
    assert world.export_state() == before


def test_w9_missing_status_is_not_unavailable():
    world = make_world()
    assert world.set_status("key", "missing").ok
    before = world.export_state()

    assert "key" not in world.unavailable_ids()
    assert world.export_state() == before


def test_w2_stays_shut_away_is_false_when_open_before_and_after():
    world = make_world()
    before = World(world.schema, world.backend.clone())

    assert world.stays_shut_away("box", before) is False


def test_w2_stays_shut_away_rejects_a_new_later_place():
    world = make_world()
    assert world.set_axis("box", "closed").ok
    before = World(world.schema, world.backend.clone())
    created = world.create("later container", "box", kind="container")
    assert created.ok

    assert world.stays_shut_away(created.id, before) is False


def test_w2_stays_shut_away_accepts_nested_containers_and_supporters():
    schema = WorldSchema.from_data(
        {
            "entities": [
                {"id": "room", "name": "Room", "kind": "area"},
                {"id": "outer", "name": "outer", "kind": "container", "openable": True, "open": True},
                {"id": "open_inner", "name": "open inner", "kind": "container", "openable": True, "open": True},
                {"id": "plain_inner", "name": "plain inner", "kind": "container"},
                {"id": "supporter", "name": "supporter", "kind": "supporter"},
            ]
        }
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    for entity_id in ("outer", "open_inner", "plain_inner", "supporter"):
        assert world.move(entity_id, "room").ok
    for entity_id in ("open_inner", "plain_inner", "supporter"):
        assert world.move(entity_id, "outer").ok
    assert world.set_axis("outer", "closed").ok
    before = World(world.schema, world.backend.clone())

    assert world.stays_shut_away("open_inner", before)
    assert world.stays_shut_away("plain_inner", before)
    assert world.stays_shut_away("supporter", before)


def test_w1_player_turn_must_not_create_with_declared_alias():
    world = make_world()
    assert "P" in world.schema.entities["pat"].aliases
    assert not world.is_hidden("pat")

    assert_refusal_is_unchanged(
        world, lambda: world.create("P", "room", player_turn=True), "that name is not available"
    )


def test_w1_player_turn_must_not_create_with_learned_alias():
    world = make_world()
    assert world.add_alias("key", "spark").ok
    assert world.resolve("spark") == "key"
    assert not world.is_hidden("key")

    assert_refusal_is_unchanged(
        world, lambda: world.create("spark", "room", player_turn=True), "that name is not available"
    )


def test_w1_default_create_must_not_change_existing_name_reason():
    world = make_world()

    assert_refusal_is_unchanged(world, lambda: world.create("key", "room"), "an entity already has that name")


def test_w2_default_create_must_not_refuse_hidden_parent_or_hidden_parent_chain():
    world = make_world()

    assert world.create("beside hidden room", "hidden_room").ok
    assert world.create("inside nested room", "nested_room").ok


def test_w2_stays_shut_away_must_not_write_either_world():
    later = make_world()
    assert later.set_axis("box", "closed").ok
    before = World(later.schema, later.backend.clone())
    later_state = later.export_state()
    before_state = before.export_state()

    assert later.stays_shut_away("box", before)
    assert later.export_state() == later_state
    assert before.export_state() == before_state


def test_w2_stays_shut_away_must_not_loop_on_parent_cycle():
    schema = WorldSchema.from_data(
        {
            "entities": [
                {"id": "room", "name": "Room", "kind": "area"},
                {"id": "first", "name": "first", "kind": "container"},
                {"id": "second", "name": "second", "kind": "container"},
            ]
        }
    )
    later = World(schema, MemoryBackend())
    assert later.seed().ok
    for world in (later, World(schema, later.backend.clone())):
        world.backend.assert_fact(world._fact("wk_parent", "first", value="second"))
        world.backend.assert_fact(world._fact("wk_parent", "second", value="first"))
    before = World(schema, later.backend.clone())

    assert later.stays_shut_away("first", before) is False


def test_w8_import_must_not_accept_created_entity_without_kind():
    world = make_world()
    created = world.create("missing kind", "room")
    assert created.ok
    snapshot = world.export_state()
    malformed = {
        **snapshot,
        "facts": [
            fact for fact in snapshot["facts"] if not (fact["subject"] == created.id and fact["predicate"] == "wk_kind")
        ],
    }
    before = world.export_state()

    result = world.import_state(malformed)

    assert not result.ok
    assert world.export_state() == before


def test_w8_import_must_not_accept_created_entity_with_unknown_kind():
    world = make_world()
    created = world.create("unknown kind", "room")
    assert created.ok
    snapshot = world.export_state()
    malformed = {
        **snapshot,
        "facts": [
            {**fact, "value": "not-a-kind"}
            if fact["subject"] == created.id and fact["predicate"] == "wk_kind"
            else fact
            for fact in snapshot["facts"]
        ],
    }
    before = world.export_state()

    result = world.import_state(malformed)

    assert not result.ok
    assert world.export_state() == before


def test_w8_import_must_not_accept_created_entity_with_valid_and_unknown_kinds():
    world = make_world()
    created = world.create("duplicate kind", "room")
    assert created.ok
    snapshot = world.export_state()
    malformed = {
        **snapshot,
        "facts": snapshot["facts"]
        + [{"predicate": "wk_kind", "subject": created.id, "object": None, "value": "not-a-kind"}],
    }
    before = world.export_state()

    result = world.import_state(malformed)

    assert not result.ok
    assert world.export_state() == before


def test_w8_import_must_not_accept_created_entity_with_empty_name():
    world = make_world()
    created = world.create("empty name", "room")
    assert created.ok
    snapshot = world.export_state()
    malformed = {
        **snapshot,
        "facts": [
            {**fact, "value": ""} if fact["subject"] == created.id and fact["predicate"] == "wk_name" else fact
            for fact in snapshot["facts"]
        ],
    }
    before = world.export_state()

    result = world.import_state(malformed)

    assert not result.ok
    assert world.export_state() == before


def test_w9_unavailable_ids_must_not_count_the_other_axis_pole():
    world = make_world()
    assert world.set_axis("box", "open").ok
    assert any("closed" in axis["poles"] for axis in world.axis_definitions("box"))

    assert "box" not in world.unavailable_ids({"box": "closed"})
