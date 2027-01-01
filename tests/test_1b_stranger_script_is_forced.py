"""Hearing the stranger mouth the loudspeaker's words lands on its plain commands even if the live model ignores them.

Replay 18 and 19 (1B): "Listen to the loudspeaker." and "Watch the stranger." never delivered the stranger's lines,
so the later "Not a tape" payoff in 2B had no setup.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.story_words import sw
from tests.test_draft_turn import reply

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
IGNORED = reply(sw("$player.first glances around and moves on."), attempt={"about": [], "relocates": []})


def _has(state, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


def _run(command: str, facts: tuple[str, ...] = (), turn: int = 1):
    state, _engine = scene_engine(PACKAGE, "1B", true_facts=facts, turn_index=turn)
    state.active_event_ids.add("SL-1B-G")
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": IGNORED}] * 3)
    return state, run_draft_line(state, command, model, earlier=[], line_index=1)


@pytest.mark.parametrize(
    "command",
    [
        "Listen to the loudspeaker.",
        "Listen to the broadcast.",
        "Watch the man.",
        "Watch the stranger.",
        "Watch the man while the broadcast plays.",
        "Look at the man across the path.",
    ],
)
def test_listening_or_watching_lands_the_stranger_mouthing_the_words(command: str) -> None:
    state, result = _run(command)
    assert "glances around" not in result.published
    assert "says it along with the speaker, under his breath, a half-beat ahead" in result.published
    assert _has(state, "stranger_knows_script")
    assert _has(state, "loop_voice_heard")


@pytest.mark.parametrize("command", ["Listen to the loudspeaker.", "Watch the man."])
def test_once_he_is_identified_the_recital_uses_his_name_and_prints_once(command: str) -> None:
    state, result = _run(command, ("theorist_identified",))
    assert result.published.count("says it along with the speaker, under his breath, a half-beat ahead") == 1
    assert sw("$theorist.first says it along") in result.published
    assert "the man by the service path" not in result.published
    assert _has(state, "stranger_knows_script")


def test_earning_the_recital_on_the_first_turn_replaces_the_timed_one() -> None:
    state, result = _run("Listen to the loudspeaker.", turn=0)
    assert result.published.count("starts the emergency statement again") == 1
    assert "statement_at_park_1b" not in state.fired_event_ids


@pytest.mark.parametrize("prose", ["listens to the loudspeaker", "looks out at the loudspeaker on the corner pole"])
def test_the_narrator_may_name_the_street_loudspeaker_after_the_broadcast(prose: str) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.turn_index = 2
    state.fired_event_ids.add("statement_on_street_1a")
    told = reply(sw(f"$player.first {prose}."), attempt={"about": [], "relocates": []})
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": told}])
    result = run_draft_line(state, "Listen to the loudspeaker.", model, earlier=[], line_index=1)
    assert told["prose"] in result.published
    assert world_for(PACKAGE, state.facts).parent("street_loudspeaker") == "outside_house"
