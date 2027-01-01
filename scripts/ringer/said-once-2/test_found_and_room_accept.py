"""Acceptance: a moved thing's history reads in time order, and containers say they have room."""

import contextlib
import copy
import json
from pathlib import Path

from storygame.runtime.draft_live import render_request
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import apply_world_effects, world_for
from storygame.story_package.loader import load_story_package

STORY = Path(__file__).resolve().parents[1] / "data" / "stories" / "continuity-initiative"


def _kitchen():
    state = RuntimeState.bootstrap(load_story_package(STORY))
    for fact in ("key_evidence_recovered", "friend_warning_known"):
        state.facts.assert_fact(Fact(predicate=fact, subject="story", value="true"))
    apply_world_effects(state.package, state.facts)
    world = world_for(state.package, state.facts)
    assert world.reveal("key_evidence").ok
    assert world.move("player", "kitchen", by="player").ok
    assert world.move("key_evidence", "player", by="player").ok
    return state


def _request(state, command):
    seen = []

    def model(request):
        seen.append(render_request(request)[1])
        raise SystemExit

    with contextlib.suppress(SystemExit):
        run_draft_line(copy.deepcopy(state), command, model)
    return seen[0]


def _line(text, start):
    return next(line for line in text.splitlines() if line.startswith(start))


def _play(state, command, change):
    reply = {
        "prose": "Claire does it.",
        "attempt": {"about": [], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [change],
        "commitments": [],
        "discovery": None,
    }
    run_draft_line(state, command, lambda request: json.dumps(reply))


def test_a_hidden_thing_that_was_moved_says_where_it_was_first_found():
    state = _kitchen()
    held = _line(_request(state, "Where is the memory card?"), "- Josie's memory card.")
    assert "Claire first found it under the drawer of the workstation, and it was moved later." in held
    assert "Held by: Claire" in held

    world = world_for(state.package, state.facts)
    assert world.move("key_evidence", "kitchen", by="player").ok
    left = _line(_request(state, "Where is the memory card?"), "- Josie's memory card.")
    assert left.startswith(
        "- Josie's memory card. Claire first found it under the drawer of the workstation, and it was moved later. "
        "Place now: Josie's kitchen."
    )
    assert "Earlier place" not in left


def test_a_thing_that_was_never_hidden_is_not_called_found():
    state = _kitchen()
    _play(state, "Take the mug of tea.", {"op": "place", "thing": "mug of tea", "to": "Claire", "by": "Claire"})
    line = _line(_request(state, "Where is the mug of tea?"), "- mug of tea.")
    assert "It was first on the workstation and was moved later." in line
    assert "found" not in line


def test_a_container_says_it_has_room():
    line = _line(_request(_kitchen(), "Open the cupboard."), "- kitchen cupboard.")
    assert "Things can be put inside it, and it has room." in line
