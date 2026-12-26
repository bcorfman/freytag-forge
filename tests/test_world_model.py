from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.contracts import FactOperation, NarrationSegment, ResolvedTurnProposal, StoryEventProposal
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact, FactStore
from storygame.runtime.persistence import RuntimeStateSqliteStore
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import ProgressionValidator, ProposalValidationError
from storygame.runtime.world_model import (
    WORLD_EFFECTS_APPLIED,
    WorldEffectRefusal,
    apply_world_effects,
    world_for,
    world_schema_data,
)
from storygame.story_package.loader import load_story_package
from storygame.story_package.models import Entity, WorldEffect, WorldSource
from storygame.story_source.diagnostics import SourceError
from tests.story_source.helpers import compiled_story_copy, load_compiled_copy, patch_source
from tests.story_words import sw


def test_unnamed_label_needs_named_by() -> None:
    with pytest.raises(ValueError, match="character 'The stranger'"):
        Entity(id="stranger", name="The stranger", unnamed_label="the stranger")


def test_character_named_by_must_be_a_declared_fact() -> None:
    raw = PACKAGE.world.model_dump(mode="python")
    raw["npcs"][0]["unnamed_label"] = "the unnamed person"
    raw["npcs"][0]["named_by"] = "missing_fact"

    with pytest.raises(ValueError, match=sw("character '$player.first.*undeclared story fact 'missing_fact'")):
        WorldSource.model_validate(raw)


PACKAGE_ROOT = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(PACKAGE_ROOT)


def effect_package(*effects: dict) -> object:
    fact_id = "facility_proof"
    world = PACKAGE.world.model_copy(
        update={"fact_effects": {fact_id: tuple(WorldEffect.model_validate(effect) for effect in effects)}}
    )
    return PACKAGE.model_copy(update={"world": world})


def asserted(fact_id: str, value: str = "true") -> Fact:
    return Fact(predicate=fact_id, subject="story", value=value)


@pytest.mark.component
def test_world_schema_data_is_plain_and_covers_authored_entities() -> None:
    data = world_schema_data(PACKAGE)

    def plain(value):
        assert value is None or isinstance(value, (dict, list, str, bool, int))
        if isinstance(value, dict):
            for child in value.values():
                plain(child)
        elif isinstance(value, list):
            for child in value:
                plain(child)

    plain(data)
    entities = {entity["id"]: entity for entity in data["entities"]}
    assert {entity["kind"] for entity in entities.values()} == {
        "area",
        "character",
        "thing",
        "container",
        "vehicle",
        "desk",
        "seat",
        "opening",
        "group",
        "supporter",
    }
    for entity in PACKAGE.world.locations:
        assert entities[entity.id]["kind"] == "area"
    for entity in PACKAGE.world.npcs:
        assert entities[entity.id]["kind"] == "character"
    for item in PACKAGE.world.items:
        assert entities[item.id]["kind"] == item.kind
        if item.fixed is None:
            assert "fixed" not in entities[item.id]
        else:
            assert entities[item.id]["fixed"] is item.fixed


@pytest.mark.component
def test_world_for_uses_the_given_fact_store() -> None:
    facts = FactStore()
    world = world_for(PACKAGE, facts)
    world.seed()

    assert world.backend is facts


@pytest.mark.component
def test_bootstrap_seeds_world_facts() -> None:
    state = RuntimeState.bootstrap(PACKAGE)

    assert any(fact.predicate.startswith("wk_") for fact in state.facts.asserted)


def test_w9_progression_dependencies_honor_world_status_unavailability() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    world = world_for(PACKAGE, state.facts)
    assert world.set_status("key_evidence", "destroyed").ok

    validator = ProgressionValidator(PACKAGE)
    assert "key_evidence" not in validator.unsatisfied_dependencies("1A", state.facts)

    assert world.set_status("friend_phone", "destroyed").ok
    assert "key_evidence" in validator.unsatisfied_dependencies("1A", state.facts)


def test_w9_progression_dependencies_must_not_name_missing_fallback_dependency() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    world = world_for(PACKAGE, state.facts)
    assert world.set_status("key_evidence", "missing").ok
    assert world.set_status("friend_phone", "missing").ok

    assert "key_evidence" not in ProgressionValidator(PACKAGE).unsatisfied_dependencies("1A", state.facts)


