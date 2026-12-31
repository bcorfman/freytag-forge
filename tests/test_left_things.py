from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _state() -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="friend_warning_known", subject="story", value="true"))
    world = world_for(state.package, state.facts)
    assert world.reveal("key_evidence").ok
    assert world.move("key_evidence", "player", by="player").ok
    assert world.move("player", "kitchen", by="player").ok
    return state


def _reply(prose: str, *, changes=(), discovery=None) -> dict:
    return {
        "prose": sw(prose),
        "attempt": {"about": ["workstation"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": list(changes),
        "commitments": [],
        "discovery": discovery,
    }


def test_replaced_reply_names_left_thing() -> None:
    state = _state()
    drop = _reply(
        "$player.first sets the memory card down.",
        changes=[{"op": "place", "thing": "memory card", "to": "workstation", "by": sw("$player.first")}],
    )
    drop_result = run_draft_line(
        state,
        "Drop the memory card on the workstation.",
        FakeModel([{"kind": "draft", "piece": 1, "reply": drop}]),
    )
    assert "sets the memory card" in drop_result.published

    look = _reply("The workstation waits in the quiet kitchen.", discovery="o:k_sl_1a_g_r1")
    result = run_draft_line(
        state,
        "Look at the workstation.",
        FakeModel(
            [
                {"kind": "draft", "piece": 1, "reply": look},
                {"kind": "review", "piece": 1, "reply": {"discovery_met": "yes"}},
            ]
        ),
    )

    assert "Josie's memory card is still at the workstation." in result.published


def test_untouched_thing_is_not_named() -> None:
    state = _state()
    world = world_for(state.package, state.facts)
    initial = world_for(state.package, RuntimeState.bootstrap(state.package).facts)

    assert world.left_things_on_named_places("Look at the workstation.", initial, "player") == ()


def test_already_named_thing_is_not_repeated() -> None:
    state = _state()
    world = world_for(state.package, state.facts)
    assert world.move("key_evidence", "friend_workstation", by="player").ok
    initial = world_for(state.package, RuntimeState.bootstrap(state.package).facts)

    assert (
        world.left_things_on_named_places("Look at the workstation.", initial, "player", "The memory card is here.")
        == ()
    )
