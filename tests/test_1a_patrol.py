"""Scene 1A patrol timing, grounding, and persistence contract."""

from __future__ import annotations

import json
import re
from pathlib import Path

from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from storygame.story_source.lookup import story_text
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
ARRIVAL_TEXT = story_text("beat:patrol_arrives_1a.say[0].text", package=PACKAGE)
ENTERING_TEXT = story_text("beat:patrol_enters_1a.say[0].text", package=PACKAGE)
LEAVING_TEXT = story_text("beat:patrol_leaves_1a.say[1].text", package=PACKAGE)
RETURNING_TEXT = story_text("beat:patrol_returns_1a.say[0].text", package=PACKAGE)
DEFAULT_RETURN_TEXT = story_text("beat:patrol_returns_1a.say[2].text", package=PACKAGE)


class _Response:
    def __init__(self, payload: object) -> None:
        self.payload = payload

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self) -> bytes:
        return json.dumps(self.payload).encode()


def _neutral_provider(_command: str) -> dict[str, object]:
    return {"segments": [{"kind": "narration", "text": "The house remains quiet."}]}


def _texts(proposal: object) -> tuple[str, ...]:
    return tuple(segment.text for segment in proposal.segments)


def _has_fact(state: RuntimeState, fact_id: str, value: bool) -> bool:
    expected = str(value).lower()
    return Fact(predicate=fact_id, subject="story", value=expected) in state.facts.asserted


def test_scene_1a_patrol_is_a_fact_driven_placed_timeline(monkeypatch) -> None:
    prompts: list[str] = []

    def open_request(request, **_kwargs: object) -> _Response:
        prompts.append(request.data.decode())
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"The house remains quiet."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    state = RuntimeState.bootstrap(PACKAGE)
    assert world_for(PACKAGE, state.facts).parent("officer") is None
    engine = RuntimeEngine(
        state,
        CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state),
    )
    player_text: list[str] = []

    for turn in range(1, 14):
        proposal = engine.turn("Wait and observe.")
        player_text.extend(_texts(proposal))
        if turn < 6:
            assert not re.search(r"\b(officer|patrol)\b", prompts[turn - 1], re.IGNORECASE)
            assert not any(re.search(r"\b(officer|patrol)\b", text, re.IGNORECASE) for text in _texts(proposal))

        if (
            turn < 10
            and turn not in (3, 5)
            and not any(
                f"{sw('$officer.full').split(maxsplit=1)[1]} tugs at the workstation drawer." in text
                for text in _texts(proposal)
            )
        ):
            assert not any(re.search(r"\b(back|return|again)\b", text, re.IGNORECASE) for text in _texts(proposal))

        if turn == 6:
            assert _texts(proposal).count(ARRIVAL_TEXT) == 1
            assert _has_fact(state, "patrol_on_scene", True)
            assert world_for(PACKAGE, state.facts).parent("officer") == "outside_house"
        if turn == 7:
            assert _texts(proposal).count(ENTERING_TEXT) == 1
            assert _has_fact(state, "patrol_in_house", True)
            assert world_for(PACKAGE, state.facts).parent("officer") == "kitchen"
        if turn == 10:
            assert _texts(proposal).count(LEAVING_TEXT) == 1
            assert _has_fact(state, "patrol_departed", True)
            assert _has_fact(state, "patrol_on_scene", False)
            assert _has_fact(state, "patrol_in_house", False)
            assert world_for(PACKAGE, state.facts).parent("officer") == "patrol_staging"
        if turn == 13:
            assert state.last_turn_delivery.complication_text == RETURNING_TEXT

    assert player_text.count(ARRIVAL_TEXT) == 1
    assert player_text.count(ENTERING_TEXT) == 1
    assert player_text.count(LEAVING_TEXT) == 1


def test_scene_1a_patrol_return_uses_default_without_departure() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.turn_index = 12
    state.fired_event_ids.update({"patrol_arrives_1a", "patrol_enters_1a", "patrol_leaves_1a"})
    state.facts.assert_fact(Fact(predicate="patrol_return_pressure", subject="story", value="true"))

    engine = RuntimeEngine(state, _neutral_provider)
    engine.turn("Wait and observe.")

    assert state.last_turn_delivery.complication_text == DEFAULT_RETURN_TEXT


def test_scene_1a_patrol_snapshot_restores_facts_and_placement() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    engine = RuntimeEngine(state, _neutral_provider)
    for _ in range(8):
        engine.turn("Wait and observe.")

    snapshot = state.snapshot()
    expected_facts = state.facts.asserted
    expected_parent = world_for(PACKAGE, state.facts).parent("officer")
    restored = RuntimeState.bootstrap(PACKAGE)
    restored.restore_snapshot(snapshot)

    assert restored.facts.asserted == expected_facts
    assert world_for(PACKAGE, restored.facts).parent("officer") == expected_parent == "kitchen"
