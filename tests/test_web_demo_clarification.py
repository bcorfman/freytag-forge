import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from storygame.runtime import reference_resolution
from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.persistence import RuntimeStateSqliteStore
from storygame.story_package.loader import load_story_package
from storygame.web_demo import create_demo_app
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


class _Provider:
    def __init__(self, calls: list[str]) -> None:
        self.calls = calls

    def opening(self) -> dict[str, object]:
        return {"segments": [{"kind": "narration", "text": "The opening."}]}

    def __call__(self, command: str) -> dict[str, object]:
        self.calls.append(command)
        return {"segments": [{"kind": "narration", "text": "The scene continues."}]}


class _Response:
    def __init__(self, body: object) -> None:
        self.body = json.dumps(body).encode()

    def __enter__(self) -> "_Response":
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self) -> bytes:
        return self.body


def _reference_from_prompt(user: str, command: str) -> dict[str, object]:
    targets = {
        match.group(1): match.group(2).strip()
        for line in user.splitlines()
        if (match := re.match(r"- (T\d+): (.+)$", line))
    }
    supports = {
        match.group(1): tuple(match.group(2).split(", "))
        for line in user.splitlines()
        if (match := re.match(r"- (E\d+) \(about (.+)\):", line))
    }

    def target_handle(suffix: str) -> str:
        return next(handle for handle, name in targets.items() if name.casefold().endswith(suffix))

    def evidence_handle(target: str) -> str:
        return next(line for line, handles in supports.items() if target in handles)

    if "examine the thing" in command.casefold():
        drawer = target_handle("drawer")
        card = target_handle(sw("$key_evidence.noun"))
        return {
            "status": "ambiguous",
            "words": "thing",
            "choices": [
                {"target": drawer, "line": evidence_handle(drawer)},
                {"target": card, "line": evidence_handle(card)},
            ],
        }
    if "gap" in command.casefold():
        drawer = target_handle("drawer")
        return {"status": "resolved", "words": "gap", "target": drawer, "line": evidence_handle(drawer)}
    return {"status": "none"}


def _seed_scene_2b(db_path: Path, session_id: str) -> None:
    store = RuntimeStateSqliteStore(db_path)
    state = store.load(session_id, PACKAGE)
    # This endpoint test needs a 2B context, not a full persona playthrough.
    # The consolidated 2A incident is intentionally not solvable by the
    # generic "thorough" command used by the offline seeder.
    scene = next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == "2B")
    state.current_scene_id = "2B"
    state.phase = scene.metadata.freytag_phase
    state._assert_scene_entry_fact("2B")
    store.save(session_id, state)


@pytest.fixture
def scene_2b(tmp_path):
    db_path = tmp_path / "sessions.sqlite"
    calls: list[str] = []
    app = create_demo_app(
        store_path=db_path,
        provider_factory=lambda _state: _Provider(calls),
    )
    with TestClient(app) as client:
        session = client.post("/api/v1/session", json={"story_id": "continuity_initiative"})
        assert session.status_code == 200
        session_id = session.json()["session_id"]
        _seed_scene_2b(db_path, session_id)
        yield client, session_id, calls, db_path


def test_second_clarification_round_is_capped_into_a_normal_turn(scene_2b, monkeypatch) -> None:
    thing = reference_resolution._Thing
    monkeypatch.setattr(
        reference_resolution,
        "_scene_things",
        lambda _state: (
            thing("archive_terminals", "archive terminals", ("terminal",)),
            thing("medical_terminal", "medical terminal", ("terminal",)),
            thing("archive_desk", "archive desk", ("desk",)),
            thing("medical_desk", "medical desk", ("desk",)),
            thing("archive_console", "archive console", ("console",)),
            thing("medical_console", "medical console", ("console",)),
        ),
    )
    client, session_id, calls, _db_path = scene_2b
    original = "Read the terminal, then inspect the desk, then open the console."

    first = client.post(
        "/api/v1/turn",
        json={"session_id": session_id, "player_input": original},
    )
    second = client.post(
        "/api/v1/turn",
        json={
            "session_id": session_id,
            "player_input": "medical",
            "clarifies": original,
            "clarification_round": 0,
        },
    )
    second_original = second.json()["clarification"]["original_command"]
    third = client.post(
        "/api/v1/turn",
        json={
            "session_id": session_id,
            "player_input": "archive",
            "clarifies": second_original,
            "clarification_round": 1,
        },
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["clarification"]["round"] == 1
    assert third.status_code == 200
    assert "clarification" not in third.json()
    assert calls == ["Read the medical terminal, then inspect the archive desk, then open the console."]


def test_cloudflare_clarification_is_returned_and_loaded_before_answer(monkeypatch, tmp_path: Path) -> None:
    requests: list[dict[str, object]] = []
    providers: list[CloudflareTurnProvider] = []

    def transport(request: object, **_kwargs: object) -> _Response:
        payload = json.loads(request.data)  # type: ignore[attr-defined]
        requests.append(payload)
        user = str(payload.get("user", ""))
        if "\nTARGETS:\n" in user:
            command = user.split("COMMAND:\n- ", 1)[1].split("\n", 1)[0]
            reference = _reference_from_prompt(user, command)
            return _Response({"narration": json.dumps({"reference": reference})})
        return _Response(
            {
                "narration": json.dumps(
                    {"segments": [{"kind": "narration", "text": "The scene continues."}], "selected_knowledge_ids": []}
                )
            }
        )

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", transport)
    db_path = tmp_path / "sessions.sqlite"

    def provider_factory(state):
        provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
        providers.append(provider)
        return provider

    app = create_demo_app(store_path=db_path, provider_factory=provider_factory)
    with TestClient(app) as client:
        session = client.post("/api/v1/session", json={"story_id": "continuity_initiative"})
        assert session.status_code == 200
        session_id = session.json()["session_id"]

        assert (
            client.post("/api/v1/turn", json={"session_id": session_id, "player_input": "Open the drawer."}).status_code
            == 200
        )
        assert (
            client.post(
                "/api/v1/turn", json={"session_id": session_id, "player_input": "Search the gap beneath the drawer."}
            ).status_code
            == 200
        )
        original = "Examine the thing."
        question = client.post("/api/v1/turn", json={"session_id": session_id, "player_input": original})

        assert question.status_code == 200
        assert {option["name"] for option in question.json()["clarification"]["options"]} == {
            "drawer",
            sw("$friend.first's $key_evidence.noun"),
        }
        saved = RuntimeStateSqliteStore(db_path).load(session_id, PACKAGE)
        assert saved.pending_reference_question is not None

        answer = client.post(
            "/api/v1/turn",
            json={"session_id": session_id, "player_input": "drawer", "clarifies": original},
        )

    assert answer.status_code == 200
    assert "clarification" not in answer.json()
    assert requests[-1]["user"].split("PLAYER:\n", 1)[1].startswith("- Examine the thing.")
    assert providers[-1].last_reveal_selection["recent_cue_owner"] == "drawer"
    assert RuntimeStateSqliteStore(db_path).load(session_id, PACKAGE).pending_reference_question is None
