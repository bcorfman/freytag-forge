import json

import pytest

from storygame.runtime.draft_review import review_payload
from storygame.runtime.draft_types import DraftRequest
from storygame.runtime.step4_review import review_payload_from_saved, review_system_user
from storygame.runtime.step4_runner import draft_model


def _draft_user(**overrides):
    payload = {
        "command": "Call to someone outside.",
        "scene": {"place": "outside the house"},
        "known": ["The back door is locked."],
        "opportunities": [],
        "reply_format": {"fields": ["prose", "attempt", "clarify", "additions", "changes", "commitments", "discovery"]},
    }
    payload.update(overrides)
    return payload


def _reply(**overrides):
    payload = {
        "prose": "Kristin notices a guard by the door.",
        "attempt": {"about": ["door"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
    payload.update(overrides)
    return json.dumps(payload, ensure_ascii=False)


def test_saved_person_addition_matches_engine_review_payload():
    addition = {
        "ref": "new1",
        "name": "a guard",
        "kind": "character",
        "parent": "outside the house",
        "description": "A person newly noticed here.",
        "person": {"part": "a visitor", "motivation": "to see what is happening"},
        "role": "scenery",
    }
    draft_user = _draft_user()
    raw_reply = _reply(additions=[addition])
    expected = review_payload(
        command=draft_user["command"],
        draft="Kristin notices a guard by the door.",
        changes=[],
        discovery=None,
        facts=[{"handle": "f1", "text": "The back door is locked."}],
        scene=draft_user["scene"],
        additions=[addition],
    )
    assert review_payload_from_saved(draft_user, raw_reply) == expected


def test_saved_plain_reply_uses_known_facts_without_optional_lists():
    payload = review_payload_from_saved(_draft_user(), _reply())
    assert payload["facts"] == [{"handle": "f1", "text": "The back door is locked."}]
    assert "discovery" not in payload
    assert "additions" not in payload
    assert "commitments" not in payload


def test_review_facts_keep_a_rested_claim():
    claim = "Michelle is missing."

    payload = review_payload_from_saved(_draft_user(known=[claim]), _reply())

    assert payload["facts"] == [{"handle": "f1", "text": claim}]


def test_saved_bad_reply_raises_value_error():
    with pytest.raises(ValueError):
        review_payload_from_saved(_draft_user(), "not json")


def test_saved_discovery_uses_opportunity_earn_when():
    draft_user = _draft_user(opportunities=[{"handle": "o1", "earn_when": "The guard gives Kristin a warning."}])
    payload = review_payload_from_saved(draft_user, _reply(discovery="o1"))
    assert payload["discovery"] == {"condition": "The guard gives Kristin a warning."}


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


def test_review_payload_contains_model_prose_without_reward_text():
    draft_user = _draft_user(opportunities=[{"handle": "o1", "earn_when": "The guard gives Kristin a warning."}])
    payload = review_payload_from_saved(draft_user, _reply(discovery="o1"))
    assert payload["draft"] == "Kristin notices a guard by the door."
    assert "The guard gives Kristin a warning." not in payload["draft"]
