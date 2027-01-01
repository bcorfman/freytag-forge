from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import ProposalValidationError
from storygame.runtime.world_model import apply_scene_placements, apply_world_effects
from storygame.story_package.loader import load_legacy_story_package, load_story_package
from storygame.story_package.models import KnowledgeDefinition
from storygame.story_source.compiler import SourceError
from tests.story_source.helpers import compiled_story_copy, load_compiled_copy, patch_source
from tests.story_words import sw

PACKAGE_ROOT = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(PACKAGE_ROOT)
LEGACY_PACKAGE = load_legacy_story_package(Path("tests/fixtures/parity/continuity-initiative/legacy"))


def _generic_item(*, voiceable: bool | None = None) -> KnowledgeDefinition:
    source = next(item for item in PACKAGE.knowledge.knowledge if item.id == "k_sl_1a_a_r1")
    data = source.model_dump(mode="json")
    data.update(
        {
            "id": "k_generic_claim",
            "statement": "The survey marker is established.",
            "aliases": ["survey marker established"],
            "entity_ids": [],
            "reach_entity_ids": [],
        }
    )
    if voiceable is not None:
        data["voiceable"] = voiceable
    return KnowledgeDefinition.model_validate(data)


def _generic_package(item: KnowledgeDefinition):
    catalog = PACKAGE.knowledge.model_copy(update={"knowledge": (item,)})
    indexes = PACKAGE.knowledge_indexes.model_copy(
        update={
            "by_id": {item.id: item},
            "scene_to_candidates": {"1A": (item.id,)},
        }
    )
    return PACKAGE.model_copy(update={"knowledge": catalog, "knowledge_indexes": indexes})


def _generic_state(item: KnowledgeDefinition) -> RuntimeState:
    state = RuntimeState.bootstrap(_generic_package(item))
    for effect in item.establishes:
        state.facts.assert_fact(Fact(predicate=effect.fact_id, subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject=item.id, value="true"))
    return state


def _real_recovery_state(*, witnessed: bool) -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    state.facts.assert_fact(Fact(predicate="patrol_in_house", subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="drawer_opened", subject="story", value="true"))
    if witnessed:
        state.facts.assert_fact(Fact(predicate="card_challenged", subject="story", value="true"))
        state.facts.assert_fact(Fact(predicate="player_marked_by_patrol", subject="story", value="true"))
        state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject="k_sl_1a_b_r0w", value="true"))
    apply_world_effects(PACKAGE, state.facts)
    return state


def _real_gap_and_patrol_state() -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    state.active_event_ids.update({"SL-1A-E", "SL-1A-F"})
    state.facts.assert_fact(Fact(predicate="drawer_gap_pointed_out", subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="drawer_gap_rechecked", subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="drawer_opened", subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="drawer_initials_found", subject="story", value="true"))
    state.fired_event_ids.add("SL-1A-F")
    state.facts.assert_fact(Fact(predicate="patrol_in_house", subject="story", value="true"))
    apply_world_effects(PACKAGE, state.facts)
    return state


def test_turn_prompt_omits_pressure_equal_to_the_objective() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    provider = CloudflareTurnProvider(worker_url="", token="", state=state)

    prompt = provider.assemble_turn_prompt("Look around.")["context"]
    user_prompt = provider._section_user_prompt(prompt)
    assert "What presses on" not in user_prompt
    assert sw("$friend.full") in user_prompt
    isolated_player = dict(prompt["knowledge_context"]["player"])
    isolated_player.update({"scene_frame": "", "committed_knowledge": [], "candidates": []})
    isolated_prompt = {
        "knowledge_context": {"player": isolated_player, "speakers": {}},
        "player_input": "Look around.",
    }
    assert sw("$friend.full") in provider._section_user_prompt(isolated_prompt)
    opening_context = dict(prompt)
    opening_context["scene_entry"] = provider._scene_entry()
    assert "What presses on" in provider._section_user_prompt(opening_context)

    scene = next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == "2A")
    state.current_scene_id = "2A"
    state.phase = scene.metadata.freytag_phase
    state._assert_scene_entry_fact("2A")
    apply_scene_placements(PACKAGE, state.facts, "2A")
    provider = CloudflareTurnProvider(worker_url="", token="", state=state)

    prompt = provider.assemble_turn_prompt("Look around.")["context"]
    user_prompt = provider._section_user_prompt(prompt)
    assert "What presses on" in user_prompt


def test_default_voiceable_claim_is_sayable_for_a_present_speaker() -> None:
    item = _generic_item()
    projection = KnowledgeProjector().project(_generic_state(item), "theorist", "Inspect the survey marker.")

    assert {claim.id for claim in projection.sayable_knowledge} == {item.id}


