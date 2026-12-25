"""Idle lines for 3C (two radio calls), 1A (the cooled tea), and guards that keep 3A idle lines from contradicting play.

Owner: no empty clock. Narrowed to the stretches where time runs and nothing happens: 3C turns 11 to 13, 1A turn 3.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_request import blocked_terms_for_scene
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.test_draft_turn import reply

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
IDLE_PROSE = "Kristin waits."
IDLE = reply(IDLE_PROSE, attempt={"about": [], "relocates": []})
FLOOD = "flood_rising_reported_3c"
CHOICE = "friend_calls_the_choice_3c"


def _idle(scene: str, true_facts=(), turn_index: int = 0, limit: int = 20):
    state, engine = scene_engine(PACKAGE, scene, true_facts=true_facts, turn_index=turn_index)
    engine._activate_pacing()
    seen = set(state.fired_event_ids)
    rows = []
    for _ in range(limit):
        if state.current_scene_id != scene or state.story_complete:
            break
        result = run_draft_line(
            state, "Wait.", FakeModel([{"kind": "draft", "piece": 1, "reply": IDLE}] * 3), earlier=[]
        )
        new = sorted(state.fired_event_ids - seen)
        seen |= set(new)
        rows.append((state.turn_index, new, result.published.replace(IDLE_PROSE, "", 1).strip()))
    return state, rows


def _line(rows, turn: int) -> str:
    return next((text for t, _, text in rows if t == turn), "")


@pytest.mark.parametrize("facts", [("broadcast_started",), ("broadcast_started", "blocks_sealed_late")])
def test_3c_radio_calls_fill_turns_11_and_13_and_leave_12_quiet(facts) -> None:
    _, rows = _idle("3C", facts)
    fired = {turn: events for turn, events, _ in rows}
    assert FLOOD in fired.get(11, [])
    assert CHOICE in fired.get(13, [])
    assert "water is rising in the maintenance tunnel" in _line(rows, 11)
    assert "the surge decides for us" in _line(rows, 13)
    assert not _line(rows, 12)
    assert "The surge is on them." in _line(rows, 14)


def test_3c_radio_calls_do_not_fire_once_the_pumps_are_powered() -> None:
    state, engine = scene_engine(PACKAGE, "3C", true_facts=("broadcast_started", "pumps_call_given_3c"), turn_index=8)
    engine._activate_pacing()
    state.facts.assert_fact(Fact(predicate="evacuation_complete", subject="story", value="true"))
    seen = set(state.fired_event_ids)
    for _ in range(6):
        if state.current_scene_id != "3C" or state.story_complete:
            break
        run_draft_line(state, "Wait.", FakeModel([{"kind": "draft", "piece": 1, "reply": IDLE}] * 3), earlier=[])
    assert not {FLOOD, CHOICE} & (set(state.fired_event_ids) - seen)


def test_3c_radio_wording_stays_plain_and_grounded() -> None:
    blocked = blocked_terms_for_scene(PACKAGE, "3C")
    events = [event for event in PACKAGE.pacing.events if event.id in {FLOOD, CHOICE}]
    assert len(events) == 2
    for event in events:
        for realization in event.realizations:
            text = realization.text.lower()
            assert not any(term.lower() in text for term in blocked), realization.text
            assert not any(word in text for word in ("emergency speakers", "stolen", "knees", "drown", "counting"))


def test_1a_tea_line_prints_at_turn_3_in_the_kitchen_and_the_patrol_still_comes_at_6() -> None:
    state, rows = _idle("1A", turn_index=0, limit=7)
    assert "steam has stopped rising" in _line(rows, 3)
    assert any("patrol_arrives_1a" in events for turn, events, _ in rows if turn == 6)


def test_1a_tea_line_waits_until_the_player_is_back_in_the_kitchen() -> None:
    state, engine = scene_engine(PACKAGE, "1A", turn_index=0)
    engine._activate_pacing()
    assert world_for(PACKAGE, state.facts).move("player", "outside_house").ok
    texts = []
    for _ in range(3):
        result = run_draft_line(
            state, "Wait.", FakeModel([{"kind": "draft", "piece": 1, "reply": IDLE}] * 3), earlier=[]
        )
        texts.append(result.published)
    assert not any("steam has stopped rising" in text for text in texts)
    assert world_for(PACKAGE, state.facts).move("player", "kitchen").ok
    result = run_draft_line(state, "Wait.", FakeModel([{"kind": "draft", "piece": 1, "reply": IDLE}] * 3), earlier=[])
    assert "steam has stopped rising" in result.published


def test_3a_runner_report_fires_after_michelle_is_reached_before_the_count() -> None:
    state, engine = scene_engine(
        PACKAGE, "3A", true_facts=("friend_reached", "behavioral_experiments_known"), turn_index=2
    )
    engine._activate_pacing()
    seen = set(state.fired_event_ids)
    for _ in range(4):
        run_draft_line(state, "Wait.", FakeModel([{"kind": "draft", "piece": 1, "reply": IDLE}] * 3), earlier=[])
    assert "runner_report_3a" in set(state.fired_event_ids) - seen


def test_3a_removed_tag_hidden_beat_is_absent_after_the_tags_are_read() -> None:
    state, engine = scene_engine(PACKAGE, "3A", true_facts=("wrist_tags_read",), turn_index=0)
    engine._activate_pacing()
    seen = set(state.fired_event_ids)
    for _ in range(3):
        run_draft_line(state, "Wait.", FakeModel([{"kind": "draft", "piece": 1, "reply": IDLE}] * 3), earlier=[])
    assert "tag_hidden_3a" not in set(state.fired_event_ids) - seen
