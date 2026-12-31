from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.draft_wire import render_request
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]
PACKAGE = load_story_package(ROOT / "data/stories/continuity-initiative")
KITCHEN = ("kitchen counter", "kitchen sink", "kitchen stove", "kitchen cupboard", "kitchen table")
PARK = ("park lawn", "park path", "park trees", "park lamp post", "park trash can")


def _state() -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    for fact_id in ("key_evidence_recovered", "friend_warning_known"):
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    world = world_for(state.package, state.facts)
    assert world.reveal("key_evidence").ok
    assert world.move("player", "kitchen", by="player").ok
    assert world.move("key_evidence", "player", by="player").ok
    return state


def _reply(prose: str, changes: list[dict]) -> dict:
    return {
        "prose": prose,
        "attempt": {"about": ["memory card"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": changes,
        "commitments": [],
        "discovery": None,
    }


def _request(state: RuntimeState, command: str) -> str:
    seen: list[str] = []

    def model(request):
        seen.append("\n".join(render_request(request)))
        raise SystemExit

    with pytest.raises(SystemExit):
        run_draft_line(state, command, model)
    return seen[0]


def _things(request: str) -> str:
    return request[request.index("THINGS:") : request.index("PLAYER:")]


def _find(world, name: str) -> str:
    matches = [entity for entity in world.entity_ids() if world.name(entity) == name]
    assert len(matches) == 1, (name, matches)
    return matches[0]


@pytest.mark.parametrize(("area", "names"), [("kitchen", KITCHEN), ("los_angeles_park", PARK)])
def test_each_room_kind_brings_its_standard_things(area: str, names: tuple[str, ...]) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    world = world_for(state.package, state.facts)

    for name in names:
        assert world.area(_find(world, name)) == area


def test_unnamed_background_things_are_not_listed() -> None:
    request = _request(_state(), "Call for help.")

    for name in KITCHEN:
        assert name not in request


def test_a_background_thing_is_listed_when_the_command_names_it() -> None:
    things = _things(_request(_state(), "Look in the sink."))

    assert "kitchen sink" in things
    assert "kitchen stove" not in things


def test_a_used_background_thing_stays_listed_and_cannot_be_carried_off() -> None:
    state = _state()
    put = [{"op": "place", "thing": "memory card", "to": "kitchen sink", "by": "Claire"}]
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply("Claire drops the card in the sink.", put)}])
    run_draft_line(state, "Put the memory card in the sink.", model)

    world = world_for(state.package, state.facts)
    sink = _find(world, "kitchen sink")
    assert world.parent("key_evidence") == sink
    assert "kitchen sink" in _things(_request(state, "Call for help."))
    assert not world.move(sink, "player", by="player").ok
