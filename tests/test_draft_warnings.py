from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

ROOT = Path(__file__).parents[1]


def test_protected_harm_is_held_without_warning_or_pending_draft() -> None:
    state = RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))
    world = world_for(state.package, state.facts)
    assert world.move("friend", "kitchen", by="player").ok
    harm = [{"op": "damage", "thing": sw("$friend.first"), "value": "incapacitated", "by": sw("$player.first")}]
    reply = {
        "prose": sw("$player.first knocks her out."),
        "attempt": {"about": [sw("$friend.first")], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": harm,
        "commitments": [],
        "discovery": None,
    }
    result = run_draft_line(
        state,
        sw("Knock out $friend.first."),
        FakeModel([{"kind": "draft", "piece": 1, "reply": reply}, {"kind": "draft", "piece": 1, "reply": reply}]),
    )

    assert result.records[0].stop == "piece_failure"
    assert result.records[0].warning is None
    assert state.pending_draft is None
    assert world_for(state.package, state.facts).status("friend") is None


def test_normal_turn_has_no_warning_state() -> None:
    state = RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))
    reply = {
        "prose": sw("$player.first looks around."),
        "attempt": {"about": [], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
    result = run_draft_line(state, "Look around.", FakeModel([{"kind": "draft", "piece": 1, "reply": reply}]))

    assert result.records[0].stop != "warning"
    assert state.pending_draft is None