def test_non_voiceable_claim_is_committed_but_never_sayable_for_any_audience() -> None:
    item = _generic_item(voiceable=False)
    state = _generic_state(item)
    projector = KnowledgeProjector()

    for audience in ("player", "theorist", "another_npc"):
        projection = projector.project(state, audience, "Inspect the survey marker.")
        assert item.id in {claim.id for claim in projection.committed_knowledge}
        assert item.id not in {claim.id for claim in projection.sayable_knowledge}


def test_real_recovery_prompt_omits_non_voiceable_player_action_but_keeps_officer_line() -> None:
    state = _real_recovery_state(witnessed=True)
    provider = CloudflareTurnProvider(worker_url="", token="", state=state)

    prompt = provider.assemble_turn_prompt("Search the kitchen for signs of a struggle.")["context"]
    user_prompt = provider._section_user_prompt(prompt)

    assert sw("may say this aloud: $player.first finds $friend.first") not in user_prompt
    assert sw("may say this aloud: An officer saw $player.first take $friend.first's $key_evidence.noun") in user_prompt


def test_real_gap_prompt_omits_non_voiceable_player_actions_but_keeps_committed_knowledge() -> None:
    state = _real_gap_and_patrol_state()
    command = "Search the kitchen for signs of a struggle."
    provider = CloudflareTurnProvider(worker_url="", token="", state=state)

    prompt = provider.assemble_turn_prompt(command)["context"]
    user_prompt = provider._section_user_prompt(prompt)
    committed_ids = {
        item.id for item in KnowledgeProjector().project(state, PLAYER_AUDIENCE, command).committed_knowledge
    }

    assert sw("may say this aloud: $player.first looks over the drawer") not in user_prompt
    assert sw("may say this aloud: $player.first opens the drawer") not in user_prompt
    assert {"k_sl_1a_f_r1", "k_sl_1a_f_r2"} <= committed_ids


def test_real_turn_prompt_omits_rested_claim_after_the_opening() -> None:
    claim = next(item for item in PACKAGE.knowledge.knowledge if item.id == "k_scene_1a_entry")
    knowledge = PACKAGE.knowledge.model_copy(
        update={
            "knowledge": tuple(
                claim.model_copy(update={"shown_once": True}) if item.id == claim.id else item
                for item in PACKAGE.knowledge.knowledge
            )
        }
    )
    state = RuntimeState.bootstrap(PACKAGE.model_copy(update={"knowledge": knowledge}))
    state.turn_index = 1
    provider = CloudflareTurnProvider(worker_url="", token="", state=state)

    prompt = provider.assemble_turn_prompt("Inspect the room.")["context"]
    user_prompt = provider._section_user_prompt(prompt)

    assert claim.statement not in user_prompt


def test_real_turn_prompt_keeps_rested_claim_when_input_names_recall_entity() -> None:
    claim = next(item for item in PACKAGE.knowledge.knowledge if item.id == "k_scene_1a_entry")
    knowledge = PACKAGE.knowledge.model_copy(
        update={
            "knowledge": tuple(
                claim.model_copy(update={"shown_once": True, "recalled_by": ("lake_photograph",)})
                if item.id == claim.id
                else item
                for item in PACKAGE.knowledge.knowledge
            )
        }
    )
    state = RuntimeState.bootstrap(PACKAGE.model_copy(update={"knowledge": knowledge}))
    state.turn_index = 1
    provider = CloudflareTurnProvider(worker_url="", token="", state=state)

    prompt = provider.assemble_turn_prompt("Inspect the lake photograph.")["context"]
    user_prompt = provider._section_user_prompt(prompt)

    assert claim.statement in user_prompt


@pytest.mark.parametrize(
    ("knowledge_id", "witnessed", "expected_error"),
    [
        ("k_sl_1a_b_r0", False, True),
        ("k_sl_1a_b_r0w", True, False),
    ],
)
def test_dialogue_grounding_uses_voiceable_projection(knowledge_id: str, witnessed: bool, expected_error: bool) -> None:
    state = _real_recovery_state(witnessed=witnessed)
    statement = PACKAGE.knowledge_indexes.by_id[knowledge_id].statement
    payload = {
        "segments": [
            {
                "kind": "dialogue",
                "speaker_id": "officer",
                "text": statement,
                "grounding_ids": [knowledge_id],
            }
        ],
        "selected_knowledge_ids": [],
    }

    if expected_error:
        with pytest.raises(ProposalValidationError) as caught:
            RuntimeEngine(state, lambda _: payload).turn(sw("Ask the patrol officer about the $key_evidence.noun."))
        assert caught.value.code == "dialogue_grounding_not_sayable"
    else:
        state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject=knowledge_id, value="true"))
        result = RuntimeEngine(state, lambda _: payload).turn(
            sw("Ask the patrol officer about the $key_evidence.noun.")
        )
        assert result.segments[0].text == statement


