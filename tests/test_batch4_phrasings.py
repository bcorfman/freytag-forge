"""Blind-17 fixes: the waiting man in 1B, the officer at the door in 1A, and $friend.first's photograph by one name."""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.candidate_matcher import uniquely_matched_authored_handoff
from storygame.runtime.draft_request import offered_opportunities
from storygame.runtime.facts import Fact
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.story_package.loader import load_story_package
from tests.scene_harness import authored_handoff, scene_engine
from tests.story_words import sw

STORY = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(STORY)


def _handoff(scene: str, command: str, turn_index: int, *facts: str):
    state, engine = scene_engine(PACKAGE, scene, turn_index=turn_index)
    for predicate in facts:
        state.facts.assert_fact(Fact(predicate=predicate, subject="story", value="true"))
    return authored_handoff(engine, state, command)


@pytest.mark.parametrize(
    "command",
    [
        "Question the waiting man.",
        "Show my memory card to the waiting man.",
        "Follow the waiting man.",
        "Ask the waiting man what he wants.",
        "Talk to the waiting man.",
    ],
)
def test_the_waiting_man_answers_with_a_glance_at_the_bench_not_model_filler(command: str) -> None:
    handoff = _handoff("1B", command, 3)
    assert handoff is not None, command
    assert "bench" in handoff.delivery_text


def test_asking_the_waiting_man_about_friend_still_gets_the_full_answer() -> None:
    handoff = _handoff("1B", sw("Ask the waiting man about $friend.first."), 3)
    assert handoff is not None and handoff.candidate.id == "k_sl_1b_b_r2"


@pytest.mark.parametrize(
    "command",
    [
        "Answer the federal officer.",
        "Meet the officer.",
        "Answer the front door.",
        "Open the front door for the officer.",
    ],
)
def test_answering_the_officer_before_he_is_in_the_house_gets_the_door_not_a_denial(command: str) -> None:
    handoff = _handoff("1A", command, 6, "patrol_on_scene")
    assert handoff is not None, command
    assert "denial" not in handoff.delivery_text.lower()
    assert "no federal officer" not in handoff.delivery_text.lower()
    assert "door" in handoff.delivery_text


def test_the_photograph_goes_by_one_name_everywhere() -> None:
    names = {item.name for item in PACKAGE.world.items if "photograph" in item.name.casefold()}
    assert sw("$friend.first's photograph") in names
    assert not any("unknown person" in name for name in names)


@pytest.mark.parametrize(
    ("command", "claim"),
    [
        ("Inspect the bench.", "k_sl_1b_e_r1"),
        ("Question the waiting man.", "k_sl_1b_j_r1"),
        ("Show my memory card to the waiting man.", "k_sl_1b_j_r1"),
    ],
)
def test_the_bench_and_waiting_man_lines_are_delivered_by_the_draft_not_left_to_the_model(
    command: str, claim: str
) -> None:
    state, engine = scene_engine(PACKAGE, "1B", turn_index=4)
    engine._activate_pacing(realize_complications=True, defer_guarded_events=True, hold_text_beats=True)
    projection = engine.projector.project(state, PLAYER_AUDIENCE, "")
    handles = offered_opportunities(projection)
    offered = tuple(item for item in projection.reveal_universe if item.id in handles.values())
    exact_ids = frozenset(
        item.id for item in offered if state.package.knowledge_indexes.by_id[item.id].draft_exact_handoff
    )
    handoff = uniquely_matched_authored_handoff(command, offered, whole_command_ids=exact_ids)
    assert handoff is not None and handoff.candidate.id == claim
    assert claim in exact_ids
