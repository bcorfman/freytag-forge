from __future__ import annotations

from pathlib import Path

from storygame.runtime.candidate_matcher import _matches_all
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from storygame.story_source.lookup import story_text
from tests.story_words import sw

PACKAGE_ROOT = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(PACKAGE_ROOT)


def _knowledge():
    return PACKAGE.knowledge_indexes.by_id


def _scene_1c_state() -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = "1C"
    state.phase = next(scene.metadata.freytag_phase for scene in PACKAGE.scenes if scene.metadata.scene_id == "1C")
    state._assert_scene_entry_fact("1C")
    state.facts.assert_fact(Fact(predicate="facility_proof", subject="story", value="true"))
    return state


def test_1c_a_deliveries_have_the_reading_pointer() -> None:
    knowledge = _knowledge()
    assert knowledge["k_sl_1c_a_r1"].delivery_text
    assert "k_sl_1c_a_r2" not in knowledge


def test_1c_reading_pointer_matches_real_matcher() -> None:
    knowledge = _knowledge()
    ids = (
        "k_sl_1c_a_r1",
        "k_sl_1c_b_r1",
        "k_sl_1c_b_r2",
        "k_sl_1c_c_reach_her",
        "k_sl_1c_c_secure_route",
        "k_sl_1c_h_r1",
    )
    candidates = {item_id: knowledge[item_id].action_evidence for item_id in ids}
    cases = {
        "k_sl_1c_b_r1": (
            "Study the prisoners at the dock ramp.",
            "Inspect the dock ramp and look for a way down into the service level.",
        ),
        "k_sl_1c_b_r1,k_sl_1c_b_r2": (sw("Watch $friend.first on the ramp."),),
        "k_sl_1c_c_reach_her": ("Give the hooded woman my watch.",),
        "k_sl_1c_c_secure_route": (
            sw("Ask $theorist.first about the transfer route."),
            sw("Use the $route_clue.noun on the service entrance."),
        ),
        "k_sl_1c_h_r1": ("Compare the blanket number with my sequence.",),
        "": (
            "Examine the locked stairs and the surrounding service level for a way to unlock or bypass them.",
            "Climb down the ramp to the service level.",
            "Find an entrance to the service level.",
            "Enter the biohazard containment zone.",
            "Inspect the uniforms.",
            "Read my notes about the missing people.",
            "Check the notes on my phone.",
            "Read the transfer records.",
        ),
    }
    for expected, commands in cases.items():
        expected_ids = set(expected.split(",")) if expected else set()
        for command in commands:
            actual = {item_id for item_id, evidence in candidates.items() if _matches_all(evidence, command)}
            assert actual == expected_ids, (command, actual)


def test_1c_b_r1_first_two_evidence_groups_are_unchanged() -> None:
    knowledge = _knowledge()
    assert knowledge["k_sl_1c_b_r1"].action_evidence == (
        ("study", "watch", "observe", "look at", "inspect", "examine"),
        (
            "prisoners",
            "captives",
            "van",
            "ramp",
            "dock ramp",
            "blankets",
            "guards",
        ),
    )


def test_1c_a_delivery_is_accepted_after_facility_proof() -> None:
    text = story_text("claim:k_sl_1c_a_r1.text", package=PACKAGE)
    state = _scene_1c_state()
    result = RuntimeEngine(state, lambda _input: {"segments": [{"kind": "narration", "text": text}]}).turn(
        "Inspect the loading docks for signs of activity."
    )
    assert text in result.narration
    assert state.facts.matching("facility_proof", subject="story")
    assert not state.facts.matching("captives_confirmed_alive", subject="story")