@pytest.mark.component
def test_every_world_effect_shape_is_applied() -> None:
    package = effect_package(
        {"move": "key_evidence", "parent": "friend_home"},
        {"move": "key_evidence", "parent": "n_test_box_1", "under": True},
        {"reveal": "key_evidence"},
        {"accompany": "friend", "with": "player"},
        {"set_axis": "player", "value": "captive"},
    )
    facts = FactStore(asserted={asserted("facility_proof")})
    world = world_for(package, facts)
    world.seed()
    assert world.create("test box", "friend_home", kind="container").ok

    refusals = apply_world_effects(package, facts)

    assert not refusals
    assert world_for(package, facts).parent("key_evidence") == "n_test_box_1"
    assert world_for(package, facts).relation("key_evidence") == "under"
    assert world_for(package, facts).companions("player") == ("friend",)
    assert world_for(package, facts).axis_values("player")["captive"] == "captive"


@pytest.mark.component
def test_world_effects_apply_once_and_mark_the_fact() -> None:
    package = effect_package({"move": "key_evidence", "parent": "los_angeles_park"})
    state = RuntimeState.bootstrap(package)
    state.facts.assert_fact(asserted("facility_proof"))

    assert apply_world_effects(package, state.facts) == ()
    state_world = world_for(package, state.facts)
    assert state_world.parent("key_evidence") == "los_angeles_park"
    assert Fact(predicate=WORLD_EFFECTS_APPLIED, subject="story", object="facility_proof") in state.facts.asserted

    state_world.reveal("key_evidence")
    assert state_world.move("key_evidence", "regional_facility").ok
    assert apply_world_effects(package, state.facts) == ()
    assert world_for(package, state.facts).parent("key_evidence") == "regional_facility"


@pytest.mark.component
def test_refused_effect_is_logged_and_marked(caplog) -> None:
    package = effect_package({"set_axis": "player", "value": "not-an-axis"})
    state = RuntimeState.bootstrap(package)
    state.facts.assert_fact(asserted("facility_proof"))

    with caplog.at_level("WARNING"):
        refusals = apply_world_effects(package, state.facts)

    assert len(refusals) == 1
    assert isinstance(refusals[0], WorldEffectRefusal)
    assert "world effect refused" in caplog.text
    assert Fact(predicate=WORLD_EFFECTS_APPLIED, subject="story", object="facility_proof") in state.facts.asserted


@pytest.mark.component
def test_runtime_state_apply_proposal_applies_asserted_world_effects() -> None:
    package = effect_package({"move": "key_evidence", "parent": "los_angeles_park"})
    state = RuntimeState.bootstrap(package)
    proposal = ResolvedTurnProposal(
        segments=(NarrationSegment(kind="narration", text="The evidence shifts."),),
        operations=(FactOperation(operation="assert", fact=asserted("facility_proof")),),
    )

    state.apply_proposal(proposal)
    assert world_for(package, state.facts).parent("key_evidence") == "los_angeles_park"


@pytest.mark.component
def test_pacing_applies_effects_from_fact_asserted_directly() -> None:
    package = effect_package({"move": "key_evidence", "parent": "los_angeles_park"})
    state = RuntimeState.bootstrap(package)
    state.facts.assert_fact(asserted("facility_proof"))

    RuntimeEngine(state, lambda _: {})._activate_pacing()
    assert world_for(package, state.facts).parent("key_evidence") == "los_angeles_park"


@pytest.mark.component
def test_canonical_route_path_applies_world_effects(monkeypatch) -> None:
    package = effect_package({"move": "key_evidence", "parent": "los_angeles_park"})
    package = package.model_copy(
        update={
            "storylet_routes": package.storylet_routes.model_copy(update={"bridge_events": (), "resolution_events": ()})
        }
    )
    state = RuntimeState.bootstrap(package)
    state.facts.assert_fact(asserted("facility_proof"))
    engine = RuntimeEngine(state, lambda _: {})

    engine._apply_canonical_route_events()

    assert world_for(package, state.facts).parent("key_evidence") == "los_angeles_park"


@pytest.mark.component
def test_world_facts_and_effect_markers_survive_sqlite_save_load(tmp_path) -> None:
    package = effect_package({"move": "key_evidence", "parent": "los_angeles_park"})
    state = RuntimeState.bootstrap(package)
    state.facts.assert_fact(asserted("facility_proof"))
    apply_world_effects(package, state.facts)
    store = RuntimeStateSqliteStore(tmp_path / "state.sqlite")
    store.save("session", state)

    restored = store.load("session", package)

    assert any(fact.predicate.startswith("wk_") for fact in restored.facts.asserted)
    assert Fact(predicate=WORLD_EFFECTS_APPLIED, subject="story", object="facility_proof") in restored.facts.asserted
    assert world_for(package, restored.facts).parent("key_evidence") == "los_angeles_park"


