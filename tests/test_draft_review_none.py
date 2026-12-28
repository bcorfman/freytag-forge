from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

ROOT = Path(__file__).resolve().parents[1]


def _state() -> RuntimeState:
    package = load_story_package(ROOT / "data" / "stories" / "continuity-initiative")
    state = RuntimeState.bootstrap(package)
    return state


def test_person_addition_does_not_request_a_review() -> None:
    prose = sw("$player.first notices a guard by the door.")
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
        return json.dumps(reply)

    run_draft_line(_state(), "Call to someone outside.", model)

    assert all(request.kind == "draft" for request in requests)
