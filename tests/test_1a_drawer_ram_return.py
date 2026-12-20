"""Scene 1A drawer-ram witness and return timing contracts."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from storygame.story_source.lookup import story_text

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
GAP_FACT = "drawer_gap_pointed_out"
RAM_FACT = "officer_rammed_drawer"
WITNESSED_FACT = "drawer_ram_witnessed"
PATROL_FACT = "patrol_in_house"
RAM_TEXT = story_text("beat:officer_rams_drawer_1a.say[0].text", package=PACKAGE)
RAM_ELSEWHERE_TEXT = story_text("beat:officer_rams_drawer_1a.say[0].elsewhere", package=PACKAGE)
RETURN_IN_HOUSE_TEXT = story_text("beat:drawer_gap_found_on_return_1a.say[0].text", package=PACKAGE)
RETURN_AFTER_PATROL_TEXT = story_text("beat:drawer_gap_found_on_return_1a.say[1].text", package=PACKAGE)
COMMANDS = (
    "Turn on the phone.",
    "Unlock the phone.",
    "Type in the password.",
    "Type the password into Michelle's phone.",
    "Turn off the phone.",
    "Greet the officer.",
    "Ask the officer where Dr. McGehee is.",
)


class _Response:
    def __init__(self, payload: object) -> None:
        self.payload = payload

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self) -> bytes:
        return json.dumps(self.payload).encode()


def _texts(proposal: object) -> tuple[str, ...]:
    return tuple(segment.text for segment in proposal.segments)


def _has_fact(state: RuntimeState, fact_id: str, value: bool) -> bool:
    return Fact(predicate=fact_id, subject="story", value=str(value).lower()) in state.facts.asserted


def _run_scene_1a(
    monkeypatch: pytest.MonkeyPatch,
    *,
    away_turns: set[int] | None = None,
    gap_found: bool = False,
    through_turn: int = 12,
) -> tuple[RuntimeState, list[object]]:
    if away_turns is None:
        away_turns = set()
    state = RuntimeState.bootstrap(PACKAGE)
    if gap_found:
        state.facts.assert_fact(Fact(predicate=GAP_FACT, subject="story", value="true"))

    def open_request(_request, **_kwargs: object) -> _Response:
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"The house remains quiet."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    engine = RuntimeEngine(
        state,
        CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state),
    )
    engine.narration_validator.validate = lambda *_args, **_kwargs: None
    engine.opening()

    proposals: list[object] = []
    commands = (*COMMANDS, *("Wait and observe." for _ in range(through_turn - len(COMMANDS))))
    for turn, command in enumerate(commands, start=1):
        if turn in away_turns:
            result = world_for(PACKAGE, state.facts).place(PACKAGE.world.protagonist_id, "back_hall")
        else:
            result = world_for(PACKAGE, state.facts).place(PACKAGE.world.protagonist_id, "kitchen")
        assert result.ok
        proposals.append(engine.turn(command, clock_seconds=1))
    return state, proposals


def test_drawer_ram_elsewhere_text_when_kristin_is_away(monkeypatch: pytest.MonkeyPatch) -> None:
    state, proposals = _run_scene_1a(monkeypatch, away_turns={8}, through_turn=8)
    turn_eight_text = _texts(proposals[7])

    assert turn_eight_text[-1] == RAM_ELSEWHERE_TEXT
    assert RAM_TEXT not in turn_eight_text
    assert _has_fact(state, GAP_FACT, True)
    assert _has_fact(state, RAM_FACT, True)
    assert not _has_fact(state, WITNESSED_FACT, True)


def test_drawer_gap_is_found_once_when_kristin_returns_while_patrol_is_present(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    state, proposals = _run_scene_1a(monkeypatch, away_turns={8, 9}, through_turn=11)
    turn_ten_text = _texts(proposals[9])
    return_text = RETURN_IN_HOUSE_TEXT if _has_fact(state, PATROL_FACT, True) else RETURN_AFTER_PATROL_TEXT

    assert turn_ten_text.count(return_text) == 1
    assert _texts(proposals[10]).count(return_text) == 0
    assert _has_fact(state, RAM_FACT, True)
    assert _has_fact(state, WITNESSED_FACT, True)


def test_drawer_gap_return_uses_plain_text_after_patrol_leaves(monkeypatch: pytest.MonkeyPatch) -> None:
    state, proposals = _run_scene_1a(monkeypatch, away_turns={8, 9, 10, 11}, through_turn=12)
    delivered = tuple(text for proposal in proposals for text in _texts(proposal))

    assert delivered.count(RETURN_AFTER_PATROL_TEXT) == 1
    assert RETURN_IN_HOUSE_TEXT not in delivered
    assert _has_fact(state, PATROL_FACT, False)
    assert _has_fact(state, RAM_FACT, True)
    assert _has_fact(state, WITNESSED_FACT, True)


def test_drawer_ram_is_witnessed_when_kristin_stays_in_the_kitchen(monkeypatch: pytest.MonkeyPatch) -> None:
    state, proposals = _run_scene_1a(monkeypatch, through_turn=12)
    delivered = tuple(text for proposal in proposals for text in _texts(proposal))

    assert _texts(proposals[7]).count(RAM_TEXT) == 1
    assert _has_fact(state, RAM_FACT, True)
    assert _has_fact(state, WITNESSED_FACT, True)
    assert RETURN_IN_HOUSE_TEXT not in delivered
    assert RETURN_AFTER_PATROL_TEXT not in delivered


def test_existing_gap_prevents_drawer_ram_and_return_text(monkeypatch: pytest.MonkeyPatch) -> None:
    state, proposals = _run_scene_1a(monkeypatch, gap_found=True, through_turn=12)
    delivered = tuple(text for proposal in proposals for text in _texts(proposal))

    assert _has_fact(state, GAP_FACT, True)
    assert not _has_fact(state, RAM_FACT, True)
    assert not _has_fact(state, WITNESSED_FACT, True)
    assert RAM_TEXT not in delivered
    assert RETURN_IN_HOUSE_TEXT not in delivered
    assert RETURN_AFTER_PATROL_TEXT not in delivered
