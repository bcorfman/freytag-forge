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
PACKAGE = load_story_package(ROOT / "data/stories/continuity-initiative")
HOLD = "starts to, then stops"
PACKAGE_OBJECTIVE_1A = next(
    scene.metadata.objective for scene in PACKAGE.scenes if scene.metadata.scene_id == "1A"
)


def _state() -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    for fact_id in ("key_evidence_recovered", "friend_warning_known"):
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    world = world_for(state.package, state.facts)
    assert world.reveal("key_evidence").ok
    assert world.move("key_evidence", "player", by="player").ok
    assert world.move("player", "kitchen", by="player").ok
    assert world.move("officer", "kitchen", by="player").ok
    return state


def _reply(prose: str, changes: list[dict]) -> dict:
    return {
        "prose": sw(prose),
        "attempt": {"about": ["memory card"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": changes,
        "commitments": [],
        "discovery": None,
    }


SNAP = [{"op": "damage", "thing": "memory card", "value": "destroyed", "by": sw("$player.first")}]


def _model(*replies: dict) -> FakeModel:
    return FakeModel([{"kind": "draft", "piece": 1, "reply": reply} for reply in replies])


def _card_is_whole(state: RuntimeState) -> bool:
    world = world_for(state.package, state.facts)
    return world.holder("key_evidence") == "player" and world.status("key_evidence") != "destroyed"


def test_breaking_a_needed_thing_is_held_and_the_repair_writes_the_stop() -> None:
    state = _state()
    stop = "$player.first begins to bend the card, and stops. It is her only way to find $friend.first."
    model = _model(_reply("$player.first snaps the card.", SNAP), _reply(stop, []))

    result = run_draft_line(state, "Snap the memory card in half.", model)

    assert sw(stop) in result.published
    assert "snaps the card" not in result.published
    assert "Continue, or go back?" not in result.published
    assert state.pending_draft is None
    assert _card_is_whole(state)
    repair = str(model.requests[1].payload)
    assert PACKAGE_OBJECTIVE_1A in repair


def test_a_second_break_gets_the_engine_line_and_no_third_call() -> None:
    state = _state()
    model = _model(_reply("$player.first snaps the card.", SNAP), _reply("$player.first snaps the card.", SNAP))

    result = run_draft_line(state, "Snap the memory card in half.", model)

    assert HOLD in result.published
    assert "snaps the card" not in result.published
    assert "was not done" not in result.published
    assert len(model.requests) == 2
    assert _card_is_whole(state)


def test_harming_a_needed_person_is_held() -> None:
    state = _state()
    assert world_for(state.package, state.facts).move("friend", "kitchen", by="player").ok
    harm = [{"op": "damage", "thing": sw("$friend.first"), "value": "incapacitated", "by": sw("$player.first")}]
    model = _model(_reply("$player.first knocks her out.", harm), _reply("$player.first knocks her out.", harm))

    result = run_draft_line(state, sw("Knock out $friend.first."), model)

    assert HOLD in result.published
    assert state.pending_draft is None
    assert world_for(state.package, state.facts).status("friend") != "incapacitated"


def test_handing_the_card_to_the_officer_happens_at_once() -> None:
    state = _state()
    give = [{"op": "place", "thing": "memory card", "to": "officer", "by": sw("$player.first")}]
    model = _model(_reply("$player.first gives the memory card to the officer.", give))

    result = run_draft_line(state, "Give the memory card to the officer.", model)

    assert "gives the memory card" in result.published
    assert "Continue, or go back?" not in result.published
    assert state.pending_draft is None
    assert world_for(state.package, state.facts).holder("key_evidence") == "officer"
    assert Fact(predicate="card_handed_over", subject="story", value="true") in state.facts.asserted