@pytest.mark.parametrize("knowledge_id", ["k_sl_1a_f_r1", "k_sl_1a_f_r2"])
def test_dialogue_grounding_rejects_quoted_gap_statement(knowledge_id: str) -> None:
    state = _real_gap_and_patrol_state()
    statement = PACKAGE.knowledge_indexes.by_id[knowledge_id].statement
    payload = {
        "segments": [
            {
                "kind": "dialogue",
                "speaker_id": "officer",
                "text": statement,
                "grounding_ids": [knowledge_id],
            }
        ],
        "selected_knowledge_ids": [],
    }

    with pytest.raises(ProposalValidationError) as caught:
        RuntimeEngine(state, lambda _: payload).turn("Ask the patrol officer about the drawer.")

    assert caught.value.code == "dialogue_grounding_not_sayable"


def test_loader_rejects_non_boolean_voiceable(tmp_path: Path) -> None:
    destination = compiled_story_copy(tmp_path)
    patch_source(destination / "source", "scenes/1A.yaml", "reveals[sl_1a_e].variants.r1.voiceable", "false")

    with pytest.raises(SourceError) as caught:
        load_compiled_copy(destination)
    assert "voiceable" in str(caught.value)


def test_real_package_has_exactly_the_non_voiceable_knowledge_items() -> None:
    non_voiceable = {item.id for item in PACKAGE.knowledge.knowledge if item.voiceable is False}
    legacy_non_voiceable = {item.id for item in LEGACY_PACKAGE.knowledge.knowledge if item.voiceable is False}

    expected = {
        "k_sl_1a_j_r1",
        "k_sl_3a_r_r1",
        "k_sl_3a_t_r1",
        "k_sl_1a_j_r2",
        "k_sl_1a_j_r3",
        "k_sl_1a_n_r1",
        "k_sl_1a_m_r1",
        "k_sl_1a_b_r0",
        "k_sl_1a_f_r1",
        "k_sl_1a_f_r2",
        "k_sl_1a_f_r3",
        "k_sl_1a_k_r1",
        "k_sl_1a_o_r1",
        "k_sl_1b_d_r1",
        "k_sl_1b_e_r1",
        "k_sl_1b_j_r1",
        "k_sl_1b_a_r2",
        "k_sl_1b_f_r1",
        "k_sl_1b_g_r1",
        "k_sl_1b_h_r1",
        "k_sl_1b_d_r3",
        "k_sl_1b_k_r1",
        "k_sl_1c_a_r1",
        "k_sl_1c_b_r1",
        "k_sl_1c_b_r2",
        "k_sl_1c_c_reach_her",
        "k_sl_1c_h_r1",
        "k_sl_1c_i_r1",
        "k_sl_1c_e_r1",
        "k_sl_1c_f_r1",
        "k_sl_1c_g_r1",
        "k_sl_2a_e_r1",
        "k_sl_2a_f_r1",
        "k_sl_2a_g_r1",
        "k_sl_2a_h_r1",
        "k_sl_2b_e_r1",
        "k_sl_2c_f_r1",
        "k_sl_2c_g_r1",
        "k_sl_2c_j_r1",
        "k_sl_3a_h_r1",
        "k_sl_3a_m_r1",
        "k_sl_3a_m_r2",
        "k_sl_3a_p_r1",
        "k_sl_3a_n_r1",
        "k_sl_3a_o_r1",
        "k_sl_3a_o_r2",
    }
    assert non_voiceable == expected
    assert len(legacy_non_voiceable - non_voiceable) == 7
    assert non_voiceable - legacy_non_voiceable == {
        "k_sl_3a_r_r1",
        "k_sl_3a_t_r1",
        "k_sl_1a_n_r1",
        "k_sl_1a_o_r1",
        "k_sl_1b_j_r1",
        "k_sl_1a_m_r1",
        "k_sl_1c_c_reach_her",
        "k_sl_1c_h_r1",
        "k_sl_1c_i_r1",
        "k_sl_2c_j_r1",
        "k_sl_3a_m_r1",
        "k_sl_3a_m_r2",
        "k_sl_3a_p_r1",
        "k_sl_3a_n_r1",
        "k_sl_3a_o_r1",
        "k_sl_3a_o_r2",
        "k_sl_1b_d_r3",
        "k_sl_1b_k_r1",
    }


def test_default_serialization_omits_voiceable_but_false_round_trips() -> None:
    default_item = _generic_item()
    non_voiceable = _generic_item(voiceable=False)

    assert "voiceable" not in default_item.model_dump(mode="json")
    assert non_voiceable.model_dump(mode="json")["voiceable"] is False
