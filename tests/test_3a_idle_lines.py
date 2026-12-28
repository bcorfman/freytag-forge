"""A player who only waits in 3A gets an authored line on every turn, in order, wit\
h no repeats.\n\nRun 3 staging: turns 2 to 7 of 3A printed only the model\'s gen\
eric "$player.first waits" prose. The clock is now T1 to T6.\n\
"""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_request import blocked_terms_for_scene
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.story_words import sw
from tests.test_draft_turn import reply

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))

IDLE_PROSE = sw("$player.first waits.")
IDLE = reply(IDLE_PROSE, attempt={"about": [], "relocates": []})
REACHED = ("friend_reached", "watch_with_friend")
UNREACHED_ORDER = [
    "friend_sees_player_3a",
    "auto_reunion_3a",
    "loop_word_3a",
    "block_still_listening_3a",
    "lockdown_unwon_3a",
    "signal_recovery_3a",
]
REACHED_ORDER = UNREACHED_ORDER[2:]
PRE_SIGNAL_IDLE_ORDER = UNREACHED_ORDER[:4]


def _idle(true_facts, turn_index: int = 0, limit: int = 20):
    state, engine = scene_engine(PACKAGE, "3A", true_facts=true_facts, turn_index=turn_index)
    engine._activate_pacing()
    seen = set(state.fired_event_ids)
    rows = []
    for _ in range(limit):
        if state.current_scene_id != "3A" or state.story_complete:
            break
        result = run_draft_line(
            state, "Wait.", FakeModel([{"kind": "draft", "piece": 1, "reply": IDLE}] * 3), earlier=[]
        )
        new = [event for event in sorted(state.fired_event_ids - seen)]
        seen |= set(new)
        rows.append((state.turn_index, new, result.published.replace(IDLE_PROSE, "", 1).strip()))
    return state, rows


def test_an_idle_player_who_reached_friend_gets_the_clock_lines_in_order_and_leaves_by_turn_six() -> None:
    state, rows = _idle(REACHED)
    fired = [event for _, events, _ in rows for event in events]
    assert [event for event in fired if event in UNREACHED_ORDER] == REACHED_ORDER
    texts = [text for _, _, text in rows if text]
    assert len(texts) == len(set(texts))
    assert all("$" not in text for text in texts)
    assert state.current_scene_id != "3A" and state.turn_index <= 6


def test_an_idle_player_who_never_crosses_to_friend_gets_a_line_every_turn_and_the_reunion_anyway() -> None:
    state, rows = _idle(())
    fired = [event for _, events, _ in rows for event in events]
    assert [event for event in fired if event in UNREACHED_ORDER] == UNREACHED_ORDER
    assert all(text for turn, _, text in rows if turn >= 1)
    assert state.current_scene_id != "3A" and state.turn_index <= 6


@pytest.mark.parametrize("reach_turn", [1, 2, 3, 4])
def test_one_timed_line_per_turn_wherever_the_player_reaches_friend(reach_turn: int) -> None:
    state, engine = scene_engine(PACKAGE, "3A", turn_index=0)
    engine._activate_pacing()
    seen = set(state.fired_event_ids)
    lockdown_turn = None
    for _ in range(20):
        if state.current_scene_id != "3A":
            break
        facts = REACHED if state.turn_index + 1 == reach_turn else ()
        for fact in facts:
            state.facts.assert_fact(Fact(predicate=fact, subject="story", value="true"))
        result = run_draft_line(
            state, "Wait.", FakeModel([{"kind": "draft", "piece": 1, "reply": IDLE}] * 3), earlier=[]
        )
        new = sorted(state.fired_event_ids - seen)
        seen |= set(new)
        timed = [event for event in new if event.endswith("_3a")]
        extra = result.published.replace(IDLE_PROSE, "", 1).strip()
        assert extra.count("\n\n") == 0 or len(timed) <= 1
        if "lockdown_unwon_3a" in new or "lockdown_won_3a" in new:
            lockdown_turn = state.turn_index
    assert lockdown_turn == 5


def test_no_idle_line_fires_after_the_signal_is_given() -> None:
    state, engine = scene_engine(PACKAGE, "3A", true_facts=(*REACHED, "detention_uprising_started"), turn_index=3)
    engine._activate_pacing()
    seen = set(state.fired_event_ids)
    for _ in range(8):
        if state.current_scene_id != "3A":
            break
        run_draft_line(state, "Wait.", FakeModel([{"kind": "draft", "piece": 1, "reply": IDLE}] * 3), earlier=[])
    assert not (set(state.fired_event_ids) - seen) & set(PRE_SIGNAL_IDLE_ORDER)


def test_every_idle_line_is_clean_of_blocked_terms_and_variables() -> None:
    blocked = blocked_terms_for_scene(PACKAGE, "3A")
    events = [event for event in PACKAGE.pacing.events if event.id in set(UNREACHED_ORDER)]
    assert len(events) == len(UNREACHED_ORDER)
    for event in events:
        for realization in event.realizations:
            assert not any(term.lower() in realization.text.lower() for term in blocked), realization.text
