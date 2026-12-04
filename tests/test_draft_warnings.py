from __future__ import annotations

from copy import deepcopy
from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_pending import resolve_draft_warning
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.persistence import RuntimeStateSqliteStore
from storygame.runtime.state import RuntimeState, RuntimeStateError
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

ROOT = Path(__file__).parents[1]


def _state() -> RuntimeState:
    state = RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))
    assert world_for(state.package, state.facts).move("friend", "kitchen", by="player").ok
    return state


def _state_without_warning() -> RuntimeState:
    package = load_story_package(ROOT / "data/stories/continuity-initiative")
    pacing = package.pacing.model_copy(
        update={
            "transitions": tuple(
                transition.model_copy(update={"required_dependencies": ()}) for transition in package.pacing.transitions
            )
        }
    )
    package = package.model_copy(
        update={"pacing": pacing, "world": package.world.model_copy(update={"protected_entities": ()})}
    )
    state = RuntimeState.bootstrap(package)
    assert world_for(state.package, state.facts).move("friend", "kitchen", by="player").ok
    return state


def _model() -> FakeModel:
    return FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": {
                    "prose": sw("$player.first knocks $friend.first out."),
                    "attempt": {"about": [sw("$friend.first")], "relocates": []},
                    "clarify": [],
                    "additions": [],
                    "changes": [
                        {
                            "op": "status",
                            "thing": sw("$friend.first"),
                            "value": "incapacitated",
                            "by": sw("$player.first"),
                        }
                    ],
                    "commitments": [],
                    "discovery": None,
                },
            },
            {
                "kind": "review",
                "piece": 1,
                "reply": {"answers_command": "yes", "changes_match": "yes", "discovery_met": None, "conflicts": []},
            },
        ]
    )


def _about_back_door_model() -> FakeModel:
    return FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": {
                    "prose": sw("$player.first knocks $friend.first out."),
                    "attempt": {"about": ["back door"], "relocates": []},
                    "clarify": [],
                    "additions": [],
                    "changes": [
                        {
                            "op": "status",
                            "thing": sw("$friend.first"),
                            "value": "incapacitated",
                            "by": sw("$player.first"),
                        }
                    ],
                    "commitments": [],
                    "discovery": None,
                },
            },
            {
                "kind": "review",
                "piece": 1,
                "reply": {"answers_command": "yes", "changes_match": "yes", "discovery_met": None, "conflicts": []},
            },
        ]
    )


def test_a_warning_waits_and_survives_save_and_load(tmp_path) -> None:
    state = _state()
    result = run_draft_line(state, sw("Knock out $friend.first."), _model(), repair_used=True)
    assert result.records[0].stop == "warning"
    assert state.pending_draft is not None
    assert world_for(state.package, state.facts).status("friend") is None
    store = RuntimeStateSqliteStore(tmp_path / "warning.sqlite")
    store.save("warning", state)
    loaded = store.load("warning", state.package)
    assert loaded.pending_draft is not None
    with pytest.raises(RuntimeStateError):
        loaded.require_turn_allowed()


def test_continue_adopts_the_saved_candidate() -> None:
    state = _state()
    run_draft_line(state, sw("Knock out $friend.first."), _model(), repair_used=True)
    result = resolve_draft_warning(state, "continue")
    assert state.pending_draft is None
    assert world_for(state.package, state.facts).status("friend") == "incapacitated"
    assert result.records[0].outcome == "committed"
    assert result.records[0].warning.choice == "continue"


def test_the_continued_record_matches_the_unwarned_one() -> None:
    warned = _state()
    run_draft_line(warned, sw("Knock out $friend.first."), _about_back_door_model(), repair_used=True)
    continued = resolve_draft_warning(warned, "continue").records[0].model_dump(mode="json")

    unwarned = _state_without_warning()
    ordinary = (
        run_draft_line(unwarned, sw("Knock out $friend.first."), _about_back_door_model(), repair_used=True)
        .records[0]
        .model_dump(mode="json")
    )

    allowed = {"stop", "warning", "game_break", "review", "raw_replies", "model_calls"}
    assert {key: value for key, value in continued.items() if key not in allowed} == {
        key: value for key, value in ordinary.items() if key not in allowed
    }


def test_go_back_restores_everything() -> None:
    state = _state()
    before = deepcopy(state.model_dump(mode="json", exclude={"package", "pending_draft", "draft_log"}))
    run_draft_line(state, sw("Knock out $friend.first."), _model(), repair_used=True)
    result = resolve_draft_warning(state, "go_back")
    assert state.pending_draft is None
    after = state.model_dump(mode="json", exclude={"package", "pending_draft", "draft_log"})
    assert {tuple(item.items()) for item in after["facts"]["asserted"]} == {
        tuple(item.items()) for item in before["facts"]["asserted"]
    }
    assert {key: value for key, value in after.items() if key != "facts"} == {
        key: value for key, value in before.items() if key != "facts"
    }
    assert result.published == sw("$player.first holds back, and that is not done.")


def test_no_route_left_is_recorded_off_route() -> None:
    state = _state()
    run_draft_line(state, sw("Knock out $friend.first."), _model(), repair_used=True)
    state.pending_draft["route_remained"] = False
    result = resolve_draft_warning(state, "continue")
    assert result.records[0].off_route is True
    assert Fact(predicate="off_route", subject="story", value="true") in state.facts.asserted
