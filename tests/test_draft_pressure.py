from __future__ import annotations

import pytest

from storygame.runtime.draft_cues import cue_sent
from storygame.runtime.draft_pressure import pressure_moment_for
from storygame.runtime.draft_record import PieceRecord
from tests.test_draft_turn import state_for


def rec(**changes) -> PieceRecord:
    value = {
        "line_index": 1,
        "piece_index": 1,
        "command": "Search the room.",
        "scene": "2B",
        "freytag_phase": "exposition",
        "objective_id": "2B",
        "turn_before": 0,
        "turn_after": 1,
        "outcome": "committed",
    }
    value.update(changes)
    return PieceRecord(**value)


@pytest.fixture(scope="module")
def story_state():
    return state_for()


_FIRST_SHIFT_SUPERVISOR_LINE = (
    "Two aisles over, the shift supervisor reads a badge number aloud and waits. "
    "Nobody answers. He marks his clipboard and turns into the next row, toward them."
)
_FIRST_CLOCK_LINE = "Somewhere behind the terminals a door bangs shut. The audit has reached the next row."


def test_an_unsent_pressure_cue_does_not_advance_the_entity_line_index(story_state):
    earlier = rec(cues=[{"kind": "pressure", "entity_id": "shift_supervisor"}])
    current = rec(cues=[{"kind": "pressure", "entity_id": "shift_supervisor"}])

    assert pressure_moment_for(story_state, current, (earlier,)) == _FIRST_SHIFT_SUPERVISOR_LINE


@pytest.mark.parametrize(
    "earlier, expected",
    [
        (
            (rec(cues=[{"kind": "pressure", "entity_id": None}], pressure_moment_source="clock"),),
            _FIRST_SHIFT_SUPERVISOR_LINE,
        ),
        (
            (
                rec(
                    cues=[{"kind": "pressure", "entity_id": None}],
                    pressure_moment_sent=True,
                    pressure_moment_source="clock",
                ),
            ),
            _FIRST_SHIFT_SUPERVISOR_LINE,
        ),
        (
            (
                rec(
                    cues=[{"kind": "pressure", "entity_id": "friend"}],
                    pressure_moment_sent=True,
                    pressure_moment_source="authored_beat",
                ),
            ),
            _FIRST_SHIFT_SUPERVISOR_LINE,
        ),
        (
            (
                rec(
                    cues=[{"kind": "goal", "entity_id": "shift_supervisor"}],
                    pressure_moment_sent=True,
                    pressure_moment_source="authored_beat",
                ),
            ),
            _FIRST_SHIFT_SUPERVISOR_LINE,
        ),
        (
            (
                rec(
                    cues=[{"kind": "pressure", "entity_id": "shift_supervisor"}],
                    pressure_moment_sent=True,
                    pressure_moment_source="authored_beat",
                ),
                rec(
                    cues=[{"kind": "pressure", "entity_id": "shift_supervisor"}],
                    pressure_moment_sent=True,
                    pressure_moment_source="authored_beat",
                ),
                rec(cues=[{"kind": "pressure", "entity_id": None}], pressure_moment_source="clock"),
            ),
            _FIRST_CLOCK_LINE,
        ),
    ],
)
def test_other_entities_and_clock_moments_do_not_advance_the_entity_line_index(earlier, expected, story_state):
    current = rec(cues=[{"kind": "pressure", "entity_id": "shift_supervisor"}])

    assert pressure_moment_for(story_state, current, earlier) == expected


@pytest.mark.parametrize(
    "discovery, expected",
    [
        ({"requested": "o1", "verdict": "yes", "granted": False}, _FIRST_SHIFT_SUPERVISOR_LINE),
        ({"requested": "o1", "verdict": "yes", "granted": True}, None),
    ],
)
def test_a_discovery_that_is_not_granted_still_gets_its_moment(discovery, expected, story_state):
    current = rec(
        cues=[{"kind": "pressure", "entity_id": "shift_supervisor"}],
        discovery=discovery,
    )

    assert pressure_moment_for(story_state, current, ()) == expected


@pytest.mark.parametrize(
    "changes",
    [
        {"pressure_event": True},
        {"tentpole_fired": "beat_1"},
        {"facts_added": [{"predicate": "handoff_nudge_turn"}]},
        {},
    ],
)
def test_a_pressure_event_a_tentpole_or_a_handoff_nudge_each_hold_the_moment_back(changes, story_state):
    current = rec(cues=[{"kind": "pressure", "entity_id": "shift_supervisor"}], **changes)
    expected = None if changes else _FIRST_SHIFT_SUPERVISOR_LINE

    assert pressure_moment_for(story_state, current, ()) == expected


def test_pressure_moment_for_returns_the_chosen_line_or_none(story_state):
    current = rec(cues=[{"kind": "pressure", "entity_id": "shift_supervisor"}])
    held = rec(
        cues=[{"kind": "pressure", "entity_id": "shift_supervisor"}],
        pressure_event=True,
    )

    assert pressure_moment_for(story_state, current, ()) == _FIRST_SHIFT_SUPERVISOR_LINE
    assert pressure_moment_for(story_state, held, ()) is None


def test_cue_sent_for_pressure_needs_the_moment_to_have_been_sent():
    cue = {"kind": "pressure", "entity_id": "shift_supervisor"}
    unsent = rec(cues=[cue], pressure_moment_sent=False)
    sent = rec(cues=[cue], pressure_moment_sent=True)

    assert cue_sent(unsent, "pressure") is False
    assert cue_sent(sent, "pressure") is True
