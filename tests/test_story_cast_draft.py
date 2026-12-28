from __future__ import annotations

import json
import re

import pytest
from fastapi.testclient import TestClient

from storygame.runtime.draft_live import render_request
from storygame.web_demo import create_demo_app
from tests.test_story_cast import CAST, ROOT

SCENES = ("1A", "1B", "1C", "2A", "2B", "2C", "3A", "3B", "3C")
FORBIDDEN = re.compile(
    r"\b(?:claire|josephine|daniel|preston|diana|josie|donovan|castillo|voss|whitlock|delgado|cjd)\b",
    re.IGNORECASE,
)


def _reply() -> str:
    return json.dumps(
        {
            "prose": "Dana studies the drawer.",
            "attempt": {"about": ["drawer"], "relocates": []},
            "clarify": [],
            "additions": [],
            "changes": [],
            "commitments": [],
            "discovery": None,
        }
    )


@pytest.mark.parametrize("scene", SCENES)
def test_made_up_cast_does_not_leak_default_names_on_draft_turns(monkeypatch, tmp_path, scene):
    monkeypatch.setenv("STORY_CAST", json.dumps(CAST))
    monkeypatch.setenv("FREYTAG_ALLOW_TEST_CLOCK", "1")
    monkeypatch.setenv("FREYTAG_TEST_CLOCK_TOKEN", "test-clock")
    requests = []

    def fake_model(request):
        requests.append(request)
        return _reply()

    app = create_demo_app(
        channel="staging",
        package_roots=(ROOT,),
        store_path=tmp_path / "sessions.sqlite",
        draft_model_factory=lambda: fake_model,
    )
    headers = {"X-Freytag-Test-Clock-Token": "test-clock"}
    api_replies = []

    with TestClient(app) as client:
        session = client.post(
            "/api/v1/session",
            json={"story_id": "continuity_initiative", "start_scene": scene},
            headers=headers,
        )
        assert session.status_code == 200
        api_replies.append(json.dumps(session.json()))
        session_id = session.json()["session_id"]

        for player_input in ("Look around.", "Examine the drawer."):
            response = client.post(
                "/api/v1/turn",
                json={"session_id": session_id, "player_input": player_input},
                headers=headers,
            )
            assert response.status_code == 200
            api_replies.append(json.dumps(response.json()))

    captured_text = ["\n".join(render_request(request)) for request in requests]
    assert requests
    assert "Dana" in "\n".join(captured_text)
    for text in (*api_replies, *captured_text):
        assert FORBIDDEN.search(text) is None, text
