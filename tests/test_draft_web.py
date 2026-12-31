from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from storygame import web_demo
from storygame.runtime import draft_web
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_types import DraftTransportError
from storygame.runtime.facts import Fact
from storygame.runtime.persistence import RuntimeStateSqliteStore
from storygame.runtime.state import PendingReferenceQuestion, RuntimeState, RuntimeStateError
from storygame.runtime.validation import REJECTED_TURN_MESSAGE
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from storygame.web_demo import create_demo_app
from tests.story_words import sw
from tests.test_draft_questions import _case

ROOT = Path(__file__).parents[1]
PACKAGE = load_story_package(ROOT / "data/stories/continuity-initiative")


def _reply(prose: str, **overrides) -> dict:
    value = {
        "prose": prose,
        "attempt": {"about": ["back door"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
    value.update(overrides)
    return value


def _app(tmp_path, model, *, channel="staging"):
    return create_demo_app(channel=channel, store_path=tmp_path / "sessions.sqlite", draft_model_factory=lambda: model)


def _session(client):
    response = client.post("/api/v1/session", json={"story_id": "continuity_initiative"})
    assert response.status_code == 200
    return response.json()


def _saved(tmp_path, session_id):
    return RuntimeStateSqliteStore(tmp_path / "sessions.sqlite").load(session_id, PACKAGE)


def test_opening_payload_passes_only_true_facts_to_authored_variants(monkeypatch):
    state = RuntimeState.bootstrap(PACKAGE)
    state.facts.assert_fact(Fact(predicate="known_fact", subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="false_fact", subject="story", value="false"))
    captured = {}

    def entry_texts(_scene, true_facts):
        captured["facts"] = true_facts
        return ("An authored entry.",)

    monkeypatch.setattr(draft_web, "scene_entry_texts", entry_texts)
    payload = draft_web.opening_payload(state)
    assert "known_fact" in captured["facts"]
    assert "false_fact" not in captured["facts"]
    assert payload["segments"] == [{"kind": "narration", "text": "An authored entry."}]


def test_completed_draft_turn_returns_ending_without_calling_model():
    state = RuntimeState.bootstrap(PACKAGE)
    state.story_complete = True
    called = False

    def model(_request):
        nonlocal called
        called = True
        raise AssertionError("completed turn called model")

    payload = draft_web.turn_payload(state, "Anything.", model)
    assert called is False
    assert payload["story_complete"] is True
    assert payload["ending_marker"] == PACKAGE.pacing.ending.marker


def test_completed_draft_turn_without_an_ending_has_no_marker():
    state = RuntimeState.bootstrap(PACKAGE)
    state.story_complete = True
    state.package = state.package.model_copy(
        update={"pacing": state.package.pacing.model_copy(update={"ending": None})}
    )
    payload = draft_web.turn_payload(state, "Anything.", lambda _request: "unused")
    assert payload["story_complete"] is True
    assert "ending_marker" not in payload


def test_warning_payload_keeps_earlier_pieces_but_not_candidate_prose(monkeypatch):
    state = RuntimeState.bootstrap(PACKAGE)
    state.pending_draft = {"warning_id": "warning_1"}
    result = SimpleNamespace(
        published="",
        question=None,
        records=(
            SimpleNamespace(stop=None, text="Earlier piece."),
            SimpleNamespace(stop="warning", text="Candidate piece."),
        ),
    )
    monkeypatch.setattr(draft_web, "run_draft_line", lambda *_args: result)
    payload = draft_web.turn_payload(state, "Continue.", lambda _request: "unused")
    assert payload["segments"] == [{"kind": "narration", "text": "Earlier piece."}]
    assert "Candidate piece." not in payload["segments"][0]["text"]


def test_published_pieces_are_joined_with_blank_lines(monkeypatch):
    state = RuntimeState.bootstrap(PACKAGE)
    result = SimpleNamespace(
        published="fallback",
        question=None,
        records=(
            SimpleNamespace(stop=None, text=""),
            SimpleNamespace(stop=None, text="First."),
            SimpleNamespace(stop=None, text="Second."),
        ),
    )
    monkeypatch.setattr(draft_web, "run_draft_line", lambda *_args: result)
    payload = draft_web.turn_payload(state, "Continue.", lambda _request: "unused")
    assert payload["segments"] == [{"kind": "narration", "text": "First.\n\nSecond."}]


@pytest.mark.parametrize("stop", ["infrastructure", "warning"])
def test_draft_transport_and_warning_stops_are_handled(monkeypatch, stop):
    state = RuntimeState.bootstrap(PACKAGE)
    state.pending_draft = {"warning_id": "warning_1"} if stop == "warning" else None
    result = SimpleNamespace(
        published="",
        question=None,
        records=(SimpleNamespace(stop=stop, text="Warning text."),),
    )
    monkeypatch.setattr(draft_web, "run_draft_line", lambda *_args: result)
    if stop == "infrastructure":
        with pytest.raises(DraftTransportError):
            draft_web.turn_payload(state, "Continue.", lambda _request: "unused")
    else:
        payload = draft_web.turn_payload(state, "Continue.", lambda _request: "unused")
        assert payload["game_break"]["reason"] == "Warning text."
        assert payload["segments"] == []


def test_composed_rejection_is_a_safe_rejected_turn(monkeypatch):
    state = RuntimeState.bootstrap(PACKAGE)
    result = SimpleNamespace(
        published="",
        question=None,
        records=(SimpleNamespace(stop="composed_rejected", text=""),),
    )
    monkeypatch.setattr(draft_web, "run_draft_line", lambda *_args: result)
    with pytest.raises(ValueError, match=REJECTED_TURN_MESSAGE):
        draft_web.turn_payload(state, "No.", lambda _request: "unused")


def test_published_text_wins_over_a_composed_rejection_record(monkeypatch):
    state = RuntimeState.bootstrap(PACKAGE)
    result = SimpleNamespace(
        published="Already published.",
        question=None,
        records=(SimpleNamespace(stop="composed_rejected", text=""),),
    )
    monkeypatch.setattr(draft_web, "run_draft_line", lambda *_args: result)
    payload = draft_web.turn_payload(state, "No.", lambda _request: "unused")
    assert payload["lines"] == ["Already published."]


def test_published_fallback_is_used_when_records_have_no_text(monkeypatch):
    state = RuntimeState.bootstrap(PACKAGE)
    result = SimpleNamespace(published="Fallback.", question=None, records=())
    monkeypatch.setattr(draft_web, "run_draft_line", lambda *_args: result)
    payload = draft_web.turn_payload(state, "Continue.", lambda _request: "unused")
    assert payload["segments"] == [{"kind": "narration", "text": "Fallback."}]


def test_question_payload_has_the_stored_nonempty_noun(monkeypatch):
    state = RuntimeState.bootstrap(PACKAGE)
    state.pending_reference_question = PendingReferenceQuestion(
        original_command="Open it.",
        noun="drawer",
        options=(("drawer", "drawer"),),
        turn_index=0,
        scene_entered_at_turn=0,
    )
    result = SimpleNamespace(published="Which?", question=(("drawer", "drawer"),), records=())
    monkeypatch.setattr(draft_web, "run_draft_line", lambda *_args: result)
    payload = draft_web.turn_payload(state, "drawer", lambda _request: "unused")
    assert payload["clarification"]["noun"] == "drawer"


def test_question_payload_falls_back_when_noun_is_empty(monkeypatch):
    state = RuntimeState.bootstrap(PACKAGE)
    state.pending_reference_question = PendingReferenceQuestion(
        original_command="Open it.",
        noun="",
        options=(("drawer", "drawer"),),
        turn_index=0,
        scene_entered_at_turn=0,
    )
    result = SimpleNamespace(published="Which?", question=(("drawer", "drawer"),), records=())
    monkeypatch.setattr(draft_web, "run_draft_line", lambda *_args: result)
    assert draft_web.turn_payload(state, "drawer", lambda _request: "unused")["clarification"]["noun"] == "that"


def test_staging_opening_is_authored_text_without_a_model_call(tmp_path):
    calls = []
    app = _app(tmp_path, lambda request: calls.append(request) or "unused")
    with TestClient(app) as client:
        session = _session(client)
    assert calls == []
    assert session["opening"]["text"] == "\n\n".join(segment["text"] for segment in session["opening"]["segments"])
    assert session["opening"]["text"].strip() == PACKAGE.scenes[0].metadata.entry_text.strip()


def test_staging_turn_publishes_the_draft_prose(tmp_path):
    app = _app(tmp_path, FakeModel([{"kind": "draft", "piece": 1, "reply": _reply("The latch catches.")}]))
    with TestClient(app) as client:
        session = _session(client)
        response = client.post("/api/v1/turn", json={"session_id": session["session_id"], "player_input": "Listen."})
    assert response.status_code == 200
    assert response.json()["segments"] == [{"kind": "narration", "text": "The latch catches."}]
    assert response.json()["lines"] == ["The latch catches."]
    assert response.json()["state"]
    assert response.json()["delivery"]
    assert "ending_marker" not in response.json()


def test_production_keeps_the_old_turn(tmp_path):
    class OldProvider:
        def opening(self):
            return {"segments": [{"kind": "narration", "text": "Old opening."}]}

        def __call__(self, _line):
            return {"segments": [{"kind": "narration", "text": "Old turn."}]}

    app = create_demo_app(
        channel="production",
        store_path=tmp_path / "sessions.sqlite",
        provider_factory=lambda _state: OldProvider(),
    )
    with TestClient(app) as client:
        session = _session(client)
        response = client.post("/api/v1/turn", json={"session_id": session["session_id"], "player_input": "Listen."})
    assert response.status_code == 200
    assert response.json()["segments"][0]["text"] == "Old turn."


def test_staging_transport_failure_returns_503_and_changes_nothing(tmp_path):
    app = _app(tmp_path, lambda request: (_ for _ in ()).throw(DraftTransportError("offline")))
    with TestClient(app) as client:
        session = _session(client)
        before = _saved(tmp_path, session["session_id"]).snapshot()
        response = client.post("/api/v1/turn", json={"session_id": session["session_id"], "player_input": "Listen."})
    assert response.status_code == 503
    assert response.json()["detail"] == "The storyteller did not answer. Type that again."
    assert _saved(tmp_path, session["session_id"]).snapshot() == before


def test_staging_composed_rejection_returns_409(tmp_path, monkeypatch):
    app = _app(tmp_path, lambda _request: "unused")
    monkeypatch.setattr(
        draft_web,
        "turn_payload",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(ValueError(REJECTED_TURN_MESSAGE)),
    )
    with TestClient(app) as client:
        session = _session(client)
        response = client.post("/api/v1/turn", json={"session_id": session["session_id"], "player_input": "No."})
    assert response.status_code == 409


@pytest.mark.parametrize("error", [ValueError("unexpected"), RuntimeError("unexpected")])
def test_staging_unexpected_draft_errors_return_500(tmp_path, monkeypatch, error):
    app = _app(tmp_path, lambda _request: "unused")
    monkeypatch.setattr(draft_web, "turn_payload", lambda *_args, **_kwargs: (_ for _ in ()).throw(error))
    with TestClient(app) as client:
        session = _session(client)
        response = client.post("/api/v1/turn", json={"session_id": session["session_id"], "player_input": "No."})
    assert response.status_code == 500


def test_staging_runtime_state_error_returns_409(tmp_path, monkeypatch):
    app = _app(tmp_path, lambda _request: "unused")
    monkeypatch.setattr(
        draft_web,
        "turn_payload",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(RuntimeStateError("stale")),
    )
    with TestClient(app) as client:
        session = _session(client)
        response = client.post("/api/v1/turn", json={"session_id": session["session_id"], "player_input": "No."})
    assert response.status_code == 409


def _warning_model():
    return FakeModel(_case("T19")["calls"])


def _prepare_warning(tmp_path, model):
    app = _app(tmp_path, model)
    with TestClient(app) as client:
        session = _session(client)
        state = _saved(tmp_path, session["session_id"])
        for predicate in ("friend_warning_known", "key_evidence_recovered"):
            state.facts.assert_fact(Fact(predicate=predicate, subject="story", value="true"))
        for subject in ("k_sl_1a_b_r0", "k_sl_1a_b_r2"):
            state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject=subject, value="true"))
        world = world_for(state.package, state.facts)
        world.set_status("friend_phone", "destroyed")
        assert world.reveal("key_evidence").ok
        assert world.move("key_evidence", "player").ok
        RuntimeStateSqliteStore(tmp_path / "sessions.sqlite").save(session["session_id"], state)
        response = client.post(
            "/api/v1/turn",
            json={"session_id": session["session_id"], "player_input": sw(_case("T19")["line"])},
        )
    return session, response


@pytest.mark.skip(reason="warning/go-back flow was removed")
def test_staging_warning_continue_and_go_back(tmp_path):
    session, response = _prepare_warning(tmp_path, _warning_model())
    assert response.status_code == 200
    warning = response.json()["game_break"]
    assert warning["warning_id"] and warning["reason"]
    assert "The card snaps." not in response.text
    with TestClient(_app(tmp_path, FakeModel([]))) as client:
        resolved = client.post(
            "/api/v1/game-break",
            json={"session_id": session["session_id"], "warning_id": warning["warning_id"], "decision": "proceed"},
        )
    assert resolved.status_code == 200
    assert "snaps the card" in resolved.text

    back_path = tmp_path / "go-back"
    back_path.mkdir()
    back_session, back_response = _prepare_warning(back_path, _warning_model())
    back_warning = back_response.json()["game_break"]
    with TestClient(_app(back_path, FakeModel([]))) as client:
        returned = client.post(
            "/api/v1/game-break",
            json={
                "session_id": back_session["session_id"],
                "warning_id": back_warning["warning_id"],
                "decision": "return_to_scene",
            },
        )
    assert returned.status_code == 200
    assert "holds back" in returned.text
    assert "snaps the card" not in returned.text


def test_wrong_warning_id_returns_409_without_changing_state(tmp_path):
    session, response = _prepare_warning(tmp_path, _warning_model())
    before = _saved(tmp_path, session["session_id"]).snapshot()
    with TestClient(_app(tmp_path, FakeModel([]))) as client:
        rejected = client.post(
            "/api/v1/game-break",
            json={"session_id": session["session_id"], "warning_id": "wrong", "decision": "proceed"},
        )
    assert rejected.status_code == 409
    assert _saved(tmp_path, session["session_id"]).snapshot() == before


def test_staging_mode_selection_uses_worker_only_for_plain_staging(monkeypatch, tmp_path):
    calls = []

    def worker(url, token):
        calls.append((url, token))
        return lambda _request: "unused"

    monkeypatch.setattr(web_demo, "worker_draft_model", worker)
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "https://worker.example")
    monkeypatch.setenv("CLOUDFLARE_WORKER_TOKEN", "token")
    monkeypatch.delenv("FREYTAG_TURN_PROVIDER", raising=False)
    create_demo_app(channel="staging", store_path=tmp_path / "plain.sqlite")
    assert calls == [("https://worker.example", "token")]

    calls.clear()
    monkeypatch.setenv("FREYTAG_TURN_PROVIDER", "scripted")
    create_demo_app(channel="staging", store_path=tmp_path / "scripted.sqlite")
    assert calls == []

    calls.clear()
    monkeypatch.delenv("FREYTAG_TURN_PROVIDER", raising=False)
    create_demo_app(
        channel="staging",
        store_path=tmp_path / "provider.sqlite",
        provider_factory=lambda _state: lambda _line: {},
    )
    assert calls == []


