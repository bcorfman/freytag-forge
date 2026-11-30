import pytest

from worldkeeper import MemoryBackend, SchemaError, World, WorldSchema


def _world(data):
    world = World(WorldSchema.from_data(data), MemoryBackend())
    assert world.seed().ok
    return world


def _vehicle_data(extra=(), **vehicle):
    return {
        "entities": [
            {"id": "yard", "name": "yard", "kind": "area"},
            {"id": "observer", "name": "observer", "kind": "character"},
            {"id": "vehicle", "name": "vehicle", "kind": "vehicle", **vehicle},
            {"id": "cargo", "name": "cargo", "kind": "thing"},
            *extra,
        ]
    }


def test_default_queries_and_vehicle_visibility_keep_current_behavior():
    world = _world(_vehicle_data())
    assert world.move("observer", "yard").ok
    assert world.move("vehicle", "yard").ok
    assert world.move("cargo", "vehicle").ok

    assert world.is_visible("cargo")
    assert not world.sees("observer", "cargo")
    assert world.contents_complete("vehicle") is False

    assert world.move("observer", "vehicle").ok
    assert world.sees("observer", "cargo")


def test_declared_view_is_visible_from_place_until_blocked():
    world = _world(
        _vehicle_data(
            extra=(
                {
                    "id": "barrier",
                    "name": "barrier",
                    "kind": "thing",
                    "axes": [{"poles": ["clear", "holding"]}],
                },
            ),
            view=[{"from": "yard", "blocked_by": {"axis": "barrier", "pole": "holding"}}],
        )
    )
    assert world.move("observer", "yard").ok
    assert world.move("vehicle", "yard").ok
    assert world.move("cargo", "vehicle").ok
    assert world.sees("observer", "cargo")

    assert world.set_axis("barrier", "holding").ok
    assert not world.sees("observer", "cargo")


@pytest.mark.parametrize(
    "declaration, message",
    [
        ({"view": "yard"}, "view"),
        ({"view": [{"from": "missing"}]}, "view from"),
        ({"view": [{"from": "yard", "blocked_by": "barrier"}]}, "blocked_by"),
        ({"view": [{"from": "yard", "blocked_by": {"axis": "missing", "pole": "clear"}}]}, "axis"),
        ({"view": [{"from": "yard", "blocked_by": {"axis": "barrier", "pole": "missing"}}]}, "pole"),
        ({"contents_complete": "yes"}, "contents_complete"),
    ],
)
def test_view_and_scope_declarations_are_validated(declaration, message):
    with pytest.raises(SchemaError, match=message):
        WorldSchema.from_data(
            {
                "entities": [
                    {"id": "yard", "name": "yard", "kind": "area"},
                    {"id": "barrier", "name": "barrier", "kind": "thing", "axes": [{"poles": ["clear", "holding"]}]},
                    {"id": "vehicle", "name": "vehicle", "kind": "vehicle", **declaration},
                ]
            }
        )


def test_contents_complete_defaults_false_and_accepts_true():
    world = _world(
        {
            "entities": [
                {"id": "room", "name": "room", "kind": "area"},
                {"id": "complete", "name": "complete", "kind": "container", "contents_complete": True},
                {"id": "open", "name": "open", "kind": "container"},
            ]
        }
    )
    assert world.contents_complete("complete") is True
    assert world.contents_complete("open") is False


def test_fixed_in_view_reads_declared_and_listed_things():
    world = _world(
        {
            "entities": [
                {"id": "yard", "name": "yard", "kind": "area"},
                {"id": "observer", "name": "observer", "kind": "character"},
                {"id": "declared", "name": "declared", "kind": "thing", "fixed": True},
                {"id": "movable", "name": "movable", "kind": "thing"},
                {"id": "listed", "name": "listed", "kind": "thing"},
            ]
        }
    )
    assert world.move("observer", "yard").ok
    for entity_id in ("declared", "movable", "listed"):
        assert world.place(entity_id, "yard").ok
    assert world.fixed_in_view("declared", "observer")
    assert not world.fixed_in_view("movable", "observer")
    assert world.fixed_in_view("listed", "observer", {"listed"})


def test_fixed_in_view_reads_both_stored_marks():
    world = _world(
        {
            "entities": [
                {"id": "yard", "name": "yard", "kind": "area"},
                {"id": "observer", "name": "observer", "kind": "character"},
            ]
        }
    )
    assert world.move("observer", "yard").ok
    created = world.create("created", "yard", fixed=True)
    assert created.ok
    assert world.fixed_in_view(created.id, "observer")
    marked = world.create("marked", "yard")
    assert marked.ok
    world._add("wk_fixed", marked.id, "true")
    assert world.fixed_in_view(marked.id, "observer")


def test_fixed_in_view_needs_the_thing_in_sight_here():
    world = _world(
        {
            "entities": [
                {"id": "yard", "name": "yard", "kind": "area"},
                {"id": "other", "name": "other", "kind": "area"},
                {"id": "observer", "name": "observer", "kind": "character"},
                {"id": "fixed", "name": "fixed", "kind": "thing", "fixed": True},
            ]
        }
    )
    assert world.move("observer", "yard").ok
    assert world.place("fixed", "other").ok
    assert not world.fixed_in_view("fixed", "observer")


def test_fixed_in_view_never_reports_a_kind_of_area():
    world = _world(
        {
            "kinds": [{"id": "room", "is": ["area"]}],
            "entities": [
                {"id": "yard", "name": "yard", "kind": "area"},
                {"id": "den", "name": "den", "kind": "room", "parent": "yard", "fixed": True},
                {"id": "character", "name": "character", "kind": "character"},
            ],
        }
    )
    assert world.place("character", "den").ok
    assert world.fixed_in_view("den", "character", {"den"}) is False
