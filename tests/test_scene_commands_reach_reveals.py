from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.candidate_matcher import _matches_all
from storygame.runtime.facts import Fact
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.scene_harness import authored_handoff, scene_engine
from tests.story_words import sw_frozen_data

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
CASES = sw_frozen_data(json.loads(Path("tests/fixtures/scene_commands.json").read_text()))


@pytest.mark.parametrize(
    "case",
    [pytest.param(case, id=f"{case['scene']}-{case['expected']}-{index}") for index, case in enumerate(CASES, 1)],
)
def test_scene_commands_reach_their_reveals(case):
    state, engine = scene_engine(
        PACKAGE,
        case["scene"],
        true_facts=tuple(case["true_facts"]),
        turn_index=case["turn_index"],
    )
    if case["expected"] == "k_sl_1c_h_r1":
        world = world_for(PACKAGE, state.facts)
        assert world.reveal("coded_clue").ok
        assert world.move("coded_clue", "player").ok
    if case["expected"] == "k_sl_2b_e_r1":
        state.active_event_ids.add("SL-2B-E")
        state.facts.assert_fact(Fact(predicate="audit_window_missed", subject="story", value="false"))
        projection = engine.projector.project(state, PLAYER_AUDIENCE, case["command"])
        matches = [
            candidate
            for candidate in projection.reveal_universe
            if _matches_all(candidate.action_evidence, case["command"])
        ]
        assert len(matches) == 1 and matches[0].id == case["expected"], case["command"]
    else:
        handoff = authored_handoff(engine, state, case["command"])
        assert handoff is not None and handoff.candidate.id == case["expected"], case["command"]