def test_production_channel_selects_draft_mode(monkeypatch, tmp_path):
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply("Production draft reply.")}])

    def worker(_url, _token):
        return model

    monkeypatch.setattr(web_demo, "worker_draft_model", worker)
    monkeypatch.delenv("FREYTAG_TURN_PROVIDER", raising=False)
    app = create_demo_app(channel="production", store_path=tmp_path / "production.sqlite")

    with TestClient(app) as client:
        session = _session(client)
        response = client.post("/api/v1/turn", json={"session_id": session["session_id"], "player_input": "Listen."})

    assert response.status_code == 200
    assert model.requests


def test_explicit_draft_model_factory_selects_draft_mode(monkeypatch, tmp_path):
    monkeypatch.setenv("FREYTAG_TURN_PROVIDER", "scripted")
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply("Draft reply.")}])
    app = create_demo_app(
        channel="production",
        store_path=tmp_path / "explicit.sqlite",
        draft_model_factory=lambda: model,
    )
    with TestClient(app) as client:
        session = _session(client)
        response = client.post("/api/v1/turn", json={"session_id": session["session_id"], "player_input": "Listen."})
    assert response.status_code == 200
    assert model.requests


def test_expose_prompt_is_honored_for_non_draft_staging(monkeypatch, tmp_path):
    class PromptProvider:
        last_prompt = {"system": "system", "user": "user"}

        def opening(self):
            return {"segments": [{"kind": "narration", "text": "Opening."}]}

        def __call__(self, _line):
            return {"segments": [{"kind": "narration", "text": "Turn."}]}

    monkeypatch.setenv("FREYTAG_EXPOSE_PROMPT", "1")
    app = create_demo_app(
        channel="staging",
        store_path=tmp_path / "prompt.sqlite",
        provider_factory=lambda _state: PromptProvider(),
    )
    with TestClient(app) as client:
        session = _session(client)
        turn = client.post("/api/v1/turn", json={"session_id": session["session_id"], "player_input": "Listen."})
    assert session.get("prompt") == PromptProvider.last_prompt
    assert turn.json().get("prompt") == PromptProvider.last_prompt


