from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

ROOT = Path(__file__).parents[1]
STORY_ROOT = ROOT / "data/stories/continuity-initiative"


def _state(scene: str = "3C"):
    package = load_story_package(STORY_ROOT)
    return state_from_snapshot(package, load_entry_snapshot(STORY_ROOT, scene), STORY_ROOT)


def _reply(changes: list[dict]) -> dict:
    return {
        "prose": sw("$player.first walks there with $friend.first."),
        "attempt": {"about": ["executive office"], "relocates": [sw("$player.first"), sw("$friend.first")]},
        "clarify": [],
        "additions": [],
        "changes": changes,
        "commitments": [],
        "discovery": None,
    }


def _run(state, changes):
    def model(request):
        if request.kind == "review":
            return json.dumps(
                {"answers_command": "yes", "changes_match": "yes", "discovery_met": None, "conflicts": []}
            )
        return json.dumps(_reply(changes))

    return run_draft_line(
        state,
        sw("Walk to the executive office with $friend.first."),
        model,
        repair_used=True,
    )


def _move(thing: str, destination: str = "executive office") -> dict:
    return {"op": "place", "thing": thing, "to": destination, "by": sw("$player.first")}


def test_moving_the_player_then_the_companion_commits():
    state = _state()
    result = _run(state, [_move(sw("$player.first")), _move(sw("$friend.first"))])

    assert result.records[0].refusals == []
    world = world_for(state.package, state.facts)
    assert world.parent("player") == world.resolve("executive office")
    assert world.parent("friend") == world.resolve("executive office")


def test_moving_the_companion_then_the_player_still_commits():
    state = _state()
    result = _run(state, [_move(sw("$friend.first")), _move(sw("$player.first"))])

    assert result.records[0].refusals == []
    world = world_for(state.package, state.facts)
    assert world.parent("player") == world.resolve("executive office")
    assert world.parent("friend") == world.resolve("executive office")


def test_a_companion_sent_elsewhere_after_the_player_leaves_is_still_refused():
    state = _state()
    result = _run(state, [_move(sw("$player.first")), _move(sw("$friend.first"), "maintenance network")])

    assert [refusal.code for refusal in result.records[0].refusals] == ["out_of_reach"]


def test_an_absent_person_still_cannot_be_moved():
    state = _state()
    before = world_for(state.package, state.facts).parent("player")
    result = _run(state, [_move(sw("$player.first")), _move(sw("$theorist.first"))])

    assert [refusal.code for refusal in result.records[0].refusals] == ["out_of_reach"]
    assert world_for(state.package, state.facts).parent("player") == before