@pytest.mark.component
@pytest.mark.parametrize("predicate", ["wk_parent", WORLD_EFFECTS_APPLIED])
def test_provider_rejects_world_fact_mutations(predicate: str) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    validator = ProgressionValidator(PACKAGE)
    fact = Fact(predicate=predicate, subject="story", value="true")
    operation = FactOperation(operation="assert", fact=fact)
    proposal = ResolvedTurnProposal(
        segments=(NarrationSegment(kind="narration", text="No change."),),
        operations=(operation,),
    )

    with pytest.raises(ProposalValidationError, match="world facts") as proposal_error:
        validator.validate_effects(state, proposal)
    assert proposal_error.value.code == "world_fact_mutation"

    route = PACKAGE.storylet_routes.storylets[0]
    state.active_event_ids.add(route.id)
    realization = route.realizations[0]
    event = StoryEventProposal(event_id=route.id, realization_id=realization.id, operations=(operation,))
    event_proposal = ResolvedTurnProposal(
        segments=(NarrationSegment(kind="narration", text="No change."),),
        events=(event,),
    )
    with pytest.raises(ProposalValidationError, match="world facts") as event_error:
        validator.validate_effects(state, event_proposal)
    assert event_error.value.code == "world_fact_mutation"


@pytest.mark.component
def test_loader_reads_on_assert_effects_and_rejects_bad_world_effects(tmp_path) -> None:
    expected = load_compiled_copy(compiled_story_copy(tmp_path / "expected"))
    root = compiled_story_copy(tmp_path)
    fact_id = "facility_proof"
    effect = [{"move": "key_evidence", "parent": "los_angeles_park"}]
    patch_source(root, "source/scenes/1C.yaml", f"facts.{fact_id}.on_assert", effect)
    package = load_compiled_copy(root)
    assert package.world.facts == expected.world.facts
    assert all(isinstance(fact, str) for fact in package.world.facts)
    assert package.world.fact_effects[fact_id][0].move == "key_evidence"

    unknown_root = compiled_story_copy(tmp_path / "unknown")
    patch_source(
        unknown_root,
        "source/scenes/1C.yaml",
        f"facts.{fact_id}.on_assert",
        [{"move": "not_an_entity", "parent": "los_angeles_park"}],
    )
    unknown_package = load_compiled_copy(unknown_root)
    unknown_state = RuntimeState.bootstrap(unknown_package)
    unknown_state.facts.assert_fact(asserted(fact_id))
    refusals = apply_world_effects(unknown_package, unknown_state.facts)
    assert len(refusals) == 1
    assert refusals[0].reason == "unknown entity"
    assert refusals[0].effect["move"] == "not_an_entity"

    for index, bad_effect in enumerate(
        ({"teleport": "key_evidence"}, {"move": "key_evidence"}, {"reveal": "key_evidence", "under": True})
    ):
        bad_root = compiled_story_copy(tmp_path / f"bad-{index}")
        patch_source(bad_root, "source/scenes/1C.yaml", f"facts.{fact_id}.on_assert", [bad_effect])
        with pytest.raises(SourceError):
            load_compiled_copy(bad_root)


@pytest.mark.component
def test_shipped_package_declares_expected_world_effects() -> None:
    assert set(PACKAGE.world.fact_effects) == {
        "theorist_name_kept",
        "detention_lockdown_spreading",
        "friend_tea_cooled",
        "behavioral_experiments_known",
        "key_evidence_recovered",
        "bench_clues_recovered",
        "theorist_identified",
        "facility_perimeter_reached",
        "relay_open",
        "executive_office_reached",
        "military_override_codes_available",
        "authorization_kept_3a",
        "case_taken",
        "route_plan_ready",
        "case_handed_over",
        "case_swapped",
        "case_recovered",
        "case_secured",
        "executive_at_case_3c",
        "at_barrier_3c",
        "theorist_name_erased",
        "possible_friend_reached",
        "patrol_on_scene",
        "patrol_in_house",
        "patrol_departed",
        "dock_water_matched",
        "theorist_watches_door",
        "line_broadcast_heard",
        "badge_checks_read",
        "badge_taken",
        "badge_craft_noted",
        "alarm_log_read",
        "return_line_traced",
        "camera_on_theorist_seen",
        "corridor_watch_lifted",
        "held_carts_known",
        "walk_away_warned_2c",
        "wrist_tags_read",
        "radio_loop_known",
        "friend_private_proof",
        "checkpoint_opened",
        "lemon_cake_calendar_read",
        "card_fell_1a",
        "card_read_1a",
        "detention_uprising_started",
        "drawer_gap_pointed_out",
        "watch_with_friend",
        "captives_confirmed_alive",
        "crossing_heard",
        "transfer_window_missed",
        "gate_authorization_with_friend",
        "official_freed_3a",
    }
