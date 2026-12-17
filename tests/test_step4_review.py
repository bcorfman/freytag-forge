import json

import pytest

from storygame.runtime.draft_types import DraftRequest
from storygame.runtime.step4_review import review_payload_from_saved, review_system_user
from storygame.runtime.step4_runner import draft_model


def _draft_user(**overrides):
    payload = {
        "command": "Examine the drawer.",
        "scene": {"place": "Michelle's kitchen"},
        "known": ["The back door is locked."],
        "opportunities": [{"handle": "o1", "earn_when": "looks closely at the drawer"}],
    }
    payload.update(overrides)
    return payload


def _reply(**overrides):
    payload = {
        "prose": "Kristin examines the drawer.",
        "attempt": {"about": ["drawer"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": "o1",
    }
    payload.update(overrides)
    return json.dumps(payload, ensure_ascii=False)


def test_saved_discovery_request_contains_only_the_discovery_check():
    payload = review_payload_from_saved(_draft_user(), _reply())

    assert set(payload) == {"instructions", "reply_format", "command", "reply", "condition", "scene"}
    assert payload["condition"] == "looks closely at the drawer"
    assert "known" not in json.dumps(payload)


def test_saved_reply_without_a_claim_is_not_a_review_request():
    with pytest.raises(ValueError):
        review_payload_from_saved(_draft_user(opportunities=[]), _reply(discovery=None))


def test_review_system_user_matches_draft_model_spy():
    payload = review_payload_from_saved(_draft_user(), _reply())
    request = DraftRequest("review", 1, payload, {})
    expected = review_system_user(payload)

    class SpyRunner:
        def __init__(self):
            self.args = None

        def send(self, **kwargs):
            self.args = kwargs
            return "ok"

    runner = SpyRunner()
    assert draft_model(runner, proof="m5", case="case", sample=0)(request) == "ok"
    assert (runner.args["system"], runner.args["user"]) == expected
