from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.candidate_matcher import uniquely_matched_authored_handoff
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.item_facts import ItemFactsProvider
from storygame.runtime.knowledge import _input_referenced_entity_ids
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import ProposalValidationError
from storygame.runtime.world_model import apply_scene_placements, world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
SENTENCES = (
    sw("$player.first opens the $evidence_case.noun in the command corridor."),
    sw("$player.first studies the $evidence_case.noun beside the carts."),
    sw("$player.first carries the steel $evidence_case.noun through the corridor."),
    sw("$player.first checks the sealed case."),
)
BASE_VERDICTS = {
    "1A": (
        ("reject", "narration_known_term_leak"),
        ("reject", "narration_known_term_leak"),
        ("accept", ""),
        ("accept", ""),
    ),
    "1B": (
        ("reject", "narration_known_term_leak"),
        ("reject", "narration_known_term_leak"),
        ("accept", ""),
        ("accept", ""),
    ),
    "1C": (
        ("reject", "narration_known_term_leak"),
        ("reject", "narration_known_term_leak"),
        ("accept", ""),
        ("accept", ""),
    ),
    "2A": (
        ("reject", "narration_known_term_leak"),
        ("reject", "narration_known_term_leak"),
        ("accept", ""),
        ("accept", ""),
    ),
    "2B": (
        ("accept", ""),
        ("reject", "narration_known_term_leak"),
        ("accept", ""),
        ("accept", ""),
    ),
    "2C": (
        ("reject", "narration_known_term_leak"),
        ("reject", "narration_known_term_leak"),
        ("accept", ""),
        ("accept", ""),
    ),
    "3A": (
        ("reject", "narration_known_term_leak"),
        ("reject", "narration_known_term_leak"),
        ("accept", ""),
        ("accept", ""),
    ),
    "3B": (
        ("reject", "narration_known_term_leak"),
        ("reject", "narration_known_term_leak"),
        ("accept", ""),
        ("accept", ""),
    ),
    "3C": (
        ("reject", "narration_known_term_leak"),
        ("reject", "narration_known_term_leak"),
        ("accept", ""),
        ("accept", ""),
    ),
}


def _state(scene_id: str, *, secret_system_evidence: bool = True) -> RuntimeState:
    scene = next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == scene_id)
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = scene_id
    state.phase = scene.metadata.freytag_phase
    state._assert_scene_entry_fact(scene_id)
    if secret_system_evidence:
        state.facts.assert_fact(Fact(predicate="secret_system_evidence", subject="story", value="true"))
    apply_scene_placements(PACKAGE, state.facts, scene_id)
    return state


def _verdict(scene_id: str, sentence: str) -> tuple[str, str]:
    state = _state(scene_id)

    def provider(_player_input: str) -> dict[str, object]:
        return {"segments": [{"kind": "narration", "text": sentence}]}

    try:
        RuntimeEngine(state, provider).turn("Look around.")
    except ProposalValidationError as error:
        return "reject", error.code or type(error).__name__
    return "accept", ""


def _resolver(scene_id: str) -> ItemFactsProvider:
    state = _state(scene_id)
    return ItemFactsProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=state,
        item_facts={},
        mode="single_call",
        seed_from_package=True,
    )


def test_evidence_case_is_placed_under_kristin_in_2c() -> None:
    assert world_for(PACKAGE, _state("2C").facts).parent("evidence_case") == "player"


def test_scoped_aliases_resolve_when_the_case_is_placed() -> None:
    placed = _resolver("2C")
    absent = _resolver("1A")
    assert placed._resolve_name(placed._world(), "case") == "evidence_case"
    assert placed._resolve_name(placed._world(), "sealed case") == "evidence_case"
    assert absent._resolve_name(absent._world(), "case") is None
    assert absent._resolve_name(absent._world(), "sealed case") is None


def test_recall_references_evidence_case_only_when_placed() -> None:
    def referenced(scene_id: str) -> frozenset[str]:
        state = _state(scene_id)
        return _input_referenced_entity_ids(
            PACKAGE.world,
            "Check my case.",
            scope_world=world_for(PACKAGE, state.facts),
            scene=next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == scene_id),
            protagonist_id=PACKAGE.world.protagonist_id,
        )

    assert "evidence_case" in referenced("2C")
    assert "evidence_case" not in referenced("1A")


@pytest.mark.parametrize(
    ("scene_id", "text", "expected"),
    [
        ("1A", sw("The $secret_system system is active."), "protected_narration_leak"),
        ("1A", sw("$executive.first is in the room."), "narration_known_term_leak"),
    ],
)
def test_early_secret_terms_remain_rejected(scene_id: str, text: str, expected: str) -> None:
    state = _state(scene_id, secret_system_evidence=False)
    with pytest.raises(ProposalValidationError) as caught:
        RuntimeEngine(
            state,
            lambda _input: {"segments": [{"kind": "narration", "text": text}]},
        ).turn("Look around.")
    assert caught.value.code == expected


@pytest.mark.parametrize(
    ("player_input", "expected_id"),
    [
        ("Keep the data case and refuse.", "k_sl_2c_d_r3"),
        ("Hand the case to the executive.", "k_sl_2c_d_r4"),
        ("Swap the case for the empty twin.", "k_sl_2c_d_r5"),
    ],
)
def test_2c_case_commands_match_only_the_case_choice(player_input: str, expected_id: str) -> None:
    candidates = tuple(
        item for item in PACKAGE.knowledge.knowledge if "2C" in item.available_in_scenes and item.action_evidence
    )
    result = uniquely_matched_authored_handoff(player_input, candidates)
    assert result is not None
    assert result.candidate.id == expected_id