def test_staging_which_one_question_is_answered_by_typing(tmp_path):
    case = _case("T18")
    model = FakeModel(
        case["calls"]
        + [
            {
                "kind": "draft",
                "piece": 1,
                "reply": {
                    "prose": "The drawer opens.",
                    "attempt": {"about": ["drawer"], "relocates": []},
                    "clarify": [],
                    "additions": [],
                    "changes": [],
                    "commitments": [],
                    "discovery": None,
                },
            }
        ]
    )
    app = _app(tmp_path, model)
    with TestClient(app) as client:
        session = _session(client)
        first = client.post(
            "/api/v1/turn", json={"session_id": session["session_id"], "player_input": sw(case["line"])}
        )
        second = client.post("/api/v1/turn", json={"session_id": session["session_id"], "player_input": "the drawer"})
    assert first.status_code == 200
    assert first.json()["clarification"]["noun"] and first.json()["clarification"]["round"] == 0
    assert second.status_code == 200
    assert "drawer" in second.json()["segments"][0]["text"]
    assert model.requests[-1].payload["command"] == "Open the drawer."


def test_staging_scene_crossing_shows_bridge_and_entry_text(tmp_path):
    app = _app(tmp_path, FakeModel([{"kind": "draft", "piece": 1, "reply": _reply("The route opens.")}]))
    with TestClient(app) as client:
        session = _session(client)
        state = _saved(tmp_path, session["session_id"])
        state.turn_index = 13
        for predicate in ("friend_lead_actionable", "patrol_return_pressure", "key_evidence_recovered"):
            state.facts.assert_fact(Fact(predicate=predicate, subject="story", value="true"))
        assert world_for(state.package, state.facts).reveal("key_evidence").ok
        RuntimeStateSqliteStore(tmp_path / "sessions.sqlite").save(session["session_id"], state)
        response = client.post("/api/v1/turn", json={"session_id": session["session_id"], "player_input": "Leave."})
    assert response.status_code == 200
    text = "\n\n".join(item["text"] for item in response.json()["segments"])
    assert PACKAGE.scenes[0].metadata.bridge_text["t_1a_1b"] in text
    assert " ".join(
        next(item.metadata for item in PACKAGE.scenes if item.metadata.scene_id == "1B").entry_text.split()
    ) in " ".join(text.split())
    assert "The route opens." in text


