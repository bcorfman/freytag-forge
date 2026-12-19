from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.draft_reply import ReplyRefused, parse_draft_reply
from storygame.runtime.draft_request import build_draft_payload
from storygame.runtime.draft_wire import render_draft
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]


def _reply(attempt: dict) -> str:
    return json.dumps(
        {
            "prose": "The player studies the manuscript pages.",
            "attempt": attempt,
            "clarify": [],
            "additions": [],
            "changes": [],
            "commitments": [],
            "discovery": None,
        }
    )


def test_attempt_makes_is_parsed():
    parsed = parse_draft_reply(_reply({"about": ["manuscript pages"], "relocates": [], "makes": ["paper airplane"]}))

    assert parsed.attempt.makes == ("paper airplane",)


def test_attempt_without_makes_reads_as_empty():
    parsed = parse_draft_reply(_reply({"about": [], "relocates": []}))

    assert parsed.attempt.makes == ()


@pytest.mark.parametrize("makes", ["paper airplane", [1], ["a", "b", "c"], [""], ["x" * 81]])
def test_attempt_makes_rejects_bad_shapes(makes):
    with pytest.raises(ReplyRefused):
        parse_draft_reply(_reply({"about": [], "relocates": [], "makes": makes}))


def test_request_asks_for_makes_and_new_made_from_text():
    package = load_story_package(ROOT / "data/stories/continuity-initiative")
    state = RuntimeState.bootstrap(package)
    payload = build_draft_payload(
        state,
        command="Inspect the manuscript pages.",
        projection=KnowledgeProjector().project(state, PLAYER_AUDIENCE, ""),
    )
    reply_format, _user = render_draft(payload)

    assert (
        "attempt.makes: Names of new things the player makes from things here. Use [] if the command makes nothing "
        "or the attempt stops before it is made." in reply_format
    )
    assert "For a thing listed in attempt.makes: the names of the things here it is made from." in reply_format
    assert "such as a paper boat folded" not in reply_format
