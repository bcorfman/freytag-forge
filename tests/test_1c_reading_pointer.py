from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.candidate_matcher import _matches_all
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import apply_scene_placements, apply_world_effects, world_for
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
        # A and B share these words on purpose: A is only open before the van, B only once A has fired.
        "k_sl_1c_a_r1,k_sl_1c_b_r1": (
            "Study the prisoners at the dock ramp.",
            "Inspect the dock ramp and look for a way down into the service level.",
        ),
        "k_sl_1c_a_r1,k_sl_1c_b_r1,k_sl_1c_b_r2": (sw("Watch $friend.first on the ramp."),),
        "k_sl_1c_c_reach_her": ("Give the hooded woman my watch.",),
        "k_sl_1c_c_secure_route": (
            sw("Ask $theorist.first about the transfer route."),
            sw("Follow $theorist.first through the service entrance."),
            sw("Use the $route_clue.noun on the service entrance."),
        ),
        "k_sl_1c_h_r1": (
            "Compare the blanket number with my sequence.",
            "Look at the number sequence.",
        ),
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


@pytest.mark.parametrize("choose_watch", [True, False], ids=["watch", "service-entrance"])
def test_crossing_signal_shows_the_clue_before_either_choice(choose_watch: bool) -> None:
    state = _scene_1c_state()
    state.facts.assert_fact(Fact(predicate="bench_clues_recovered", subject="story", value="true"))
    apply_scene_placements(PACKAGE, state.facts, "1C")
    assert not apply_world_effects(PACKAGE, state.facts)

    def play(command: str, prose: str, claim_id: str | None = None) -> str:
        calls = [
            {
                "kind": "draft",
                "piece": 1,
                "reply": {
                    "prose": sw(prose),
                    "attempt": {"about": [], "relocates": []},
                    "clarify": [],
                    "additions": [],
                    "changes": [],
                    "commitments": [],
                    "discovery": f"o:{claim_id}" if claim_id else None,
                },
            },
        ]
        if claim_id:
            calls.append(
                {
                    "kind": "review",
                    "piece": 1,
                    "reply": {
                        "answers_command": "yes",
                        "changes_match": "yes",
                        "discovery_met": "yes",
                        "conflicts": [],
                    },
                }
            )
        return run_draft_line(state, command, FakeModel(calls)).published

    play("Inspect the tire tracks.", "$player.first studies the tire tracks.")
    arrival = play("Look at the van.", "$player.first looks toward the van.")
    assert "118-06" in arrival
    assert "C-118-06" not in arrival
    assert "C-118-07" not in arrival

    signal = play("Read the transit token.", "$player.first turns the token over.")
    assert "C-118-07" not in signal
    assert "Here's a long shot" in signal
    assert "that door is looking better every minute" in signal
    assert not state.facts.matching("friend_reached", subject="story")

    if choose_watch:
        result = play("Give the hooded woman my watch.", "$player.first reaches out.", "k_sl_1c_c_reach_her")
        assert "birthday watch, engraved on the back" in result
        assert state.facts.matching("possible_friend_reached", subject="story")
        assert world_for(PACKAGE, state.facts).holder("player_watch") == "hooded_woman"
        assert not state.facts.matching("service_level_access_known", subject="story")
    else:
        result = play(
            sw("Follow $theorist.first through the service entrance."),
            "$player.first follows $theorist.first.",
            "k_sl_1c_c_secure_route",
        )
        assert "We know the way now" in result
        assert state.facts.matching("service_level_access_known", subject="story")
        assert not state.facts.matching("possible_friend_reached", subject="story")
