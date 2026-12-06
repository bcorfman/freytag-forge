from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime import draft_cue_wiring
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_pending import resolve_draft_warning
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.persistence import RuntimeStateSqliteStore
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

ROOT = Path(__file__).parents[1]
DET0UR = {"thing": "mug of tea", "to": sw("$player.first"), "at_risk": "reading glasses"}


def _state(*, on_route: bool = False, phone_destroyed: bool = True) -> RuntimeState:
    state = RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))
    world = world_for(state.package, state.facts)
    assert world.set_status("key_evidence", "destroyed").ok
    if phone_destroyed:
        assert world.set_status("friend_phone", "destroyed").ok
    if not on_route:
        state.facts.assert_fact(Fact(predicate="off_route", subject="story", value="true"))
    return state


def _reply(**overrides) -> dict:
    value = {
        "prose": sw("$player.first studies the mug."),
        "attempt": {"about": ["mug of tea"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
    value.update(overrides)
    return value


def _start(state: RuntimeState) -> FakeModel:
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(detour=DET0UR)}])
    result = run_draft_line(state, "Study the mug.", model, repair_used=True)
    assert result.records[0].detour.event == "started"
    assert model.log[0]["payload"]["reply_format"]["detour"]["required"] == ["thing", "to", "at_risk"]
    return model


def _replace_detour_fact(state: RuntimeState, predicate: str, value: str) -> None:
    old = state.facts.matching(predicate, "d1")[0]
    state.facts.retract_fact(old)
    state.facts.assert_fact(Fact(predicate=predicate, subject="d1", value=value))


def _retract_status(state: RuntimeState, subject: str) -> None:
    status = next(f for f in state.facts.asserted if f.predicate == "wk_status" and f.subject == subject)
    state.facts.retract_fact(status)


def _detour_thing(state: RuntimeState) -> str:
    return state.facts.matching("detour_thing", "d1")[0].value


def test_a_detour_is_won() -> None:
    state = _state()
    _start(state)
    assert world_for(state.package, state.facts).move(_detour_thing(state), "player", by="player").ok
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply()}])
    result = run_draft_line(state, "Pick up the mug.", model, repair_used=True)
    record = result.records[0]
    assert record.detour.event == "won"
    assert record.progress is True
    assert record.text.endswith(
        sw(
            "$player.first made it in time. The story as planned still cannot finish. "
            "$player.first can keep going, with no set goal."
        )
    )
    next_model = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply()}])
    run_draft_line(state, "Keep going.", next_model, repair_used=True)
    assert next_model.log[0]["payload"]["outline"]["goal"] == "None now. The planned story can no longer finish."
    assert "detour" not in next_model.log[0]["payload"]["reply_format"]


def test_a_detour_runs_out_of_time() -> None:
    state = _state()
    _start(state)
    results = []
    for turn in range(6):
        model = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply()}])
        results.append(run_draft_line(state, f"Wait {turn}.", model, repair_used=True))
        assert model.log[0]["payload"]["outline"]["pressure"].endswith(f"Turns left: {6 - turn}.")
    record = results[-1].records[0]
    assert record.detour.event == "out_of_time"
    assert record.text.endswith(
        sw(
            "Time runs out. $player.first has lost the reading glasses for good. "
            "The story as planned still cannot finish. $player.first can keep going, with no set goal."
        )
    )
    assert world_for(state.package, state.facts).status("friend_reading_glasses") == "destroyed"


def test_leaving_the_scene_ends_the_detour() -> None:
    state = _state()
    _start(state)
    _replace_detour_fact(state, "detour_scene", "0Z")
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply()}])
    result = run_draft_line(state, "Study the mug.", model, repair_used=True)
    record = result.records[0]
    assert record.detour.event == "left"
    assert record.text.endswith(
        sw("The story as planned still cannot finish. $player.first can keep going, with no set goal.")
    )
    assert world_for(state.package, state.facts).status("friend_reading_glasses") is None
    assert state.facts.matching("detour_scene", "d1")[0].value == "0Z"


