from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

ROOT = Path(__file__).parents[1]


def _state() -> RuntimeState:
    state = RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))
    world = world_for(state.package, state.facts)
    assert world.set_status("key_evidence", "destroyed").ok
    assert world.set_status("friend_phone", "destroyed").ok
    state.facts.assert_fact(Fact(predicate="off_route", subject="story", value="true"))
    return state


def _reply() -> dict:
    return {
        "prose": sw("$player.first studies the mug."),
        "attempt": {"about": ["mug of tea"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }


def test_the_story_returns_when_a_route_exists() -> None:
    state = _state()
    status = next(
        fact for fact in state.facts.asserted if fact.predicate == "wk_status" and fact.subject == "friend_phone"
    )
    state.facts.retract_fact(status)
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply()}])
    result = run_draft_line(state, "Study the mug.", model, repair_used=True)
    record = result.records[0]
    assert record.objective_changed is True
    assert record.off_route is False
    assert record.text.endswith("The story as planned can go on again.")
    assert not state.facts.matching("off_route")


def test_an_ordinary_turn_never_leaves_the_route() -> None:
    state = RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply()}])
    result = run_draft_line(state, "Study the mug.", model, repair_used=True)
    record = result.records[0]
    assert not state.facts.matching("off_route")
    assert record.off_route is False
    assert "The story as planned can no longer finish." not in record.text
