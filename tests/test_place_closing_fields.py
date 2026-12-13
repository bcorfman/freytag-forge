import pytest

from storygame.story_cli import main
from storygame.story_package import StoryPackageError
from storygame.story_source.diagnostics import SourceError
from tests.story_source.helpers import compiled_story_copy, load_compiled_copy, patch_source


def test_closing_fields_reach_the_loaded_package(tmp_path):
    root = compiled_story_copy(tmp_path)
    patch_source(root, "source/catalog.yaml", "places.friend_home.closes_when", "scene_1b_entry_known")
    patch_source(root, "source/catalog.yaml", "places.friend_home.closed_text", "The patrol marked the house.")

    package = load_compiled_copy(root)

    place = next(place for place in package.world.locations if place.id == "friend_home")
    assert place.closes_when == "scene_1b_entry_known"
    assert place.closed_text == "The patrol marked the house."


@pytest.mark.parametrize("value", ["not_a_fact", "unknown_scene_entry_known"])
def test_closes_when_must_name_a_known_fact_or_scene_entry(tmp_path, value):
    root = compiled_story_copy(tmp_path)
    patch_source(root, "source/catalog.yaml", "places.friend_home.closes_when", value)

    with pytest.raises((StoryPackageError, SourceError), match=r"friend_home.*" + value):
        load_compiled_copy(root)


@pytest.mark.parametrize(
    "field, value",
    [("closes_when", "scene_1b_entry_known"), ("closed_text", "The patrol marked the house.")],
)
def test_a_place_with_only_one_closing_field_is_accepted(tmp_path, field, value):
    root = compiled_story_copy(tmp_path)
    patch_source(root, "source/catalog.yaml", f"places.friend_home.{field}", value)

    package = load_compiled_copy(root)

    place = next(place for place in package.world.locations if place.id == "friend_home")
    assert getattr(place, field) == value


def test_closed_text_must_not_be_blank(tmp_path):
    root = compiled_story_copy(tmp_path)
    patch_source(root, "source/catalog.yaml", "places.friend_home.closed_text", "   ")

    with pytest.raises((StoryPackageError, SourceError), match="closed_text.*non-blank"):
        load_compiled_copy(root)


def test_explicitly_empty_closed_text_is_accepted(tmp_path):
    root = compiled_story_copy(tmp_path)
    patch_source(root, "source/catalog.yaml", "places.friend_home.closed_text", None)

    package = load_compiled_copy(root)

    place = next(place for place in package.world.locations if place.id == "friend_home")
    assert place.closed_text is None


def test_story_cli_sets_both_closing_fields(tmp_path, monkeypatch):
    root = compiled_story_copy(tmp_path)
    monkeypatch.chdir(root / "source")

    assert (
        main(["--story", "continuity-initiative", "set", "entity:friend_home.closes_when", "scene_1b_entry_known"]) == 0
    )
    assert (
        main(
            [
                "--story",
                "continuity-initiative",
                "set",
                "entity:friend_home.closed_text",
                '"The patrol marked the house."',
            ]
        )
        == 0
    )

    package = load_compiled_copy(root)
    place = next(place for place in package.world.locations if place.id == "friend_home")
    assert place.closes_when == "scene_1b_entry_known"
    assert place.closed_text == "The patrol marked the house."
