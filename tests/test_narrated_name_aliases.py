from __future__ import annotations

from functools import cache
from pathlib import Path

import pytest

from storygame.runtime.draft_names import bind_name
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

STORY = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(STORY)
SCENES = tuple(scene.metadata.scene_id for scene in PACKAGE.scenes)
NEW_NAMES = ("cart of binders", "cart", "steel case", "twin", "relay")


@cache
def _state(scene_id: str) -> RuntimeState:
    if scene_id == "1A":
        return RuntimeState.bootstrap(PACKAGE)
    return state_from_snapshot(PACKAGE, load_entry_snapshot(STORY, scene_id), STORY)


def _visible_ids(state: RuntimeState) -> set[str]:
    world = world_for(PACKAGE, state.facts)
    return {entry.entity_id for entry in world.scene_view(PACKAGE.world.protagonist_id)}


@pytest.mark.parametrize(
    ("scene_id", "name", "expected_entity_id"),
    (
        ("2B", "cart of binders", "binder_cart"),
        ("2B", "cart", "binder_cart"),
        ("2B", "steel case", "evidence_case"),
        ("2C", "twin", "decoy_case"),
        ("3C", "relay", "broadcast_relay"),
    ),
    ids=lambda value: "-".join(value) if isinstance(value, tuple) else value,
)
def test_catalog_aliases_bind_to_their_scoped_entities(scene_id: str, name: str, expected_entity_id: str) -> None:
    """Catalog aliases bind to the intended entity in each scene entry state."""
    binding = bind_name(_state(scene_id), name)
    assert binding.status == "bound", (scene_id, name, binding)
    assert binding.entity_id == expected_entity_id


def test_existing_names_keep_their_current_bindings() -> None:
    """Existing narrated names continue binding to the same entities."""
    expected = (("2B", "brass plate", "case_plate"), ("2C", "data case", "evidence_case"))
    for scene_id, name, expected_entity_id in expected:
        binding = bind_name(_state(scene_id), name)
        assert binding.status == "bound", (scene_id, name, binding)
        assert binding.entity_id == expected_entity_id


@pytest.mark.parametrize(
    ("scene_id", "name", "target_entity_id"),
    (
        ("1A", "cart", "binder_cart"),
        ("1A", "steel case", "evidence_case"),
        ("3A", "cart", "binder_cart"),
        ("3A", "steel case", "evidence_case"),
        ("3B", "cart", "binder_cart"),
        ("3B", "steel case", "evidence_case"),
    ),
)
def test_new_aliases_do_not_leak_beyond_visible_placed_entities(
    scene_id: str, name: str, target_entity_id: str
) -> None:
    """A new alias may resolve only when its target is visible in that entry state."""
    state = _state(scene_id)
    binding = bind_name(state, name)
    assert target_entity_id in _visible_ids(state) or binding.entity_id != target_entity_id, (
        scene_id,
        name,
        binding,
    )


def test_new_aliases_never_create_ambiguous_entry_bindings() -> None:
    """Each new name is either uniquely bound or unavailable in every scene entry state."""
    for scene_id in SCENES:
        for name in NEW_NAMES:
            binding = bind_name(_state(scene_id), name)
            assert binding.status in {"bound", "unavailable"}, (scene_id, name, binding)
