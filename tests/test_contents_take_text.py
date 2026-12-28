from pathlib import Path

import pytest

from storygame.runtime.state import RuntimeState
from storygame.runtime.taking import take_before_put
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from storygame.story_source import SourceError
from tests.story_source.helpers import compiled_story_copy, patch_source
from tests.story_words import sw
from tests.test_taking import Item, make_world, package

ROOT = Path(__file__).parents[1]
PACKAGE = load_story_package(ROOT / "data/stories/continuity-initiative")
DRAWER_LINE = (
    "Whoever came for her tablet never bothered with this drawer. "
    "It comes out of its place without disturbing anything else."
)


@pytest.mark.parametrize("item_name", ("pens", "binder clips", "stapler", "spare batteries"))
def test_taking_any_drawer_item_uses_the_drawer_line(item_name: str) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    world = world_for(PACKAGE, state.facts)
    assert world.set_axis("friend_drawer", "open").ok

    result = take_before_put(world, PACKAGE, f"Take the {item_name}.", lambda *_: True)

    assert DRAWER_LINE in result.steps
    assert all("picked up" not in step for step in result.steps)


def test_an_item_with_its_own_take_text_ignores_the_container_line() -> None:
    drawer = Item("drawer", "drawer", fixed=True, contents_take_text="The drawer line.", kind="container")
    item = Item("item", "widget", take_text=sw("$player.first picked up the widget."))
    world = make_world([drawer, item], {"drawer": "park_bench", "item": "drawer"})

    result = take_before_put(world, package([drawer, item]), "Take the widget.", lambda *_: True)

    assert result.steps == (sw("$player.first picked up the widget."),)


def test_a_container_without_the_field_keeps_the_plain_sentence() -> None:
    drawer = Item("drawer", "drawer", fixed=True, kind="container")
    item = Item("item", "widget")
    world = make_world([drawer, item], {"drawer": "park_bench", "item": "drawer"})

    result = take_before_put(world, package([drawer, item]), "Take the widget.", lambda *_: True)

    assert result.steps == (sw("$player.first picked up the widget from the drawer."),)


def test_contents_take_text_round_trips_through_story_source(tmp_path: Path) -> None:
    root = compiled_story_copy(tmp_path)
    patch_source(root, "source/catalog.yaml", "items.friend_drawer.contents_take_text", DRAWER_LINE)

    loaded = load_story_package(root)

    drawer = next(item for item in loaded.world.items if item.id == "friend_drawer")
    assert drawer.contents_take_text == DRAWER_LINE

    patch_source(root, "source/catalog.yaml", "items.friend_drawer.contents_take_text", "")
    with pytest.raises(SourceError) as error:
        load_story_package(root)
    assert any("contents_take_text" in diagnostic.message for diagnostic in error.value.diagnostics)
