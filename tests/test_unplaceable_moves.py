from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from pydantic import ValidationError
from worldkeeper import World

from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.step4_cues import _prepare
from storygame.runtime.step4_proofs import _review_reply
from storygame.runtime.world_model import world_for
from tests.test_draft_additions import reply

ROOT = Path(__file__).parents[1]
CASES = json.loads((ROOT / ".plans/new-game-plan/step4-run/cases-m7-sfb.json").read_text())
source = next(item for item in CASES["groups"] if item["id"] == "M7-sfb-C6")
GROUP = {key: source[key] for key in ("id", "cue", "story", "scene", "prelude", "expect_lines", "samples", "commands")}
FIXTURE = json.loads((ROOT / "tests/fixtures/screenplay_c6_rejected_replies.json").read_text())


def _state():
    failures: list[dict] = []
    state = _prepare(GROUP, failures)
    assert state is not None and failures == []
    return state


def _run(changes, *, state=None, monkeypatch=None):
    state = _state() if state is None else state
    before = world_for(state.package, state.facts)
    before_location = (before.area("player"), before.parent("player"))
    calls: list[str] = []

    def model(request):
        if request.kind == "review":
            return _review_reply()
        calls.append(request.kind)
        return json.dumps(reply(prose="P", changes=changes))

    line_index = len(GROUP["prelude"]) + 1
    result = run_draft_line(state, "Creep along the pallets to the last one.", model, line_index=line_index)
    return state, result, calls, before_location


def _codes(record):
    return [item.code for item in record.refusals]


def test_unknown_target_move_is_dropped_and_recorded():
    state, result, calls, before = _run(
        [{"op": "place", "thing": "Kristin", "to": "last water pallet", "by": "Kristin"}]
    )
    record = result.records[-1]
    world = world_for(state.package, state.facts)
    assert record.outcome == "committed"
    assert record.stop is None
    assert record.refusals == []
    assert [item.model_dump() for item in record.dropped_moves] == [
        {"person": "Kristin", "target": "last water pallet", "reason": "no_such_place"}
    ]
    assert calls == ["draft"]
    assert "P" in result.published
    assert (world.area("player"), world.parent("player")) == before


def test_non_container_thing_target_is_dropped():
    state, result, calls, before = _run([{"op": "place", "thing": "Kristin", "to": "water pallets", "by": "Kristin"}])
    record = result.records[-1]
    world = world_for(state.package, state.facts)
    assert [item.model_dump() for item in record.dropped_moves] == [
        {"person": "Kristin", "target": "water pallets", "reason": "cannot_hold_person"}
    ]
    assert record.outcome == "committed"
    assert calls == ["draft"]
    assert (world.area("player"), world.parent("player")) == before


def test_unknown_group_target_move_is_dropped_and_recorded():
    _state_value, result, calls, _before = _run(
        [{"op": "place", "thing": "captives", "to": "last water pallet", "by": "Kristin"}]
    )
    assert result.records[-1].outcome == "committed"
    assert calls == ["draft"]
    assert [item.model_dump() for item in result.records[-1].dropped_moves] == [
        {"person": "detention captives", "target": "last water pallet", "reason": "no_such_place"}
    ]


def test_group_move_to_a_same_area_plain_thing_is_dropped():
    _state_value, result, calls, _before = _run(
        [{"op": "place", "thing": "captives", "to": "stenciled numbers", "by": "Kristin"}]
    )
    assert result.records[-1].outcome == "committed"
    assert calls == ["draft"]
    assert [item.model_dump() for item in result.records[-1].dropped_moves] == [
        {"person": "detention captives", "target": "stenciled numbers", "reason": "cannot_hold_person"}
    ]


def test_other_changes_in_the_same_reply_still_land():
    changes = [
        {"op": "place", "thing": "Kristin", "to": "last water pallet", "by": "Kristin"},
        {"op": "place", "thing": "Transit token", "to": "floor", "by": "Kristin"},
    ]
    state, result, _, _ = _run(changes)
    token_parent = world_for(state.package, state.facts).parent("transit_token")
    clean_state, clean_result, _, _ = _run(changes[1:])
    assert result.records[-1].outcome == "committed"
    assert [item.model_dump() for item in result.records[-1].dropped_moves] == [
        {"person": "Kristin", "target": "last water pallet", "reason": "no_such_place"}
    ]
    assert token_parent == world_for(clean_state.package, clean_state.facts).parent("transit_token")
    assert clean_result.records[-1].outcome == "committed"


def test_real_place_moves_are_not_dropped(monkeypatch):
    state = _state()
    captured = []

    def capture(request):
        captured.append(request)
        return json.dumps(reply(prose="P"))

    line_index = len(GROUP["prelude"]) + 1
    run_draft_line(copy.deepcopy(state), "Creep along the pallets to the last one.", capture, line_index=line_index)
    text = json.dumps(captured[0].payload)
    reachable = [name for name in ("dock ramp", "hooded woman", "water pallets") if name in text]
    assert reachable
    for destination in reachable:
        enabled = _run([{"op": "place", "thing": "Kristin", "to": destination, "by": "Kristin"}])[1].records[-1]
        monkeypatch.setattr(World, "unplaceable_move_reason", lambda *args: None)
        disabled = _run([{"op": "place", "thing": "Kristin", "to": destination, "by": "Kristin"}])[1].records[-1]
        assert enabled.dropped_moves == []
        assert (enabled.outcome, enabled.stop, _codes(enabled)) == (disabled.outcome, disabled.stop, _codes(disabled))