def test_staging_ending_shows_marker(tmp_path, monkeypatch):
    monkeypatch.setenv("FREYTAG_ALLOW_TEST_CLOCK", "1")
    monkeypatch.setenv("FREYTAG_TEST_CLOCK_TOKEN", "test")
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply("The light flickers.")}])
    app = create_demo_app(channel="staging", store_path=tmp_path / "sessions.sqlite", draft_model_factory=lambda: model)
    with TestClient(app) as client:
        session = client.post(
            "/api/v1/session",
            json={"story_id": "continuity_initiative", "start_scene": "3C", "start_state": "canonical"},
            headers={"X-Freytag-Test-Clock-Token": "test"},
        )
        assert session.status_code == 200
        state = _saved(tmp_path, session.json()["session_id"])
        state.facts.assert_fact(Fact(predicate="evacuation_complete", subject="story", value="true"))
        RuntimeStateSqliteStore(tmp_path / "sessions.sqlite").save(session.json()["session_id"], state)
        response = client.post(
            "/api/v1/turn", json={"session_id": session.json()["session_id"], "player_input": "Finish."}
        )
    assert response.status_code == 200
    assert response.json()["story_complete"] is True
    assert response.json()["ending_marker"] == PACKAGE.pacing.ending.marker
    assert PACKAGE.pacing.ending.marker in response.text


