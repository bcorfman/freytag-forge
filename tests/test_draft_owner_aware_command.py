"""When two things share a name, the model is told which one the command means, so it does not ask."""

from __future__ import annotations

import json

import pytest

from storygame.runtime.draft_turn import run_draft_line
from tests.test_1a_five_run_fixes import REVIEW, _state


def _recording_model(seen: list[str]):
    def model(request):
        if request.kind == "review":
            return REVIEW
        seen.append(request.payload["command"])
        return json.dumps(
            {
                "prose": "Claire tries.",
                "attempt": {"about": [], "relocates": []},
                "clarify": [],
                "additions": [],
                "changes": [],
                "commitments": [],
                "discovery": None,
            }
        )

    return model


@pytest.mark.parametrize(
    ("command", "sent"),
    [
        ("Call Josephine on my phone.", "Call Josephine on Claire's phone."),
        ("Use my phone.", "Use Claire's phone."),
        ("Turn on the phone.", "Turn on Josephine's phone."),
    ],
)
def test_a_shared_name_is_replaced_by_the_thing_the_command_means(command: str, sent: str) -> None:
    seen: list[str] = []

    run_draft_line(_state(1, "kitchen"), command, _recording_model(seen), earlier=[])

    assert seen[0] == sent


@pytest.mark.parametrize("command", ["Look around the kitchen.", "Read the text on Josephine's phone.", "Wait."])
def test_a_command_with_no_shared_name_is_sent_as_written(command: str) -> None:
    seen: list[str] = []

    run_draft_line(_state(1, "kitchen"), command, _recording_model(seen), earlier=[])

    assert seen[0] == command
