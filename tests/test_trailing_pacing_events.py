"""Trailing pacing-event contracts for the scene 1A patrol."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from storygame.story_package.models import PacingEvent
from storygame.story_source.diagnostics import SourceError
from storygame.story_source.lookup import story_text
from tests.story_source.helpers import DELETE, compiled_story_copy, patch_source
from tests.story_words import sw

PACKAGE_DIR = Path(__file__).parents[1] / "data/stories/continuity-initiative"
COMMANDS = (
    "Turn on the phone.",
    "Unlock the phone.",
    "Type in the password.",
    sw("Type the password into $friend.first's phone."),
    "Turn off the phone.",
    "Greet the officer.",
    sw("Ask the officer where Dr. $friend.last is."),
    "Wait and observe.",
    "Wait and observe.",
    "Wait and observe.",
)


def _leaving_text(package: object) -> str:
    return story_text("beat:patrol_leaves_1a.say[1].text", package=package)


def _arrival_text(package: object) -> str:
    return story_text("beat:patrol_arrives_1a.say[0].text", package=package)


def _entering_text(package: object) -> str:
    return story_text("beat:patrol_enters_1a.say[0].text", package=package)


class _Response:
    def __init__(self, payload: object) -> None:
        self.payload = payload

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self) -> bytes:
        return json.dumps(self.payload).encode()


def _variant_package(tmp_path: Path, event_id: str, trailing: str, *, remove_where: bool = False) -> object:
    package_dir = compiled_story_copy(tmp_path)
    trailing_value: object = trailing if trailing == "maybe" else trailing == "true"
    patch_source(package_dir / "source", "scenes/1A.yaml", f"beats[{event_id}].trailing", trailing_value)
    if remove_where:
        patch_source(package_dir / "source", "scenes/1A.yaml", f"beats[{event_id}].where", DELETE)
    # These tests watch the world the opening request sees, so scene 1A must ask the provider.
    patch_source(package_dir / "source", "scenes/1A.yaml", "scripted_opening", False)
    return load_story_package(package_dir)


def _run_commands(monkeypatch, package: object, turns: int = 10) -> tuple[RuntimeState, list[str], list[object]]:
    state = RuntimeState.bootstrap(package)
    observations: list[str] = []

    def open_request(request, **_kwargs: object) -> _Response:
        payload = json.loads(request.data)
        if "\nTARGETS:\n" in payload.get("user", ""):
            return _Response({"narration": '{"reference": {"status": "none"}}'})
        observations.append(world_for(package, state.facts).parent("officer"))
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"The house remains quiet."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    engine = RuntimeEngine(
        state,
        CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state),
    )
    engine.opening()
    proposals: list[object] = []
    for command in COMMANDS[:turns]:
        proposals.append(engine.turn(command, clock_seconds=1))
    return state, observations, proposals


def _texts(proposal: object) -> tuple[str, ...]:
    return tuple(segment.text for segment in proposal.segments)


def test_pacing_event_trailing_defaults_to_false_control() -> None:
    package = load_story_package(PACKAGE_DIR)
    events = {event.id: event for event in package.pacing.events}
    assert all(
        events[event_id].trailing is False
        for event_id in ("officer_presses_1a", "home_search_narrows_1a", "patrol_returns_1a")
    )
    assert PacingEvent.model_fields["trailing"].default is False


def test_pacing_event_accepts_trailing_true(tmp_path: Path) -> None:
    package = _variant_package(tmp_path, "patrol_leaves_1a", "true")
    event = next(event for event in package.pacing.events if event.id == "patrol_leaves_1a")
    assert event.trailing is True


def test_pacing_event_rejects_non_boolean_trailing(tmp_path: Path) -> None:
    with pytest.raises(SourceError, match=r"(?is)trailing.*must be a boolean"):
        _variant_package(tmp_path, "patrol_leaves_1a", "maybe")


def test_trailing_departure_request_sees_pre_event_world(tmp_path: Path, monkeypatch) -> None:
    package = _variant_package(tmp_path, "patrol_leaves_1a", "true")
    _state, observations, _proposals = _run_commands(monkeypatch, package)
    assert observations[10] == "kitchen"


def test_trailing_departure_commits_and_appends_text_once(tmp_path: Path, monkeypatch) -> None:
    package = _variant_package(tmp_path, "patrol_leaves_1a", "true")
    state, _observations, proposals = _run_commands(monkeypatch, package)
    assert world_for(package, state.facts).parent("officer") == "patrol_staging"
    texts = _texts(proposals[9])
    assert texts.count(_leaving_text(package)) == 1
    assert texts[-1] == _leaving_text(package)
    assert "patrol_leaves_1a" in state.fired_event_ids


def test_trailing_departure_next_turn_sees_post_event_world(tmp_path: Path, monkeypatch) -> None:
    package = _variant_package(tmp_path, "patrol_leaves_1a", "true")
    state, observations, _proposals = _run_commands(monkeypatch, package)
    engine = RuntimeEngine(
        state,
        CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state),
    )
    engine.turn("Look at the wall calendar.", clock_seconds=1)
    assert observations[11] == "patrol_staging"


def test_non_trailing_departure_request_sees_post_event_world_control(tmp_path: Path, monkeypatch) -> None:
    package = _variant_package(tmp_path, "patrol_leaves_1a", "false", remove_where=True)
    _state, observations, proposals = _run_commands(monkeypatch, package)
    assert observations[10] == "patrol_staging"
    assert _texts(proposals[9]).count(_leaving_text(package)) == 1


def test_trailing_arrival_request_sees_pre_event_world(tmp_path: Path, monkeypatch) -> None:
    package = _variant_package(tmp_path, "patrol_enters_1a", "true")
    state, observations, proposals = _run_commands(monkeypatch, package, turns=7)
    assert observations[7] == "outside_house"
    assert world_for(package, state.facts).parent("officer") == "kitchen"
    assert _texts(proposals[5]).count(_arrival_text(package)) == 1
    assert _texts(proposals[6]).count(_entering_text(package)) == 1


def test_trailing_event_rolled_back_with_snapshot(tmp_path: Path, monkeypatch) -> None:
    package = _variant_package(tmp_path, "patrol_leaves_1a", "true")
    state, _observations, _proposals = _run_commands(monkeypatch, package, turns=9)
    engine = RuntimeEngine(
        state,
        CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state),
    )
    snapshot = state.snapshot()
    engine.turn(COMMANDS[9], clock_seconds=1)
    state.restore_snapshot(snapshot)
    assert "patrol_leaves_1a" not in state.fired_event_ids
    assert world_for(package, state.facts).parent("officer") == "kitchen"
    engine.turn(COMMANDS[9], clock_seconds=1)
    assert list(state.fired_event_ids).count("patrol_leaves_1a") == 1


def test_trailing_event_survives_snapshot_round_trip(tmp_path: Path, monkeypatch) -> None:
    package = _variant_package(tmp_path, "patrol_leaves_1a", "true")
    state, _observations, _proposals = _run_commands(monkeypatch, package)
    snapshot = state.snapshot()
    state.restore_snapshot(snapshot)
    assert "patrol_leaves_1a" in state.fired_event_ids
    assert world_for(package, state.facts).parent("officer") == "patrol_staging"
    engine = RuntimeEngine(
        state,
        CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state),
    )
    proposal = engine.turn("Look at the wall calendar.", clock_seconds=1)
    assert _texts(proposal).count(_leaving_text(package)) == 0


def test_trailing_flag_is_documented_control() -> None:
    docs = Path(__file__).parents[1] / "docs/story-authoring/pacing-and-incidents.md"
    assert "trailing" in docs.read_text()
