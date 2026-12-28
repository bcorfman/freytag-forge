"""A turn that publishes an authored find never also invents a clue the story does not have."""

from __future__ import annotations

import json

import pytest

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.world_model import world_for
from tests.story_words import sw
from tests.test_1a_five_run_fixes import PACKAGE, REVIEW, _model, _state

PROSE = sw("$player.first slides the drawer out a bit and her fingers feel a small piece of paper stuck behind it.")


def _model_claiming_the_find(request):
    if request.kind == "review":
        return REVIEW
    return json.dumps(
        {
            "prose": PROSE,
            "attempt": {"about": [], "relocates": []},
            "clarify": [],
            "additions": [
                {
                    "ref": "new1",
                    "name": "small piece of paper",
                    "kind": "thing",
                    "parent": "kitchen",
                    "description": "A small piece of paper, folded into a square.",
                    "fields": [],
                }
            ],
            "changes": [
                {"op": "place", "thing": "small piece of paper", "to": sw("$player.first"), "by": sw("$player.first")}
            ],
            "commitments": [],
            "discovery": "o1",
        }
    )


def _kitchen_with_the_card_find_open():
    state = _state(3, "kitchen")
    state.active_event_ids.update({"SL-1A-E", "SL-1A-F"})
    return state


@pytest.mark.parametrize("command", [sw("Pull open $friend.first's drawer."), "Open the drawer.", "Feel in the gap."])
def test_a_claimed_find_publishes_the_card_text_and_no_invented_paper(command: str) -> None:
    state = _kitchen_with_the_card_find_open()

    text = run_draft_line(state, command, _model_claiming_the_find, earlier=[]).published

    assert "taped beneath the drawer" in text
    assert "piece of paper" not in text
    assert not world_for(PACKAGE, state.facts).matching_ids_loose("small piece of paper")


def test_a_turn_with_no_authored_find_still_publishes_the_model_prose() -> None:
    state = _state(3, "kitchen")

    text = run_draft_line(state, "Wait.", _model, earlier=[]).published

    assert text.startswith(sw("$player.first waits."))
