from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.draft_live import render_request
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]
PACKAGE = load_story_package(ROOT / "data/stories/continuity-initiative")


def _state() -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    for fact_id in ("key_evidence_recovered", "friend_warning_known"):
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    world = world_for(state.package, state.facts)
    assert world.reveal("key_evidence").ok
    assert world.move("player", "kitchen", by="player").ok
    assert world.move("key_evidence", "player", by="player").ok
    return state


def _play(state: RuntimeState, command: str, changes: list[dict]) -> None:
    reply = {
        "prose": "Claire does it.",
        "attempt": {"about": ["memory card"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": changes,
        "commitments": [],
        "discovery": None,
    }
    run_draft_line(state, command, lambda _request: json.dumps(reply))


def _request(state: RuntimeState, command: str) -> str:
    seen: list[str] = []

    def model(request):
        seen.append(render_request(request)[1])
        raise SystemExit

    with pytest.raises(SystemExit):
        run_draft_line(state, command, model)
    return seen[0]


def test_naming_the_cupboard_shows_what_is_in_it() -> None:
    request = _request(_state(), "Open the cupboard.")

    assert "- dishes." in request
    assert "- cooking pots." in request


def test_an_unnamed_cupboard_stays_out_of_the_request() -> None:
    assert "dishes" not in _request(_state(), "Call for help.")


def test_the_card_sits_in_the_cupboard_beside_the_dishes() -> None:
    state = _state()
    _play(state, "Open the cupboard.", [{"op": "state", "thing": "cupboard", "value": "open", "by": "Claire"}])
    _play(
        state,
        "Put the card in the cupboard.",
        [{"op": "place", "thing": "memory card", "to": "cupboard", "by": "Claire"}],
    )
    world = world_for(state.package, state.facts)

    dishes = next(e for e in world.entity_ids() if world.name(e) == "dishes")

    assert world.parent("key_evidence") == world.parent(dishes)


def test_a_moved_card_shows_where_it_is_and_where_it_was_once() -> None:
    state = _state()
    _play(state, "Put the card in the sink.", [{"op": "place", "thing": "memory card", "to": "sink", "by": "Claire"}])
    request = _request(state, "Where is the memory card?")
    line = next(line for line in request.split("\n") if line.startswith("- Josie's memory card."))

    assert "Place now: kitchen sink." in line
    assert "Claire first found it under the drawer of the workstation, and it was moved later." in line
    assert "Earlier place:" not in line
    assert "taped beneath the drawer" not in request


def test_the_cooled_tea_is_not_told_twice() -> None:
    beat = next(event for event in PACKAGE.pacing.events if event.id == "friend_tea_noticed_1a")

    assert "kitchen_last_hour_read" in beat.realizations[0].told_by
