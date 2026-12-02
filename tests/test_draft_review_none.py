from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).resolve().parents[1]


def _state() -> RuntimeState:
    package = load_story_package(ROOT / "data" / "stories" / "continuity-initiative")
    state = RuntimeState.bootstrap(package)
    return state


def test_person_addition_review_draft_does_not_end_with_none() -> None:
    prose = "Kristin notices a guard by the door."
    reply = {
        "prose": prose,
        "attempt": {"about": ["outside"], "relocates": []},
        "clarify": [],
        "additions": [
            {
                "ref": "new1",
                "name": "a guard",
                "kind": "character",
                "parent": "outside the house",
                "description": "A person newly noticed here.",
                "person": {"part": "a visitor", "motivation": "to see what is happening"},
                "role": "scenery",
            }
        ],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
    requests = []

    def model(request):
        requests.append(request)
        if request.kind == "review":
            return json.dumps(
                {
                    "answers_command": "yes",
                    "changes_match": "yes",
                    "discovery_met": "null",
                    "conflicts": [],
                }
            )
        return json.dumps(reply)

    run_draft_line(_state(), "Call to someone outside.", model)

    review = next(request for request in requests if request.kind == "review")
    assert review.payload["draft"] == prose
    assert not review.payload["draft"].endswith("None")