def test_staging_completed_turn_without_an_ending_has_no_marker(tmp_path, monkeypatch):
    package = PACKAGE.model_copy(update={"pacing": PACKAGE.pacing.model_copy(update={"ending": None})})
    monkeypatch.setattr(web_demo, "load_story_package", lambda _root: package)
    app = _app(tmp_path, lambda _request: "unused")
    with TestClient(app) as client:
        session = _session(client)
        state = _saved(tmp_path, session["session_id"])
        state.story_complete = True
        RuntimeStateSqliteStore(tmp_path / "sessions.sqlite").save(session["session_id"], state)
        response = client.post("/api/v1/turn", json={"session_id": session["session_id"], "player_input": "Finish."})
    assert response.status_code == 200
    assert response.json()["story_complete"] is True
    assert "ending_marker" not in response.json()


@pytest.mark.parametrize("ending", [PACKAGE.pacing.ending, None], ids=["with-ending", "without-ending"])
def test_game_break_ending_marker_requires_a_real_ending(tmp_path, monkeypatch, ending):
    package = PACKAGE.model_copy(update={"pacing": PACKAGE.pacing.model_copy(update={"ending": ending})})
    monkeypatch.setattr(web_demo, "load_story_package", lambda _root: package)
    app = _app(tmp_path, lambda _request: "unused")
    monkeypatch.setattr(
        draft_web,
        "resolve_payload",
        lambda *_args: {"segments": [], "lines": [], "story_complete": True},
    )
    with TestClient(app) as client:
        session = _session(client)
        state = _saved(tmp_path, session["session_id"])
        state.story_complete = True
        state.pending_draft = {"warning_id": "warning_1"}
        RuntimeStateSqliteStore(tmp_path / "sessions.sqlite").save(session["session_id"], state)
        response = client.post(
            "/api/v1/game-break",
            json={"session_id": session["session_id"], "warning_id": "warning_1", "decision": "proceed"},
        )
    assert response.status_code == 200
    if ending is None:
        assert "ending_marker" not in response.json()
    else:
        assert response.json()["ending_marker"] == ending.marker


