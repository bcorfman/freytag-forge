from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from storygame.runtime.candidate_matcher import uniquely_matched_authored_handoff
from storygame.runtime.facts import FactStore
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import NOT_REACHABLE, PLAYER_AUDIENCE, explain_reveal
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package import StoryPackageError
from storygame.story_package.loader import load_story_package
from storygame.story_package.models import (
    Audience,
    Item,
    KnowledgeDefinition,
    Location,
    Npc,
    RevealSource,
    RouteOperation,
    WorldSource,
)
from storygame.story_source.diagnostics import SourceError
from tests.story_source.helpers import compiled_story_copy, load_compiled_copy, patch_source

PACKAGE_ROOT = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(PACKAGE_ROOT)
REVEALS = ("k_sl_1a_b_r0", "k_sl_1a_f_r1")


def _scene_state() -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    state.active_event_ids.update({"SL-1A-E", "SL-1A-F"})
    return state


def test_scene_reveals_require_the_protagonist_to_reach_the_drawer() -> None:
    state = _scene_state()
    world = world_for(PACKAGE, state.facts)
    assert world.move("player", "outside_house").ok

    for knowledge_id in REVEALS:
        result = explain_reveal(state, PLAYER_AUDIENCE, PACKAGE.knowledge_indexes.by_id[knowledge_id])
        assert (result.eligible, result.reason) == (False, NOT_REACHABLE)

    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "Feel under the drawer.")
    assert not {candidate.id for candidate in projection.candidates} & set(REVEALS)
    assert uniquely_matched_authored_handoff("Feel under the drawer.", projection.candidates) is None
    assert uniquely_matched_authored_handoff("Feel in the gap.", projection.candidates) is None


def test_scene_reveals_are_reachable_at_home_but_not_from_the_truck() -> None:
    state = _scene_state()
    world = world_for(PACKAGE, state.facts)
    result = explain_reveal(state, PLAYER_AUDIENCE, PACKAGE.knowledge_indexes.by_id[REVEALS[0]])
    assert result.eligible
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "Feel under the drawer.")
    handoff = uniquely_matched_authored_handoff("Feel under the drawer.", projection.candidates)
    assert handoff is not None
    assert handoff.candidate.id == REVEALS[0]

    assert world.move("player", "outside_house").ok
    assert world.move("player", "truck_driver_seat").ok
    result = explain_reveal(state, PLAYER_AUDIENCE, PACKAGE.knowledge_indexes.by_id[REVEALS[0]])
    assert (result.eligible, result.reason) == (False, NOT_REACHABLE)


def test_scene_reveals_are_reachable_from_a_narrator_named_room_in_the_house() -> None:
    state = _scene_state()
    world = world_for(PACKAGE, state.facts)
    created = world.create("a narrator named room", parent="friend_home", kind="area")
    assert created.ok and created.id
    assert world.move("player", created.id).ok

    for knowledge_id in REVEALS:
        assert explain_reveal(state, PLAYER_AUDIENCE, PACKAGE.knowledge_indexes.by_id[knowledge_id]).eligible

    assert world.move("player", "outside_house").ok
    result = explain_reveal(state, PLAYER_AUDIENCE, PACKAGE.knowledge_indexes.by_id[REVEALS[0]])
    assert (result.eligible, result.reason) == (False, NOT_REACHABLE)


def test_scene_reveals_fail_open_when_the_protagonist_is_unplaced() -> None:
    state = _scene_state()
    world = world_for(PACKAGE, state.facts)
    assert world.set_unplaced("player", "unknown").ok

    for knowledge_id in REVEALS:
        assert explain_reveal(state, PLAYER_AUDIENCE, PACKAGE.knowledge_indexes.by_id[knowledge_id]).eligible


def _synthetic_state() -> tuple[RuntimeState, KnowledgeDefinition]:
    world = WorldSource(
        story_id="synthetic",
        protagonist_id="hero",
        locations=(
            Location(id="room_a", name="Room A"),
            Location(id="room_a_child", name="Room A Child", parent="room_a"),
            Location(id="room_b", name="Room B"),
        ),
        npcs=(Npc(id="hero", name="Hero"),),
        items=(Item(id="target", name="Target"),),
    )
    package = SimpleNamespace(world=world)
    state = RuntimeState.model_construct(
        package=package,
        current_scene_id="1A",
        phase="exposition",
        active_event_ids={"SL-1A-A"},
        fired_event_ids=set(),
        facts=FactStore(),
    )
    world_model = world_for(package, state.facts)
    assert world_model.place("hero", "room_a").ok
    assert world_model.place("target", "room_a").ok
    item = KnowledgeDefinition(
        id="k_target",
        statement="The target matters.",
        aliases=("target matters",),
        audience=Audience(kind="public", player_visible=True),
        available_in_scenes=("1A",),
        establishes=(RouteOperation(op="assert", fact_id="target_known", value=True),),
        source=RevealSource(kind="storylet_realization", storylet_id="SL-1A-A", realization_id="r1"),
        reach_entity_ids=("target",),
    )
    return state, item


def test_synthetic_reveal_reach_is_story_neutral() -> None:
    state, item = _synthetic_state()
    assert explain_reveal(state, PLAYER_AUDIENCE, item).eligible
    world = world_for(state.package, state.facts)
    assert world.move("hero", "room_b").ok
    result = explain_reveal(state, PLAYER_AUDIENCE, item)
    assert (result.eligible, result.reason, result.detail) == (False, NOT_REACHABLE, "target")


def test_synthetic_reveal_reach_allows_siblings_under_the_same_root() -> None:
    state, item = _synthetic_state()
    world = world_for(state.package, state.facts)
    assert world.move("hero", "room_a_child").ok

    assert explain_reveal(state, PLAYER_AUDIENCE, item).eligible


def test_synthetic_reveal_reach_fails_open_when_the_protagonist_is_unplaced() -> None:
    state, item = _synthetic_state()
    world = world_for(state.package, state.facts)
    assert world.set_unplaced("hero", "unknown").ok

    assert explain_reveal(state, PLAYER_AUDIENCE, item).eligible


def test_loader_rejects_an_unknown_reach_entity(tmp_path: Path) -> None:
    destination = compiled_story_copy(tmp_path)
    patch_source(
        destination / "source",
        "scenes/1A.yaml",
        "reveals[sl_1a_e].variants.r1.reach",
        ["undeclared_entity"],
    )

    with pytest.raises((StoryPackageError, SourceError), match="k_sl_1a_b_r0.*undeclared_entity"):
        load_compiled_copy(destination)