def test_known_but_unreachable_place_is_still_refused(monkeypatch):
    enabled = _run([{"op": "place", "thing": "Kristin", "to": "holding block", "by": "Kristin"}])[1].records[-1]
    monkeypatch.setattr(World, "unplaceable_move_reason", lambda *args: None)
    disabled = _run([{"op": "place", "thing": "Kristin", "to": "holding block", "by": "Kristin"}])[1].records[-1]
    assert enabled.dropped_moves == []
    assert (enabled.outcome, enabled.stop, _codes(enabled)) == (disabled.outcome, disabled.stop, _codes(disabled))
    assert _codes(enabled)


def test_thing_moves_are_unchanged(monkeypatch):
    change = {"op": "place", "thing": "Transit token", "to": "last water pallet", "by": "Kristin"}
    with monkeypatch.context() as context:
        context.setattr(World, "unplaceable_move_reason", lambda *args: "cannot_hold_person")
        enabled = _run([change])[1].records[-1]
    monkeypatch.setattr(World, "unplaceable_move_reason", lambda *args: None)
    disabled = _run([change])[1].records[-1]
    assert enabled.dropped_moves == []
    assert (enabled.outcome, enabled.stop, _codes(enabled)) == (disabled.outcome, disabled.stop, _codes(disabled))
    assert "name_not_available" in _codes(enabled)


def test_unplaceable_check_does_not_affect_known_thing_moves(monkeypatch):
    change = {"op": "place", "thing": "Transit token", "to": "floor", "by": "Kristin"}
    with monkeypatch.context() as context:
        context.setattr(World, "unplaceable_move_reason", lambda *args: "cannot_hold_person")
        _state_value, result, _calls, _before = _run([change])
    assert result.records[-1].outcome == "committed"
    assert result.records[-1].dropped_moves == []


def test_unplaceable_check_does_not_affect_damage_changes(monkeypatch):
    change = {"op": "damage", "thing": "Transit token", "value": "destroyed", "by": "Kristin"}
    with monkeypatch.context() as context:
        context.setattr(World, "unplaceable_move_reason", lambda *args: "cannot_hold_person")
        _state_value, result, _calls, _before = _run([change])
    assert result.records[-1].outcome == "committed"
    assert result.records[-1].dropped_moves == []


def test_unplaceable_check_only_applies_to_place_changes(monkeypatch):
    change = {"op": "damage", "thing": "Kristin", "value": "incapacitated", "by": "Kristin"}
    with monkeypatch.context() as context:
        context.setattr(World, "unplaceable_move_reason", lambda *args: "cannot_hold_person")
        _state_value, result, _calls, _before = _run([change])
    assert result.records[-1].outcome == "committed"
    assert result.records[-1].dropped_moves == []


def test_replay_of_the_twelve_rejected_c6_turns():
    expected = [
        ("b", 1),
        ("b", 2),
        ("b", 3),
        ("b", 4),
        ("b", 5),
        ("b", 6),
        ("c", 1),
        ("c", 3),
        ("c", 5),
        ("c", 6),
        ("d", 3),
        ("d", 5),
    ]
    assert [(item["arm"], item["sample"]) for item in FIXTURE] == expected
    for item in FIXTURE:
        state = _state()
        calls: list[str] = []

        def model(request, entry=item, call_list=calls):
            if request.kind == "review":
                return _review_reply()
            call_list.append(request.kind)
            return entry["raw_replies"][len(call_list) - 1]

        line_index = len(GROUP["prelude"]) + 1
        result = run_draft_line(state, "Creep along the pallets to the last one.", model, line_index=line_index)
        record = result.records[-1]
        first = json.loads(item["raw_replies"][0])
        assert record.outcome == "committed"
        assert record.stop is None
        assert record.refusals == []
        assert calls == ["draft"]
        assert [move.model_dump() for move in record.dropped_moves] == [
            {"person": "Kristin", "target": first["changes"][0]["to"], "reason": "no_such_place"}
        ]


def test_dropped_move_record_field():
    _, result, _, _ = _run([{"op": "place", "thing": "Kristin", "to": "last water pallet", "by": "Kristin"}])
    record = result.records[-1]
    readback = PieceRecord.model_validate(record.model_dump())
    assert [item.model_dump() for item in readback.dropped_moves] == [
        {"person": "Kristin", "target": "last water pallet", "reason": "no_such_place"}
    ]
    assert "dropped_moves" not in record.model_copy(update={"dropped_moves": []}).model_dump()
    with pytest.raises(ValidationError):
        PieceRecord.model_validate(
            record.model_dump()
            | {"dropped_moves": [{"person": "K", "target": "T", "reason": "no_such_place", "extra": 1}]}
        )
    with pytest.raises(ValidationError):
        PieceRecord.model_validate(
            record.model_dump() | {"dropped_moves": [{"person": "K", "target": "T", "reason": "other"}]}
        )
