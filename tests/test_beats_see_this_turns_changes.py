"""A timed line is chosen after the turn's changes, not before them.

Run 2 of the whole game: the same turn that scraped the plate printed "he has not moved his thumbnail from the plate",
the same turn that earned clean corridor access printed "the supervisor's patience ends", and the same turn that
left the old 1A patrol line ("coming back to the house") for a later change: it fires before the scene move.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.story_package.loader import load_story_package
from storygame.story_source.yamlio import load_document
from tests.scene_harness import scene_engine
from tests.story_words import sw
from tests.test_draft_turn import reply

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
SCENES = Path("data/stories/continuity-initiative/source/scenes")
REVIEW_OK = {"answers_command": "yes", "changes_match": "yes", "discovery_met": "yes", "conflicts": []}
IDLE = reply(sw("$player.first looks around."), attempt={"about": [], "relocates": []})


def _has(state, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


def _beat(scene: str, beat_id: str) -> dict:
    beats = load_document(SCENES / f"{scene}.yaml")["beats"]
    return next(beat for beat in beats if beat["id"] == beat_id)


def test_the_scrape_turn_does_not_say_he_is_still_waiting() -> None:
    state, engine = scene_engine(
        PACKAGE, "2B", true_facts=("case_taken", "archive_crisis_understood", "secret_system_evidence"), turn_index=4
    )
    for _ in range(2):
        engine._activate_pacing()
    scrape = reply(sw("$player.first lets him scrape it off."), attempt={"about": [], "relocates": []}, discovery="o2")
    result = run_draft_line(
        state,
        "Let him scrape it off.",
        FakeModel([{"kind": "draft", "piece": 1, "reply": scrape}, {"kind": "review", "piece": 1, "reply": REVIEW_OK}]),
        earlier=[],
        line_index=1,
    )
    assert _has(state, "theorist_name_erased")
    assert "has not moved his thumbnail" not in result.published
    assert "still waiting for her answer" not in result.published


def test_the_turn_that_earns_corridor_access_does_not_say_the_supervisor_lost_patience() -> None:
    state, engine = scene_engine(PACKAGE, "2A", true_facts=("manifold_fault_found",), turn_index=4)
    for _ in range(2):
        engine._activate_pacing()
    diagnosis = reply(
        sw("$player.first names the failing return line."), attempt={"about": [], "relocates": []}, discovery="o1"
    )
    result = run_draft_line(
        state,
        "Diagnose the failing return line.",
        FakeModel(
            [{"kind": "draft", "piece": 1, "reply": diagnosis}, {"kind": "review", "piece": 1, "reply": REVIEW_OK}]
        ),
        earlier=[],
        line_index=1,
    )
    assert _has(state, "restricted_corridor_access")
    assert "patience ends" not in result.published
    assert "escorts" not in result.published


def test_a_turn_with_no_change_still_fires_the_timed_lines() -> None:
    state, engine = scene_engine(PACKAGE, "2A", true_facts=(), turn_index=4)
    engine._activate_pacing()
    result = run_draft_line(
        state, "Wait.", FakeModel([{"kind": "draft", "piece": 1, "reply": IDLE}] * 3), earlier=[], line_index=1
    )
    assert "patience ends" in result.published
    assert _has(state, "inspection_window_missed")


@pytest.mark.parametrize(
    "scene, beat_id",
    [("2A", "inspection_window_2a"), ("2B", "audit_window_2b"), ("2B", "audit_nudge_2b")],
)
def test_state_dependent_timed_lines_are_chosen_after_the_turn(scene: str, beat_id: str) -> None:
    assert _beat(scene, beat_id).get("trailing") is True
