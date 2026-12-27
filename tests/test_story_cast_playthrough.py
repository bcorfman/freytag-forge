"""The hosted cast must reach every narration boundary."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from bench.core import advance_state_to_scene
from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from storygame.web_demo import create_demo_app
from tests.test_story_cast import CAST, ROOT

SCENES = ("1A", "1B", "1C", "2A", "2B", "2C", "3A", "3B", "3C")
COMMANDS = ("Look around.", "Examine the drawer.")
FORBIDDEN = re.compile(
    r"\b(?:claire|josephine|daniel|preston|diana|josie|donovan|castillo|"
    r"voss|whitlock|delgado|cjd)\b",
    re.IGNORECASE,
)


class _Response:
    def __init__(self, body: object) -> None:
        self.body = json.dumps(body).encode()

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def read(self) -> bytes:
        return self.body


def _assert_no_default_names(value: object) -> None:
    text = json.dumps(value, default=str)
    assert not FORBIDDEN.search(text), FORBIDDEN.search(text).group(0)  # type: ignore[union-attr]


@pytest.mark.parametrize("scene_id", SCENES)
def test_cast_reaches_transport_state_and_engine_for_every_scene(
    monkeypatch: pytest.MonkeyPatch, scene_id: str
) -> None:
    package = load_story_package(ROOT, cast=CAST)
    state = RuntimeState.bootstrap(package)
    if scene_id != "1A":
        advance_state_to_scene(package, state, scene_id)

    _assert_no_default_names(state.model_dump(mode="json", exclude={"package"}))

    captured: list[dict[str, object]] = []

    def open_request(request, **_kwargs: object):
        payload = json.loads(request.data)
        captured.append(payload)
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"Dana looks around."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    for command in COMMANDS:
        provider(command)

    assert len(captured) == len(COMMANDS)
    for payload in captured:
        serialized = json.dumps(payload)
        assert "Dana" in serialized
        _assert_no_default_names(payload)

    for command in COMMANDS:
        engine_state = state.model_copy(deep=True)
        result = RuntimeEngine(
            engine_state,
            lambda _command: {"segments": [{"kind": "narration", "text": "Dana looks around."}]},
        ).turn(command)
        _assert_no_default_names(result.model_dump(mode="json"))


class _CastProvider:
    def __init__(self, state: RuntimeState) -> None:
        self.state = state

    def opening(self) -> dict[str, object]:
        return {"segments": [{"kind": "narration", "text": self.state.package.scenes[0].metadata.entry_text}]}

    def __call__(self, _player_input: str) -> dict[str, object]:
        return {"segments": [{"kind": "narration", "text": "Dana looks around."}]}


def test_cast_reaches_web_session_and_turn(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("STORY_CAST", json.dumps(CAST))
    app = create_demo_app(
        package_roots=(ROOT,),
        store_path=tmp_path / "sessions.sqlite",
        provider_factory=_CastProvider,
    )

    with TestClient(app) as client:
        session = client.post("/api/v1/session", json={"story_id": "continuity_initiative"})
        turn = client.post(
            "/api/v1/turn",
            json={"session_id": session.json()["session_id"], "player_input": "Look around."},
        )

    assert session.status_code == 200
    assert turn.status_code == 200
    opening = session.json()["opening"]
    assert "Dana" in json.dumps(opening)
    _assert_no_default_names(session.json())
    _assert_no_default_names(turn.json())
