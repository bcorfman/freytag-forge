import json

import pytest

import storygame.runtime.draft_live as draft_live
from storygame.runtime.draft_live import PINNED_MODEL, render_request, worker_draft_model
from storygame.runtime.draft_types import DraftRequest, DraftTransportError
from storygame.runtime.draft_wire import render_draft
from storygame.runtime.step4_runner import Step4Runner, TransportReply, draft_model


def test_worker_draft_model_sends_the_proof_rendering():
    request = DraftRequest(
        "draft",
        1,
        {
            "instructions": ["one"],
            "scene": {"protagonist": "P", "place": "room", "people": [], "things": [], "custody": []},
            "PLACES": {"here": {"name": "room", "description": "A room."}, "reachable": [], "shut": [], "WITH": []},
            "command": "look",
            "reply_format": {
                "fields": [],
                "prose": "text",
                "attempt": {"about": [], "relocates": []},
                "clarify": [],
                "changes": {"max": 0, "op": "none"},
                "additions": "none",
                "commitments": "none",
                "discovery": None,
            },
        },
    )
    captured = {}

    class Response:
        status = 200
        headers = {}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self):
            return json.dumps({"model": "@cf/meta/llama-3.3-70b-instruct-fp8-fast", "narration": "reply"}).encode()

    def urlopen(value, timeout):
        captured["request"] = value
        captured["timeout"] = timeout
        return Response()

    assert worker_draft_model("https://worker", "secret", urlopen=urlopen)(request) == "reply"
    body = json.loads(captured["request"].data)
    assert (body["system"], body["user"]) == render_request(request)
    assert body["user"] == render_draft(request.payload)[1]
    assert captured["request"].headers["Authorization"] == "Bearer secret"


def test_worker_draft_model_rejects_bad_replies_without_leaking_token():
    def urlopen(*args, **kwargs):
        raise TimeoutError("secret-token")

    with pytest.raises(DraftTransportError, match="model call failed"):
        worker_draft_model("https://worker", "secret-token", urlopen=urlopen)(
            DraftRequest("review", 1, {"instructions": []})
        )


def test_worker_draft_model_rejects_an_empty_url_before_opening_it():
    def urlopen(*args, **kwargs):
        raise AssertionError("urlopen must not be called")

    with pytest.raises(DraftTransportError, match="model call failed"):
        worker_draft_model("  ", "secret", urlopen=urlopen)(DraftRequest("review", 1, {"instructions": []}))


def test_worker_draft_model_rejects_a_non_string_narration(monkeypatch):
    class NotString:
        def strip(self):
            return "looks usable"

    class Response:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self):
            return b"{}"

    monkeypatch.setattr(
        draft_live.json,
        "loads",
        lambda _raw: {"model": PINNED_MODEL, "narration": NotString()},
    )
    with pytest.raises(DraftTransportError, match="model call failed"):
        worker_draft_model("https://worker", "secret", urlopen=lambda *args, **kwargs: Response())(
            DraftRequest("review", 1, {"instructions": []})
        )


def test_worker_draft_model_joins_review_instructions_with_newlines():
    request = DraftRequest("review", 1, {"instructions": ["first", "second"], "fact": True})
    assert render_request(request) == ("first\nsecond", '{"fact": true}')


@pytest.mark.parametrize(
    ("url", "response_body", "status"),
    [
        ("", {"model": PINNED_MODEL, "narration": "reply"}, 200),
        ("https://worker", {"model": PINNED_MODEL, "narration": "reply"}, 503),
        ("https://worker", {"model": "other-model", "narration": "reply"}, 200),
        ("https://worker", {"model": PINNED_MODEL, "narration": 12}, 200),
    ],
)
def test_worker_draft_model_rejects_invalid_transport_contract(url, response_body, status):
    calls = []

    class Response:
        def __init__(self):
            self.status = status
            self.headers = {}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self):
            return json.dumps(response_body).encode()

    def urlopen(*args, **kwargs):
        calls.append((args, kwargs))
        return Response()

    with pytest.raises(DraftTransportError):
        worker_draft_model(url, "secret", urlopen=urlopen)(DraftRequest("review", 1, {"instructions": []}))
    assert calls == [] if not url else calls


def test_step4_review_omits_payload_and_draft_omits_instructions(tmp_path):
    class Transport:
        def __init__(self):
            self.calls = []

        def __call__(self, system, user, max_tokens):
            self.calls.append((system, user, max_tokens))
            return TransportReply(200, "revision", PINNED_MODEL, "reply", None)

    transport = Transport()
    runner = Step4Runner(transport, tmp_path / "ledger.jsonl", max_requests=2, max_usd=1)
    model = draft_model(runner, proof="proof", case="case", sample=1)
    review = DraftRequest("review", 1, {"instructions": ["review"], "fact": True})
    draft = DraftRequest(
        "draft",
        1,
        {
            "instructions": ["omit"],
            "scene": {"protagonist": "P", "place": "room", "people": [], "things": [], "custody": []},
            "PLACES": {"here": {"name": "room", "description": "A room."}, "reachable": [], "shut": [], "WITH": []},
            "command": "look",
            "reply_format": {
                "fields": [],
                "prose": "text",
                "attempt": {"about": [], "relocates": []},
                "clarify": [],
                "changes": {"max": 0, "op": "none"},
                "additions": "none",
                "commitments": "none",
                "discovery": None,
            },
        },
    )

    assert model(review) == "reply"
    assert model(draft) == "reply"
    rows = [json.loads(line) for line in (tmp_path / "ledger.jsonl").read_text().splitlines()]
    assert "payload" not in rows[0]
    assert rows[1]["payload"]["command"] == "look"
    assert "instructions" not in rows[1]["payload"]
