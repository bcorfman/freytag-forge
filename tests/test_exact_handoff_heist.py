"""The 2B heist moves and the 3B relief valves are delivered by exact handoff, not left to the model's choice.

A staging replay showed the model often refused or rejected these moves even though the command matched.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.candidate_matcher import uniquely_matched_authored_handoff
from storygame.runtime.engine import PLAYER_AUDIENCE
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))

EXACT_CLAIMS = ("k_sl_2b_a_r1", "k_sl_2b_a_r2", "k_sl_3b_a_r1")


def _whole_command_match(scene_id: str, command: str) -> str | None:
    state, engine = scene_engine(PACKAGE, scene_id)
    engine._activate_pacing()  # noqa: SLF001 - project the offered candidates the way a turn does.
    candidates = engine.projector.project(state, PLAYER_AUDIENCE, command).candidates
    exact_ids = frozenset(
        candidate.id for candidate in candidates if PACKAGE.knowledge_indexes.by_id[candidate.id].draft_exact_handoff
    )
    handoff = uniquely_matched_authored_handoff(command, candidates, whole_command_ids=exact_ids)
    return handoff.candidate.id if handoff and handoff.candidate.id in exact_ids else None


@pytest.mark.parametrize("claim_id", EXACT_CLAIMS)
def test_the_heist_and_valve_claims_opt_in_to_exact_handoff(claim_id: str) -> None:
    claim = PACKAGE.knowledge_indexes.by_id[claim_id]
    assert claim.draft_exact_handoff is True
    assert claim.delivery_text
    assert claim.earn_when


@pytest.mark.parametrize(
    "scene_id, command, expected",
    [
        ("2B", "Distract the clerk.", "k_sl_2b_a_r1"),
        ("2B", "Use the clerk's radio.", "k_sl_2b_a_r1"),
        ("2B", "Press the clerk's radio.", "k_sl_2b_a_r1"),
        ("2B", "Trigger the night clerk's radio.", "k_sl_2b_a_r1"),
        ("2B", "Shove the binder cart.", "k_sl_2b_a_r2"),
        ("2B", "Tip over the binder cart.", "k_sl_2b_a_r2"),
        ("2B", "Shove the cart of binders.", "k_sl_2b_a_r2"),
        ("2B", "Tip the cart of binders.", "k_sl_2b_a_r2"),
        ("2B", "Knock over the cart of binders.", "k_sl_2b_a_r2"),
        ("2B", "Jostle the binder cart.", "k_sl_2b_a_r2"),
        ("2B", "Scatter the binders.", "k_sl_2b_a_r2"),
        ("3B", "Open the relief valves.", "k_sl_3b_a_r1"),
        ("3B", "Turn the relief valves.", "k_sl_3b_a_r1"),
        ("3B", "Open the valves.", "k_sl_3b_a_r1"),
    ],
)
def test_the_staging_replay_commands_hand_off_exactly(scene_id: str, command: str, expected: str) -> None:
    assert _whole_command_match(scene_id, command) == expected


@pytest.mark.parametrize(
    "scene_id, command",
    [
        ("2B", "Inspect the binder cart."),
        ("2B", "Ask the clerk about the radio."),
        ("3B", "Inspect the relief valves."),
    ],
)
def test_looking_at_these_things_is_not_a_heist_move(scene_id: str, command: str) -> None:
    assert _whole_command_match(scene_id, command) is None
