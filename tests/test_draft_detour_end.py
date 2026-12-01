from __future__ import annotations

from copy import deepcopy
from pathlib import Path

from factory.draft_fake_model import FakeModel
from storygame.runtime.draft_detour import end_checks, pressure_sentence
from storygame.runtime.draft_fallback import bearing_thing
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]


def _state() -> RuntimeState:
    state = RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))
    world = world_for(state.package, state.facts)
    assert world.set_status("michelle_phone", "destroyed").ok
    assert world.set_status("memory_card", "destroyed").ok
    state.facts.assert_fact(Fact(predicate="off_route", subject="story", value="true"))
    return state


def _on_route_state() -> RuntimeState:
    state = RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))
    world = world_for(state.package, state.facts)
    assert world.set_status("michelle_phone", "destroyed").ok
    assert world.set_status("memory_card", "destroyed").ok
    return state


def _return_state() -> RuntimeState:
    state = RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))
    world = world_for(state.package, state.facts)
    assert world.set_status("michelle_phone", "destroyed").ok
    state.facts.assert_fact(Fact(predicate="off_route", subject="story", value="true"))
    return state


def _reply(**overrides):
    value = {
        "prose": "Kristin studies the mug.",
        "attempt": {"about": ["mug of tea"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
    value.update(overrides)
    return value


def _start(state: RuntimeState) -> None:
    detour = {"thing": "mug of tea", "to": "Kristin", "at_risk": "reading glasses"}
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(detour=detour)}])
    run_draft_line(state, "Study the mug.", model, repair_used=True)


def test_a_detour_is_won() -> None:
    state = _state()
    _start(state)
    memory_status = next(f for f in state.facts.asserted if f.predicate == "wk_status" and f.subject == "memory_card")
    state.facts.retract_fact(memory_status)
    before = deepcopy(state.snapshot())
    world = world_for(state.package, state.facts)
    thing = state.facts.matching("detour_thing", "d1")[0].value
    target = state.facts.matching("detour_to", "d1")[0].value
    assert world.move(thing, target, by="kristin").ok
    state.turn_index += 1
    result = end_checks(state, before)
    assert result["record"]["detour"] == {"id": "d1", "event": "won", "code": None}
    assert result["record"]["objective_changed"] is True
    assert result["text"] == "Kristin made it in time. The story as planned can go on again."
    assert state.facts.matching("detour_status", "d1")[0].value == "won"


def test_an_ordinary_turn_never_leaves_the_route() -> None:
    state = _on_route_state()
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply()}])
    result = run_draft_line(state, "Study the mug.", model, repair_used=True)
    record = result.records[0]
    assert not state.facts.matching("off_route")
    assert record.off_route is False
    assert "The story as planned can no longer finish." not in record.text


def test_a_detour_runs_out_of_time() -> None:
    state = _state()
    _start(state)
    before = deepcopy(state.snapshot())
    deadline = int(state.facts.matching("detour_deadline", "d1")[0].value)
    state.turn_index = deadline
    result = end_checks(state, before)
    assert result["record"]["detour"]["event"] == "out_of_time"
    risk = state.facts.matching("detour_at_risk", "d1")[0].value
    assert world_for(state.package, state.facts).status(risk) == "destroyed"
    assert result["text"] == (
        "Time runs out. Kristin has lost the reading glasses for good. "
        "The story as planned still cannot finish. Kristin can keep going, with no set goal."
    )


def test_leaving_the_scene_ends_the_detour() -> None:
    state = _state()
    _start(state)
    before = deepcopy(state.snapshot())
    original_scene = state.facts.matching("detour_scene", "d1")[0].value
    state.current_scene_id = "1B"
    result = end_checks(state, before)
    assert result["record"]["detour"]["event"] == "left"
    assert state.facts.matching("detour_scene", "d1")[0].value == original_scene


def test_the_story_returns_when_a_route_exists() -> None:
    state = _return_state()
    before = deepcopy(state.snapshot())
    result = end_checks(state, before)
    assert result["record"] == {
        "detour": {"id": None, "event": "returned", "code": None},
        "objective_changed": True,
        "off_route": False,
    }
    assert not state.facts.matching("off_route")

    state = _state()
    _start(state)
    memory_status = next(f for f in state.facts.asserted if f.predicate == "wk_status" and f.subject == "memory_card")
    state.facts.retract_fact(memory_status)
    before = deepcopy(state.snapshot())
    result = end_checks(state, before)
    assert result["record"]["detour"] == {"id": "d1", "event": "returned", "code": None}
    assert state.facts.matching("detour_status", "d1")[0].value == "returned"


def test_the_clock_waits_for_a_warned_turn() -> None:
    state = _state()
    _start(state)
    before = deepcopy(state.snapshot())
    deadline = int(state.facts.matching("detour_deadline", "d1")[0].value)
    risk = state.facts.matching("detour_at_risk", "d1")[0].value
    state.turn_index = deadline
    result = end_checks(state, before)
    assert result["record"]["detour"]["event"] == "out_of_time"
    assert world_for(state.package, state.facts).status(risk) == "destroyed"


def test_pacing_during_a_detour() -> None:
    state = _state()
    _start(state)
    assert pressure_sentence(state).startswith("If time runs out, the reading glasses will be gone for good.")
    assert bearing_thing(state, ()) == state.facts.matching("detour_thing", "d1")[0].value
