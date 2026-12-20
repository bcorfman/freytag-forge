from __future__ import annotations

from worldkeeper.model import MemoryBackend, World, WorldSchema


def make_world():
    schema = WorldSchema.from_data(
        {
            "kinds": [
                {"id": "stool", "is": ["supporter"], "enterable": True},
                {"id": "desk", "is": ["supporter"]},
            ],
            "entities": [
                {"id": "room", "name": "room", "kind": "area"},
                {"id": "chair", "name": "chair", "kind": "stool", "seat_for": "room"},
                {"id": "bench", "name": "bench", "kind": "desk"},
                {"id": "seat_a", "name": "seat a", "kind": "stool", "seat_for": "bench"},
                {"id": "seat_b", "name": "seat b", "kind": "stool", "seat_for": "bench"},
                {"id": "vehicle", "name": "vehicle", "kind": "vehicle"},
                {"id": "hidden_chair", "name": "hidden chair", "kind": "stool", "seat_for": "room"},
                {"id": "table", "name": "table", "kind": "supporter"},
                {"id": "sitter", "name": "sitter", "kind": "character"},
                {"id": "other", "name": "other", "kind": "character"},
            ],
        }
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    for entity_id in ("chair", "bench", "vehicle", "hidden_chair", "table", "sitter", "other"):
        assert world.place(entity_id, "room").ok
    assert world.place("seat_a", "bench").ok
    assert world.place("seat_b", "bench").ok
    world.backend.assert_fact(world._fact("wk_hidden", "hidden_chair", value="true"))
    return world


def test_seat_itself_with_room() -> None:
    world = make_world()

    assert world.seat_to_sit_at("chair", "sitter") == "chair"


def test_furniture_resolves_to_its_seat() -> None:
    world = make_world()

    assert world.seat_to_sit_at("bench", "sitter") == "seat_a"


def test_furniture_uses_first_free_sorted_seat() -> None:
    world = make_world()
    assert world.move("other", "seat_a").ok

    assert world.seat_to_sit_at("bench", "sitter") == "seat_b"


def test_occupied_seat_has_no_room() -> None:
    world = make_world()
    assert world.move("other", "chair").ok

    assert world.seat_to_sit_at("chair", "sitter") is None


def test_sitter_already_in_seat_returns_none() -> None:
    world = make_world()
    assert world.move("sitter", "chair").ok

    assert world.seat_to_sit_at("chair", "sitter") is None


def test_vehicle_is_not_a_sit_at_target() -> None:
    world = make_world()

    assert world.seat_to_sit_at("vehicle", "sitter") is None


def test_hidden_seat_is_not_a_sit_at_target() -> None:
    world = make_world()

    assert world.seat_to_sit_at("hidden_chair", "sitter") is None


def test_furniture_without_seat_returns_none() -> None:
    world = make_world()

    assert world.seat_to_sit_at("table", "sitter") is None


def test_unknown_target_returns_none() -> None:
    world = make_world()

    assert world.seat_to_sit_at("missing", "sitter") is None
