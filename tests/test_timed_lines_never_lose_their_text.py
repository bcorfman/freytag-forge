"""Two timed lines due on the same turn print on consecutive turns; neither fires silently.

Run 3 of the whole game: at 3A turn 10 `override_deadline_3a` fired but "The emergency-gate authorization will expire
soon." never printed, because another line already held the turn's single text slot. A timed line with text that cannot
be shown now waits for the next turn instead of firing without it.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.story_package.loader import load_story_package
from storygame.story_source.lookup import story_text
from tests.scene_harness import scene_engine
from tests.story_words import sw
from tests.test_draft_turn import reply

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
IDLE = reply("Kristin waits.", attempt={"about": [], "relocates": []})

# (scene, facts, turn, the two beats that are due together)
PAIRS = [
    ("3B", ("executive_office_reached", "relay_open"), 6, ("records_chime_3b", "relay_aftermath_radio_3b")),
    ("2B", ("case_taken", "loop_voice_heard", "tech_left_in_open"), 1, ("loop_voice_signed_2b", "tech_found_open_2b")),
]


def _fire_earlier_beats(state, scene, before_turn):
    """Real play has long fired every line scheduled before this point, so start without that backlog."""
    state.fired_event_ids |= {
        event.id for event in PACKAGE.pacing.events if event.scene_id == scene and event.at_turn < before_turn
    }


def _idle_turn(state):
    return run_draft_line(
        state, "Wait.", FakeModel([{"kind": "draft", "piece": 1, "reply": IDLE}] * 3), earlier=[], line_index=1
    ).published


@pytest.mark.parametrize(("scene", "facts", "turn", "pair"), PAIRS)
def test_two_timed_lines_due_together_print_on_consecutive_turns(scene, facts, turn, pair) -> None:
    state, _engine = scene_engine(PACKAGE, scene, true_facts=facts, turn_index=turn)
    if scene == "3B":
        _fire_earlier_beats(state, "3B", 6)
    before = set(state.fired_event_ids)
    first = _idle_turn(state)
    fired_first = [event_id for event_id in pair if event_id in state.fired_event_ids - before]
    assert len(fired_first) == 1, f"both fired on one turn: {fired_first}"
    second = _idle_turn(state)
    assert all(event_id in state.fired_event_ids for event_id in pair)
    texts = [sw(story_text(f"beat:{event_id}.say[0].text", package=PACKAGE)) for event_id in pair]
    for text in texts:
        assert text in first + " " + second, text


def test_a_timed_line_with_no_text_still_fires_beside_a_line_with_text() -> None:
    """Effect-only beats have no text to lose, so they never wait."""
    state, _engine = scene_engine(PACKAGE, "3A", true_facts=("friend_reached",), turn_index=9)
    _idle_turn(state)
    assert "detention_lockdown_3a" in state.fired_event_ids or "friend_sees_player_3a" in state.fired_event_ids


def _events_with_text() -> set[str]:
    return {event.id for event in PACKAGE.pacing.events if any(item.text for item in event.realizations)}


def _idle_run(scene, facts, turn, turns):
    """Run idle turns and return (per-turn newly fired lines with text, per-turn published text, state)."""
    state, _engine = scene_engine(PACKAGE, scene, true_facts=facts, turn_index=turn)
    with_text = _events_with_text()
    fired, published = [], []
    for _ in range(turns):
        before = set(state.fired_event_ids)
        scene_before = state.current_scene_id
        published.append(_idle_turn(state))
        fired.append(sorted((state.fired_event_ids - before) & with_text))
        if state.current_scene_id != scene_before:
            break
    return fired, published, state


def test_3c_pumps_call_is_not_lost_beside_the_collapse() -> None:
    facts = ("broadcast_started", "truth_no_longer_containable", "executive_captured")
    fired, published, _state = _idle_run("3C", facts, 5, 6)
    assert all(len(turn) <= 1 for turn in fired), fired
    pumps = next(event for event in PACKAGE.pacing.events if event.id == "pumps_call_3c")
    texts = {sw(item.text) for item in pumps.realizations}
    assert any(text in turn_text for text in texts for turn_text in published)


def test_3a_idle_player_still_leaves_3a_in_time_with_one_line_per_turn() -> None:
    fired, _published, state = _idle_run("3A", ("friend_reached", "uprising_prepared"), 8, 10)
    assert all(len(turn) <= 1 for turn in fired), fired
    assert state.current_scene_id != "3A"
    assert state.turn_index <= 15


def test_3b_idle_player_still_leaves_3b_at_the_same_turn() -> None:
    facts = ("human_security_control", "executive_office_reached")
    _fired, _published, state = _idle_run("3B", facts, 3, 10)
    assert state.current_scene_id != "3B"
    assert state.turn_index <= 10


def test_a_bare_pacing_call_outside_a_turn_still_fires_a_due_line_with_text() -> None:
    state, engine = scene_engine(PACKAGE, "3A", true_facts=("friend_reached", "uprising_prepared"), turn_index=10)
    engine._activate_pacing()
    assert "treatment_wing_sealed_3a" in state.fired_event_ids


def test_a_waiting_line_is_shown_before_later_scheduled_lines() -> None:
    """records_chime_3b (at_turn 6) waits for after the reply; lines scheduled later must not take its turn."""
    state, _engine = scene_engine(PACKAGE, "3B", true_facts=("executive_office_reached", "relay_open"), turn_index=6)
    _fire_earlier_beats(state, "3B", 6)
    watched = ("records_chime_3b", "relay_aftermath_radio_3b", "bargain_fallback_3b", "relay_power_3b")
    order = []
    for _ in range(4):
        before = set(state.fired_event_ids)
        _idle_turn(state)
        order += [event_id for event_id in watched if event_id in state.fired_event_ids - before]
    assert order[0] == "records_chime_3b", order
    assert order.index("records_chime_3b") < order.index("relay_power_3b"), order


def test_an_idle_3c_still_reaches_the_ending_by_its_deadline() -> None:
    """Holding a line for a turn never pushes the forced evacuation chain past scene turn 19."""
    state, _engine = scene_engine(PACKAGE, "3C", true_facts=("broadcast_started",), turn_index=0)
    for _ in range(19):
        _idle_turn(state)
        if state.story_complete:
            break
    assert state.story_complete
