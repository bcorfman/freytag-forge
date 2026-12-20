from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.capture import WorldCapture, build_capture_provider
from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.facts import Fact
from storygame.runtime.knowledge import knowledge_guards_for
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


@pytest.fixture(autouse=True)
def fake_worker_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "https://worker.example")


def _prompt(state: RuntimeState, command: str, monkeypatch: pytest.MonkeyPatch) -> str:
    provider = build_capture_provider(state)
    provider.observe_automatically = True
    captured: list[str] = []

    # Confirmed from prepare_turn and _set_observation_request: this smallest
    # referral reply fills _referred_names, which makes the workstation the
    # observation focus in the real capture flow.
    provider._request_item_facts = lambda _payload: {"refers": ["workstation"], "same_as": {}}
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request_item_facts",
        lambda _provider, _payload: provider._request_item_facts(_payload),
    )

    def dispatch(_system: str, user: dict[str, object]) -> dict[str, object]:
        captured.append(provider._section_user_prompt(user))
        return {"segments": [], "selected_knowledge_ids": []}

    provider._dispatch = dispatch

    def ask(_state: object, questions: dict[str, object]) -> dict[str, dict[str, float]]:
        return {key: {"noul": 1.0 if key.split(":", 1)[0] == "sits_at_thing" else 0.0} for key in questions}

    capture = WorldCapture(provider, ask)
    capture.before_turn(command)
    assert provider._referred_names == ["workstation"]
    assert provider.observation_request is not None
    assert provider.observation_request.focus == "friend_workstation"
    provider(command)
    assert captured
    return captured[-1]


def _earn_drawer_markings(state: RuntimeState) -> None:
    knowledge = PACKAGE.knowledge_indexes.by_id["k_sl_1a_m_r1"]
    for effect in knowledge.establishes:
        state.facts.assert_fact(Fact(predicate=effect.fact_id, subject="story", value=str(effect.value).lower()))
    assert "k_sl_1a_m_r1" in knowledge_guards_for(state).earned_ids


def _show_these_line(prompt: str) -> str:
    return next(line for line in prompt.splitlines() if line.startswith("- Show these in your reply:"))


def test_sit_prompt_hides_unearned_drawer_markings_but_keeps_mug(monkeypatch: pytest.MonkeyPatch) -> None:
    prompt = _prompt(RuntimeState.bootstrap(PACKAGE), "Sit down at the workstation.", monkeypatch)

    assert "drawer markings" not in prompt
    assert "- mug of tea." in prompt
    assert "mug of tea" in _show_these_line(prompt)


def test_look_prompt_hides_unearned_drawer_markings(monkeypatch: pytest.MonkeyPatch) -> None:
    prompt = _prompt(RuntimeState.bootstrap(PACKAGE), "Look at the workstation.", monkeypatch)

    assert "drawer markings" not in prompt


def test_look_prompt_restores_earned_drawer_markings(monkeypatch: pytest.MonkeyPatch) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    _earn_drawer_markings(state)

    prompt = _prompt(state, "Look at the workstation.", monkeypatch)

    assert "drawer markings" in prompt
    assert "drawer markings" in _show_these_line(prompt)


@pytest.mark.parametrize("earned", (False, True))
def test_mug_of_tea_remains_required_before_and_after_markings_knowledge(
    earned: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    if earned:
        _earn_drawer_markings(state)

    prompt = _prompt(state, "Look at the workstation.", monkeypatch)

    assert "mug of tea" in _show_these_line(prompt)
