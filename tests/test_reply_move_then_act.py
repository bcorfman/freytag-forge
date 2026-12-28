"""A reply that moves $player.first and then acts on something there is checked as the player would live it."""

from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
REVIEW = json.dumps({"discovery_met": "yes", "answers_command": "yes", "changes_match": "yes", "conflicts": []})
PROSE = sw(
    "$player.first walks toward the house and heads for the kitchen, where she expects to find the reading glasses."
)
MOVE = {"op": "place", "thing": sw("$player.first"), "to": "kitchen", "by": sw("$player.first")}
TAKE = {
    "op": "place",
    "thing": sw("$friend.first's reading glasses"),
    "to": sw("$player.first"),
    "by": sw("$player.first"),
}


def _play(changes: list[dict]):
    facts = ("patrol_departed", "officer_entered_house", "home_search_window_narrowing")
    state, engine = scene_engine(PACKAGE, "1A", true_facts=facts, turn_index=11)
    assert world_for(PACKAGE, state.facts).move("player", "side_yard").ok
    state.fired_event_ids |= {e.id for e in PACKAGE.pacing.events if e.scene_id == "1A" and (e.at_turn or 0) < 12}
    for knowledge_id in ("k_sl_1a_a_r1", "k_sl_1a_b_r1"):
        state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject=knowledge_id, value="true"))

    def model(request):
        if request.kind == "review":
            return REVIEW
        return json.dumps(
            {
                "prose": PROSE,
                "attempt": {"about": [], "relocates": []},
                "clarify": [],
                "additions": [],
                "changes": changes,
                "commitments": [],
                "discovery": None,
            }
        )

    result = run_draft_line(state, sw("Pick up $friend.first's reading glasses."), model, earlier=[])
    return state, result


def _refusal_codes(result) -> set[str]:
    return {item.code for record in result.records for item in record.refusals}


def test_a_move_then_a_take_in_the_new_place_both_land() -> None:
    state, result = _play([MOVE, TAKE])

    world = world_for(PACKAGE, state.facts)
    assert world.parent("friend_reading_glasses") == "player"
    assert "name_not_available" not in _refusal_codes(result)
    assert "Something clatters at the workstation" in result.published
    assert "goes back in" not in result.published


def test_the_same_take_without_the_move_is_still_refused() -> None:
    state, result = _play([TAKE])

    assert world_for(PACKAGE, state.facts).parent("friend_reading_glasses") != "player"
    assert "name_not_available" in _refusal_codes(result)


def test_a_take_before_the_move_is_still_refused() -> None:
    state, result = _play([TAKE, MOVE])

    assert world_for(PACKAGE, state.facts).parent("friend_reading_glasses") != "player"
    assert "name_not_available" in _refusal_codes(result)
