from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import apply_world_effects, world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw, sw_data

ROOT = Path(__file__).parents[1]
CASES = {case["id"]: case for case in sw_data(json.loads((ROOT / "tests/fixtures/draft_turn/cases.json").read_text()))}


def _state() -> RuntimeState:
    return RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))


def _review() -> dict:
    return {"answers_command": "yes", "changes_match": "yes", "discovery_met": None, "conflicts": []}


def test_harm_by_someone_else_is_repaired() -> None:
    case = CASES["T31"]
    state = _state()
    assert world_for(state.package, state.facts).move("friend", "kitchen", by="player").ok
    result = run_draft_line(state, case["line"], FakeModel(case["calls"]))

    record = result.records[0]
    assert [item.code for item in record.refusals] == ["protected_harm_not_by_player"]
    assert record.refusals[0].fields == ["changes.0"]
    assert record.repair.reasons == ["protected_harm_not_by_player"]
    assert world_for(state.package, state.facts).status("friend") is None
    assert "faints" not in result.published


def test_harm_by_a_new_person_is_someone_else() -> None:
    state = _state()
    assert world_for(state.package, state.facts).move("friend", "kitchen", by="player").ok
    draft = {
        "prose": sw("A stranger strikes $friend.first."),
        "attempt": {"about": [sw("$friend.first")], "relocates": []},
        "clarify": [],
        "additions": [
            {
                "ref": "new1",
                "name": "stranger",
                "kind": "character",
                "parent": "kitchen",
                "description": "A stranger.",
                "role": "scenery",
                "person": {"part": "A stranger.", "motivation": "Wants to help."},
            }
        ],
        "changes": [{"op": "status", "thing": sw("$friend.first"), "value": "incapacitated", "by": "new1"}],
        "commitments": [],
        "discovery": None,
    }
    repair = {
        "prose": sw("The stranger leaves $friend.first alone."),
        "attempt": {"about": [sw("$friend.first")], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
    result = run_draft_line(
        state,
        sw("Strike $friend.first."),
        FakeModel(
            [
                {"kind": "draft", "piece": 1, "reply": draft},
                {"kind": "draft", "piece": 1, "reply": repair},
            ]
        ),
    )

    record = result.records[0]
    assert [item.code for item in record.refusals] == ["protected_harm_not_by_player"]
    assert record.refusals[0].fields == ["changes.0"]
    assert record.repair.reasons == ["protected_harm_not_by_player"]
    assert world_for(state.package, state.facts).status("friend") is None


def test_player_harm_and_lost_needs_wait_for_the_warning() -> None:
    case = CASES["T30"]
    state = _state()
    state.facts.assert_fact(Fact(predicate="patrol_on_scene", subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="patrol_in_house", subject="story", value="true"))
    apply_world_effects(state.package, state.facts)
    assert Fact(predicate="patrol_on_scene", subject="story", value="true") in state.facts.asserted
    assert Fact(predicate="patrol_in_house", subject="story", value="true") in state.facts.asserted
    result = run_draft_line(
        state,
        case["line"],
        FakeModel([*case["calls"], {"kind": "review", "piece": 1, "reply": _review()}]),
    )

    assert result.records[0].stop is None
    assert world_for(state.package, state.facts).status("officer") == "incapacitated"


def test_changes_that_touch_a_need_or_a_listed_one_are_reviewed() -> None:
    state = _state()
    world = world_for(state.package, state.facts)
    assert world.move("friend", "kitchen", by="player").ok
    reply = {
        "prose": sw("$player.first destroys the phone and strikes $friend.first."),
        "attempt": {"about": [sw("$friend.first"), sw("$friend.first's phone")], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [
            {"op": "status", "thing": sw("$friend.first's phone"), "value": "destroyed", "by": sw("$player.first")},
            {"op": "status", "thing": sw("$friend.first"), "value": "incapacitated", "by": sw("$player.first")},
        ],
        "commitments": [],
        "discovery": None,
    }
    result = run_draft_line(
        state,
        "Destroy the phone.",
        FakeModel(
            [
                {"kind": "draft", "piece": 1, "reply": reply},
                {"kind": "review", "piece": 1, "reply": _review()},
            ]
        ),
        repair_used=True,
    )

    record = result.records[0]
    assert [call.kind for call in record.model_calls] == ["draft", "review"]
    assert record.review.required_because == ["dependency_touched", "protected_touched"]
    assert [item.code for item in record.refusals] == []
    assert record.stop == "warning"
    assert record.line_restored is False
    assert len(record.changes) == 2
    assert world_for(state.package, state.facts).status("friend") is None


def test_a_story_event_at_the_start_of_the_turn_does_not_warn(monkeypatch: pytest.MonkeyPatch) -> None:
    state = _state()
    world = world_for(state.package, state.facts)
    assert world.set_status("friend_phone", "destroyed").ok
    assert world.reveal("key_evidence").ok
    assert world.move("key_evidence", "player", by="player").ok

    original_activate_pacing = RuntimeEngine._activate_pacing
    activated = False

    def activate_pacing(self, **kwargs):
        nonlocal activated
        original_activate_pacing(self, **kwargs)
        if not activated:
            activated = True
            assert world_for(self.state.package, self.state.facts).set_status("key_evidence", "destroyed").ok

    monkeypatch.setattr(RuntimeEngine, "_activate_pacing", activate_pacing)
    result = run_draft_line(
        state,
        "Look around.",
        FakeModel(
            [
                {
                    "kind": "draft",
                    "piece": 1,
                    "reply": {
                        "prose": sw("$player.first looks around."),
                        "attempt": {"about": [], "relocates": []},
                        "clarify": [],
                        "additions": [],
                        "changes": [],
                        "commitments": [],
                        "discovery": None,
                    },
                }
            ]
        ),
        repair_used=True,
    )

    assert result.records[0].stop is None
    assert result.records[0].line_restored is False
