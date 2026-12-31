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


def _state(area: str = "kitchen") -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    for fact_id in ("key_evidence_recovered", "friend_warning_known"):
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    world = world_for(state.package, state.facts)
    assert world.reveal("key_evidence").ok
    assert world.move("player", area, by="player").ok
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


def _things(state: RuntimeState, command: str) -> list[str]:
    seen: list[str] = []

    def model(request):
        seen.append(render_request(request)[1])
        raise SystemExit

    with pytest.raises(SystemExit):
        run_draft_line(state, command, model)
    block = seen[0][seen[0].index("THINGS:") : seen[0].index("PLAYER:")]
    return block.split("\n")


def _line(lines: list[str], name: str) -> str:
    matches = [line for line in lines if line.startswith(f"- {name}.")]
    assert len(matches) == 1, (name, lines)
    return matches[0]


def _parent_name(state: RuntimeState) -> str:
    world = world_for(state.package, state.facts)
    return world.name(world.parent("key_evidence"))


def _put(thing_name: str) -> list[dict]:
    return [{"op": "place", "thing": "memory card", "to": thing_name, "by": "Claire"}]


@pytest.mark.parametrize(
    ("area", "short", "full"),
    [
        ("kitchen", "counter", "kitchen counter"),
        ("kitchen", "sink", "kitchen sink"),
        ("kitchen", "stove", "kitchen stove"),
        ("kitchen", "table", "kitchen table"),
        ("los_angeles_park", "lawn", "park lawn"),
        ("los_angeles_park", "path", "park path"),
    ],
)
def test_the_narrator_may_use_the_short_name_of_a_background_thing(area: str, short: str, full: str) -> None:
    state = _state(area)

    _play(state, f"Put the memory card on the {short}.", _put(short))

    assert _parent_name(state) == full


def test_a_short_name_from_another_room_is_not_accepted() -> None:
    state = _state("los_angeles_park")

    _play(state, "Put the memory card in the sink.", _put("sink"))

    assert world_for(state.package, state.facts).holder("key_evidence") == "player"


def test_the_cupboard_is_described_as_holding_things() -> None:
    line = _line(_things(_state(), "Put the memory card in the cupboard."), "kitchen cupboard")

    assert "can be put inside it" in line


def test_a_thing_shut_in_the_cupboard_stays_listed_and_can_be_taken_back() -> None:
    state = _state()

    def cupboard_state(value):
        return [{"op": "state", "thing": "cupboard", "value": value, "by": "Claire"}]

    _play(state, "Open the cupboard.", cupboard_state("open"))
    _play(state, "Put the memory card in the cupboard.", _put("cupboard"))
    assert _parent_name(state) == "kitchen cupboard"
    _play(state, "Close the cupboard.", cupboard_state("closed"))

    lines = _things(state, "Where is the memory card?")

    assert "State: closed." in _line(lines, "kitchen cupboard")
    assert "kitchen cupboard" in _line(lines, "Josie's memory card")

    _play(state, "Take the memory card.", _put("Claire"))

    assert world_for(state.package, state.facts).holder("key_evidence") == "player"
