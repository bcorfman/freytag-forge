"""The photograph and gate-code steps of 1B land on their plain commands even if the live model ignores them."""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.story_words import sw
from tests.test_draft_turn import reply

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
IGNORED = reply(sw("$player.first glances around and moves on."), attempt={"about": [], "relocates": []})


def _has(state, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


def _run(command: str, facts: tuple[str, ...], turn: int, storylet: str):
    state, _engine = scene_engine(PACKAGE, "1B", true_facts=facts, turn_index=turn)
    state.active_event_ids.add(storylet)
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": IGNORED}] * 3)
    return state, run_draft_line(state, command, model, earlier=[], line_index=1)


PHOTO_PHRASES = [
    "Show the photograph to the man.",
    "Show the photo to the stranger.",
    "Show my friend's photograph to the man.",
    "Hold up the photograph to the stranger.",
    "Hand the photograph to the man.",
]


@pytest.mark.parametrize("command", PHOTO_PHRASES)
def test_showing_the_photograph_to_the_stranger_lands(command: str) -> None:
    state, result = _run(command, ("bench_clues_recovered",), 5, "SL-1B-B")
    assert "glances around" not in result.published
    assert _has(state, "theorist_identified")
    assert _has(state, "transport_route_identified")


@pytest.mark.parametrize(
    "command",
    [
        "Ask the man about my friend.",
        sw("Ask the stranger about $friend.first."),
        sw("Question the man about $friend.first."),
    ],
)
def test_asking_about_the_friend_still_lands_on_its_own_claim(command: str) -> None:
    state, result = _run(command, ("bench_clues_recovered",), 5, "SL-1B-B")
    assert "glances around" not in result.published
    assert _has(state, "theorist_identified")


CODE_PHRASES = [
    sw("Ask $theorist.first for the gate code."),
    sw("Ask $theorist.first to open the gate."),
    sw("Tell $theorist.first to use the gate code."),
    sw("Tell $theorist.first to open the gate."),
    sw("Ask $theorist.first for the access code."),
]


@pytest.mark.parametrize("command", CODE_PHRASES)
def test_asking_the_theorist_for_the_gate_code_lands(command: str) -> None:
    state, result = _run(
        command, ("theorist_identified", "missing_may_be_alive", "bench_clues_recovered"), 6, "SL-1B-C"
    )
    assert "glances around" not in result.published
    assert _has(state, "park_pursuit_resolved")


@pytest.mark.parametrize("command", [sw("Follow $theorist.first."), "Open the gate.", "Go through the storm drain."])
def test_the_follow_forms_still_land_on_their_own_claim(command: str) -> None:
    state, result = _run(
        command, ("theorist_identified", "missing_may_be_alive", "bench_clues_recovered"), 6, "SL-1B-C"
    )
    assert "glances around" not in result.published
    assert _has(state, "park_pursuit_resolved")


@pytest.mark.parametrize("command", ["Look at the photograph.", "Examine the photograph."])
def test_looking_at_the_photograph_does_not_deliver_the_stranger_step(command: str) -> None:
    state, _result = _run(command, ("bench_clues_recovered",), 5, "SL-1B-B")
    assert not _has(state, "theorist_identified")
