from copy import deepcopy

from worldkeeper import BatchItem, MemoryBackend, World, WorldSchema


def make_world():
    schema = WorldSchema.from_data(
        {
            "entities": [
                {"id": "house", "name": "house", "kind": "area"},
                {"id": "room", "name": "room", "kind": "area", "parent": "house"},
                {"id": "outside", "name": "outside", "kind": "area"},
                {"id": "hidden_area", "name": "hidden area", "kind": "area", "hidden": True},
                {"id": "hero", "name": "hero", "kind": "character"},
                {"id": "fixed", "name": "fixed", "kind": "furniture", "fixed": True},
            ]
        }
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    assert world.move("hero", "house").ok
    assert world.place("fixed", "house").ok
    return world


def unchanged(world, operation):
    before = set(world.backend.matching_all())
    result = operation()
    assert not result.ok
    assert set(world.backend.matching_all()) == before


def test_connections_validate_created_area_endpoints_and_refuse_bad_inputs():
    world = make_world()
    made = world.create("made", "outside", kind="area")
    other = world.create("other", "outside", kind="area")
    assert made.ok and other.ok

    assert world.add_connection(made.id, "house").ok
    assert world.connections() == ((made.id, "house"),)

    for area_id, to_id in (
        ("missing", "house"),
        (made.id, "missing"),
        ("house", made.id),
        ("hero", made.id),
        (made.id, "hero"),
        (made.id, made.id),
        (made.id, "house"),
        ("house", made.id),
    ):
        unchanged(world, lambda area_id=area_id, to_id=to_id: world.add_connection(area_id, to_id))

    hidden = world.create("hidden made", "outside", kind="area")
    assert hidden.ok
    world.backend.assert_fact(world._fact("wk_hidden", hidden.id, value="true"))
    unchanged(world, lambda: world.add_connection(hidden.id, "house"))

    hidden_parent = world.create("hidden parent", "outside", kind="area")
    nested = world.create("nested", hidden_parent.id, kind="area")
    assert hidden_parent.ok and nested.ok
    world.backend.assert_fact(world._fact("wk_hidden", hidden_parent.id, value="true"))
    unchanged(world, lambda: world.add_connection(nested.id, "house"))
    unchanged(world, lambda: world.add_connection(other.id, hidden_parent.id))


def test_created_area_parent_nearness_does_not_connect_it_and_reach_uses_connections():
    world = make_world()
    made = world.create("made", "outside", kind="area")
    chained = world.create("chained", made.id, kind="area")
    assert made.ok and chained.ok
    routes = ()

    reachable, shut = world.reachable_areas("house", routes, "hero")
    assert reachable == frozenset({"house", "room"})
    assert shut == frozenset()

    assert world.add_connection(made.id, "house").ok
    reachable, _ = world.reachable_areas("house", routes, "hero")
    assert made.id in reachable and chained.id not in reachable

    assert world.add_connection(chained.id, made.id).ok
    reachable, _ = world.reachable_areas("house", routes, "hero")
    assert {made.id, chained.id} <= reachable

    # A connection is only a route from its authored/created destination to the made area.
    reverse, _ = world.reachable_areas(made.id, routes, "hero")
    assert reverse == frozenset({made.id, chained.id})

    # The connection itself never supplies a route out of the created area.
    reverse, _ = world.reachable_areas(made.id, routes, "hero")
    assert "house" not in reverse


def test_state_round_trip_preserves_created_world_and_rejects_unknown_connection_subject():
    source = make_world()
    result = source.create_batch(
        [
            BatchItem("area", "made", kind="area", parent_id="outside"),
            BatchItem("box", "box", kind="container", parent_ref="area"),
            BatchItem("person", "person", kind="character", parent_ref="area"),
        ]
    )
    assert result.ok
    area_id, box_id, person_id = (result.ids[key] for key in ("area", "box", "person"))
    assert source.set_description(area_id, "A made place.").ok
    assert source.add_commitment("promise", "hero", "keep this", about=(area_id,)).ok
    assert source.add_connection(area_id, "house").ok
    assert source.move(box_id, "hero").ok
    assert source.set_status(person_id, "destroyed").ok
    remembered = source.remembered("hero")
    snapshot = source.export_state()

    target = World(source.schema, MemoryBackend())
    assert target.import_state(snapshot).ok
    assert target.export_state() == snapshot
    assert target.entity_ids() == source.entity_ids()
    assert target.connections() == source.connections()
    assert target.description(area_id) == source.description(area_id)
    assert target.commitments_about(area_id) == source.commitments_about(area_id)
    assert target.remembered("hero") == remembered
    assert target.reachable_areas("house", (), "hero") == source.reachable_areas("house", (), "hero")
    assert not target.move("fixed", "outside").ok
    assert source.create("next", "outside").id == target.create("next", "outside").id

    before = set(target.backend.matching_all())
    invalid = deepcopy(snapshot)
    invalid["facts"].append({"predicate": "wk_connection", "subject": "unknown", "object": "house", "value": None})
    result = target.import_state(invalid)
    assert not result.ok
    assert set(target.backend.matching_all()) == before
