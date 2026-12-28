"""A beat line printed from outside its place (the `elsewhere` text) must reach the\
 narrator's already-shown list.\n\nLive 1A: $player.first heard the patrol leave\
 from her truck, the next request carried nothing about it, and the narrator\nwr\
ote that the patrol car was still parked at the house.\n\
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime import draft_request
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
REVIEW = json.dumps({"discovery_met": "yes", "answers_command": "yes", "changes_match": "yes", "conflicts": []})
FACTS = {
    "friend_lead_actionable": True,
    "key_evidence_recovered": True,
    "patrol_on_scene": True,
    "patrol_in_house": True,
    "officer_entered_house": True,
}
OUTSIDE_DEPARTURE = "The officer comes out of the house, and the patrol pulls away from the curb."
INSIDE_DEPARTURE = (
    "The officer's radio crackles. He gives the kitchen one last look, walks out the front door, "
    "and the patrol pulls away from the curb."
)


def _model(requests: list):
    def model(request):
        requests.append(request)
        if request.kind == "review":
            return REVIEW
        return json.dumps(
            {
                "prose": sw("$player.first waits."),
                "attempt": {"about": [], "relocates": []},
                "clarify": [],
                "additions": [],
                "changes": [],
                "commitments": [],
                "discovery": None,
            }
        )

    return model


def _already_shown_after_departure(place: str) -> list[str]:
    state, engine = scene_engine(PACKAGE, "1A", true_facts=FACTS, turn_index=9)
    assert world_for(PACKAGE, state.facts).move("player", place).ok
    state.fired_event_ids |= {
        event.id for event in PACKAGE.pacing.events if event.scene_id == "1A" and (event.at_turn or 0) < 10
    }
    engine._activate_pacing()
    requests: list = []
    earlier: list = []
    first = run_draft_line(state, "Wait.", _model(requests), earlier=earlier)
    assert "patrol_leaves_1a" in state.fired_event_ids
    earlier.extend(first.records)
    run_draft_line(state, "Wait.", _model(requests), earlier=earlier)
    drafts = [request for request in requests if request.kind != "review"]
    return list(drafts[-1].payload.get("already_shown") or [])


def test_departure_heard_from_the_truck_is_already_shown() -> None:
    assert OUTSIDE_DEPARTURE in _already_shown_after_departure("truck_driver_seat")


def test_departure_seen_from_the_kitchen_is_already_shown() -> None:
    assert INSIDE_DEPARTURE in _already_shown_after_departure("kitchen")


def _elsewhere_lines() -> list[tuple[str, str, str]]:
    return [
        (event.scene_id, event.id, realization.elsewhere)
        for event in PACKAGE.pacing.events
        for realization in event.realizations
        if realization.elsewhere is not None
    ]


@pytest.mark.parametrize(("scene_id", "event_id", "text"), _elsewhere_lines())
def test_every_elsewhere_line_can_be_already_shown(monkeypatch, scene_id: str, event_id: str, text: str) -> None:
    seen: list[str] = []
    real = draft_request.shown_beat_texts

    def capture(candidates, *args, **kwargs):
        seen.extend(candidate.text for candidate in candidates)
        return real(candidates, *args, **kwargs)

    monkeypatch.setattr(draft_request, "shown_beat_texts", capture)
    state, engine = scene_engine(PACKAGE, scene_id, turn_index=0)
    state.fired_event_ids.add(event_id)
    run_draft_line(state, "Wait.", _model([]), earlier=[])
    assert text in seen