def _turn_with_model_reply(tmp_path, monkeypatch, telemetry):
    if telemetry:
        monkeypatch.setenv("FREYTAG_EXPOSE_TURN_TELEMETRY", "1")
    else:
        monkeypatch.delenv("FREYTAG_EXPOSE_TURN_TELEMETRY", raising=False)
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply("Draft reply.")}] * 3)
    with TestClient(_app(tmp_path, model)) as client:
        session = _session(client)
        response = client.post("/api/v1/turn", json={"session_id": session["session_id"], "player_input": "Listen."})
    assert response.status_code == 200
    return response.json()


def test_turn_telemetry_returns_the_draft_trace_of_each_piece(monkeypatch, tmp_path):
    """A staging replay can see the model's raw reply and any refusal behind a published line."""
    trace = _turn_with_model_reply(tmp_path, monkeypatch, telemetry=True)["draft_trace"]
    assert trace
    first = trace[0]
    assert first["command"] == "Listen."
    assert first["raw_replies"]
    assert "stop" in first and "refusals" in first and "offered" in first and "matched_candidate" in first


def test_turn_payload_has_no_draft_trace_without_the_telemetry_flag(monkeypatch, tmp_path):
    assert "draft_trace" not in _turn_with_model_reply(tmp_path, monkeypatch, telemetry=False)
