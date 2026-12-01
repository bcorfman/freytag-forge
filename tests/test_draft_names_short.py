from pathlib import Path

import pytest

from storygame.runtime.draft_names import bind_name, known_ids, new_name_available
from storygame.runtime.draft_travel import reachable_listing_entity_ids
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.knowledge import scoped_alias_entity_ids_all
from storygame.runtime.reference_resolution import resolve_references
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import display_name, world_for
from storygame.story_package.loader import load_story_package

ROOT = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(ROOT)
SCENES = tuple(scene.metadata.scene_id for scene in PACKAGE.scenes)


def _state(scene_id: str) -> RuntimeState:
    if scene_id == "1A":
        return RuntimeState.bootstrap(PACKAGE)
    return state_from_snapshot(PACKAGE, load_entry_snapshot(ROOT, scene_id), ROOT)


@pytest.mark.parametrize("scene_id", SCENES)
def test_every_shown_name_binds_at_every_scene_start(scene_id: str) -> None:
    state = _state(scene_id)
    world = world_for(PACKAGE, state.facts)
    ids = {entry.entity_id for entry in world.scene_view(PACKAGE.world.protagonist_id)}
    ids.update(reachable_listing_entity_ids(state))
    for entity_id in ids:
        if not world.exists(entity_id) or any(world.is_hidden(item) for item in (entity_id, *world.chain(entity_id))):
            continue
        binding = bind_name(state, display_name(PACKAGE, state.facts, world, entity_id))
        assert binding.status == "bound", (scene_id, entity_id, binding)
        assert binding.entity_id == entity_id


@pytest.mark.parametrize("scene_id", SCENES)
def test_every_eligible_short_form_binds(scene_id: str) -> None:
    state = _state(scene_id)
    world = world_for(PACKAGE, state.facts)
    scene = next(item for item in PACKAGE.scenes if item.metadata.scene_id == scene_id)
    bindable_ids = known_ids(state) | reachable_listing_entity_ids(state)
    for entity in (*PACKAGE.world.groups, *PACKAGE.world.items):
        for alias in entity.scoped_aliases:
            matches = scoped_alias_entity_ids_all(
                PACKAGE.world,
                alias,
                scene=scene,
                protagonist_id=PACKAGE.world.protagonist_id,
                scope_world=world,
            )
            if matches == (entity.id,) and entity.id in bindable_ids:
                assert bind_name(state, alias).entity_id == entity.id


def test_hidden_and_shared_short_forms() -> None:
    state = _state("1A")
    assert bind_name(state, "token").status == "unavailable"
    assert bind_name(state, "my phone").status == "unavailable"
    chair = next(item for item in PACKAGE.world.items if item.id == "workstation_chair")
    world = PACKAGE.world.model_copy(
        update={
            "items": tuple(
                item.model_copy(update={"scoped_aliases": (*item.scoped_aliases, "phone")}) if item is chair else item
                for item in PACKAGE.world.items
            )
        }
    )
    shared = bind_name(RuntimeState.bootstrap(PACKAGE.model_copy(update={"world": world})), "phone")
    assert shared.status == "ambiguous"
    assert set(shared.candidates) == {"michelle_phone", "workstation_chair"}


def test_new_name_cannot_take_a_short_name() -> None:
    state = _state("1A")
    for alias in ("phone", "truck"):
        assert bind_name(state, alias).status in {"bound", "ambiguous"}
        assert not new_name_available(state, alias)


def test_todays_game_reads_the_new_short_names() -> None:
    result = resolve_references(_state("1A"), "Inspect the phone, truck, and laptop.")
    assert result.outcome == "resolved"
    assert dict(result.resolutions) == {
        "phone": "michelle_phone",
        "truck": "kristin_truck",
        "laptop": "kristin_laptop",
    }


def test_withheld_real_name_never_binds(monkeypatch: pytest.MonkeyPatch) -> None:
    state = _state("3B")
    world = world_for(PACKAGE, state.facts)
    labels = {
        "senior_official": "The Liaison",
        "rebecca": "The Prisoner",
    }
    original_display_name = display_name

    def withheld_display_name(package, facts, current_world, entity_id):
        return labels.get(
            entity_id,
            original_display_name(package, facts, current_world, entity_id),
        )

    monkeypatch.setattr("storygame.runtime.draft_names.display_name", withheld_display_name)

    for entity_id, shown_name in labels.items():
        binding = bind_name(state, shown_name)
        assert binding.status == "bound"
        assert binding.entity_id == entity_id
        real_name = world.name(entity_id)
        assert bind_name(state, real_name).status == "unavailable"
        assert not new_name_available(state, real_name)
