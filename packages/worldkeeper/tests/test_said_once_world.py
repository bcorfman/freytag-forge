from worldkeeper import MemoryBackend, World, WorldSchema


def _world(data):
    world = World(WorldSchema.from_data(data), MemoryBackend())
    assert world.seed().ok
    return world


def test_first_place_is_set_once_and_kept_after_multiple_moves():
    world = _world(
        {
            "entities": [
                {"id": "room", "name": "room", "kind": "area"},
                {"id": "other", "name": "other", "kind": "area"},
                {"id": "third", "name": "third", "kind": "area"},
                {"id": "coin", "name": "coin", "kind": "thing"},
            ]
        }
    )

    assert world.place("coin", "room").ok
    assert world.move("coin", "other").ok
    assert world.first_place("coin") == ("room", "in")
    assert world.move("coin", "third").ok
    assert world.first_place("coin") == ("room", "in")


def test_background_container_contents_respect_authored_names_and_removals():
    world = _world(
        {
            "entities": [
                {
                    "id": "kitchen",
                    "name": "kitchen",
                    "kind": "area",
                    "room_kind": "kitchen",
                    "background_remove": ["sponge", "cooking pots"],
                },
                {"id": "dishes", "name": "dishes", "kind": "thing"},
            ]
        }
    )

    cupboard = next(entity for entity in world.entity_ids() if world.name(entity) == "kitchen cupboard")
    assert world.given_with(cupboard) == ()
    assert not any(world.name(entity) == "sponge" for entity in world.entity_ids())
    assert not any(world.name(entity) == "dishes" and world.is_background(entity) for entity in world.entity_ids())


def test_hidden_or_never_found_background_contents_are_not_revealed():
    world = _world(
        {
            "entities": [
                {"id": "kitchen", "name": "kitchen", "kind": "area", "room_kind": "kitchen"},
                {"id": "observer", "name": "observer", "kind": "character"},
                {"id": "hidden", "name": "hidden thing", "kind": "thing", "hidden": True},
                {"id": "never", "name": "never found", "kind": "thing"},
            ]
        }
    )

    assert world.place("observer", "kitchen").ok
    assert world.place("hidden", "kitchen").ok

    visible = {entry.entity_id for entry in world.scene_view("observer")}
    assert "hidden" not in visible
    assert "never" not in visible