@pytest.mark.parametrize("active", (False, True))
def test_the_story_returns_when_a_route_exists(active: bool) -> None:
    state = _state()
    if active:
        _start(state)
    _retract_status(state, "friend_phone")
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply()}])
    result = run_draft_line(state, "Study the mug.", model, repair_used=True)
    record = result.records[0]
    assert record.detour.event == "returned"
    assert record.text.endswith("The story as planned can go on again.")
    assert not state.facts.matching("off_route")
    following = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply()}])
    run_draft_line(state, "Continue.", following, repair_used=True)
    assert following.log[0]["payload"]["outline"]["goal"] != "None now. The planned story can no longer finish."


@pytest.mark.parametrize("decision", ("go_back", "continue"))
def test_the_clock_waits_for_a_warned_turn(tmp_path: Path, decision: str) -> None:
    state = _state()
    _start(state)
    _replace_detour_fact(state, "detour_deadline", str(state.turn_index + 1))
    assert world_for(state.package, state.facts).move("friend", "kitchen", by="player").ok
    model = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": _reply(
                    changes=[
                        {
                            "op": "damage",
                            "thing": sw("$friend.first"),
                            "value": "incapacitated",
                            "by": sw("$player.first"),
                        }
                    ]
                ),
            },
            {
                "kind": "review",
                "piece": 1,
                "reply": {"answers_command": "yes", "changes_match": "yes", "discovery_met": None, "conflicts": []},
            },
        ]
    )
    warning = run_draft_line(state, sw("Knock out $friend.first."), model, repair_used=True)
    assert warning.records[0].stop == "warning"
    store = RuntimeStateSqliteStore(tmp_path / "detour-warning.sqlite")
    store.save("detour", state)
    state = store.load("detour", state.package)
    result = resolve_draft_warning(state, decision)
    if decision == "go_back":
        assert result.records[0].detour is None
        assert world_for(state.package, state.facts).status("friend_reading_glasses") is None
    else:
        assert result.records[0].detour.event == "out_of_time"
        assert world_for(state.package, state.facts).status("friend_reading_glasses") == "destroyed"


def test_pacing_during_a_detour(monkeypatch: pytest.MonkeyPatch) -> None:
    state = _state()
    _start(state)
    world = world_for(state.package, state.facts)
    assert world.move(_detour_thing(state), "outside_house", by="player").ok
    assert world.move("friend_reading_glasses", "outside_house", by="player").ok
    failed = FakeModel([{"kind": "draft", "piece": 1, "raw": "not json"}])
    result = run_draft_line(state, "Move the moon.", failed, repair_used=True)
    assert result.published == sw("That did not work. Goal: $player.first must get hold of the mug of tea.")
    assert "can see" not in result.published

    fresh = _state()
    _start(fresh)
    monkeypatch.setattr(
        draft_cue_wiring,
        "choose_cue",
        lambda records, **kwargs: {"kind": "pressure", "entity_id": None},
    )
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply()}])
    run_draft_line(fresh, "Study the mug.", model, repair_used=True)
    assert (
        "What presses now: If time runs out, the reading glasses will be gone for good. Turns left: 6."
        in model.log[0]["payload"]["instructions"]
    )


def test_an_ordinary_turn_never_leaves_the_route() -> None:
    state = _state(on_route=True)
    world = world_for(state.package, state.facts)
    assert world.set_status("key_evidence", "destroyed").ok
    assert world.set_status("friend_phone", "destroyed").ok
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply()}])
    result = run_draft_line(state, "Study the mug.", model, repair_used=True)
    record = result.records[0]
    assert not state.facts.matching("off_route")
    assert record.off_route is False
    assert "The story as planned can no longer finish." not in record.text


def test_winning_as_the_route_returns_says_both() -> None:
    state = _state()
    _start(state)
    _retract_status(state, "friend_phone")
    assert world_for(state.package, state.facts).move(_detour_thing(state), "player", by="player").ok
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply()}])
    result = run_draft_line(state, "Pick up the mug.", model, repair_used=True)
    record = result.records[0]
    assert record.detour.event == "won"
    assert record.text.endswith(sw("$player.first made it in time. The story as planned can go on again."))
    assert "still cannot finish" not in record.text
