import json

import pytest

from storygame.runtime.draft_live import render_request, worker_draft_model
from storygame.runtime.draft_types import DraftRequest, DraftTransportError
from storygame.runtime.draft_wire import render_draft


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
