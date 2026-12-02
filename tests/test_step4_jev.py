from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.step4_jev import JEV_MODEL, jev_review_verdict, jev_transport, review_questions
from storygame.runtime.step4_runner import Step4Runner, StopRun, TransportReply


def payload(discovery: str | None = None) -> dict:
    value = {
        "command": "open the drawer",
        "draft": "The drawer opens.",
        "changes": [{"kind": "opened", "target": "drawer"}],
        "facts": [{"handle": "f1", "text": "The drawer is in the desk."}],
        "scene": {"id": "office"},
        "additions": [{"kind": "thing", "name": "key"}],
    }
    if discovery is not None:
        value["discovery"] = {"condition": discovery}
    return value


def test_questions_are_bounded_with_optional_discovery():
    state, questions = review_questions(payload("the key is visible"))
    assert state == {
        "command": "open the drawer",
        "draft": "The drawer opens.",
        "changes": [{"kind": "opened", "target": "drawer"}],
        "facts": ["The drawer is in the desk."],
        "discovery": "the key is visible",
        "additions": [{"kind": "thing", "name": "key"}],
    }
    assert set(questions) == {
        "answers_command",
        "changes_match",
        "discovery_met",
        "no_conflict",
        "additions_listed",
    }
    assert set(review_questions(payload())[1]) == {
        "answers_command",
        "changes_match",
        "no_conflict",
        "additions_listed",
    }
    assert len(json.dumps({"state": state, "questions": questions})) < 6000


@pytest.mark.parametrize(
    ("answers", "expected"),
    [
        ({"a": {"noul": 0.51}}, {"agree": True, "failed": []}),
        ({"a": {"noul": 0.5}}, {"agree": False, "failed": ["a"]}),
        ({"a": {"noul": "0.9"}, "b": {}, "c": {"noul": 0.9}}, {"agree": False, "failed": ["a", "b"]}),
        ({}, {"agree": False, "failed": []}),
    ],
)
def test_verdict(answers, expected):
    assert jev_review_verdict(answers) == expected


class Response:
    status = 200
    headers = {"X-Worker-Revision": "r1"}

    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return json.dumps(self.body).encode()


def test_transport_requires_approval(tmp_path: Path):
    with pytest.raises(RuntimeError):
        jev_transport("http://worker", "token", approval_path=tmp_path / "missing")
    empty = tmp_path / "empty"
    empty.touch()
    with pytest.raises(RuntimeError):
        jev_transport("http://worker", "token", approval_path=empty)


def test_transport_request_shape_and_reply(tmp_path: Path):
    approval = tmp_path / "approval"
    approval.write_text("approved")
    seen = {}

    def opener(request, timeout):
        seen.update(url=request.full_url, headers=dict(request.headers), timeout=timeout, body=json.loads(request.data))
        return Response({"answers": {"a": {"noul": 0.8}}, "model": JEV_MODEL, "trace_id": "t1"})

    transport = jev_transport("http://worker/", "token", approval_path=approval, urlopen=opener)
    reply = transport("ignored", json.dumps({"state": {"x": 1}, "questions": {"a": {}}}), 99)
    assert seen["url"] == "http://worker/jev"
    assert seen["body"] == {"input": {"state": {"x": 1}, "questions": {"a": {}}}}
    assert seen["headers"]["Authorization"] == "Bearer token"
    assert reply == TransportReply(200, "r1", JEV_MODEL, '{"a": {"noul": 0.8}}', None)


@pytest.mark.parametrize("body", [[], {"status": "error"}, {"answers": []}])
def test_transport_error_bodies(tmp_path: Path, body):
    approval = tmp_path / "approval"
    approval.write_text("approved")
    transport = jev_transport(
        "http://worker", "token", approval_path=approval, urlopen=lambda *args, **kwargs: Response(body)
    )
    reply = transport("", json.dumps({"state": {}, "questions": {"a": {}}}), 1)
    assert reply.narration is None
    assert reply.error


def test_runner_accepts_jev_and_stops_on_revision_change(tmp_path: Path):
    replies = iter(
        [
            TransportReply(200, "r1", JEV_MODEL, '{"a": {"noul": 0.8}}', None),
            TransportReply(200, "r2", JEV_MODEL, '{"a": {"noul": 0.8}}', None),
        ]
    )
    runner = Step4Runner(
        lambda *_: next(replies), tmp_path / "ledger.jsonl", max_requests=3, max_usd=1, model=JEV_MODEL
    )
    assert runner.send(proof="p", case="c", sample=1, system="", user="{}").startswith("{")
    with pytest.raises(StopRun, match="revision changed"):
        runner.send(proof="p", case="c", sample=2, system="", user="{}")
