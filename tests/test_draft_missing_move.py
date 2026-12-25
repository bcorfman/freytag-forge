import json
from pathlib import Path

import pytest

from storygame.runtime import draft_turn
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_names import NameBinding
from storygame.runtime.draft_repair import missing_player_move_names
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]


@pytest.fixture(autouse=True)
def _model_alone_moves_her(monkeypatch):
    """These cases are about repairing a reply whose move is missing, so the engine's own route walk stays out."""
    monkeypatch.setattr(draft_turn, "_prepare_route_walk", lambda state, command, engine: (command, None))


def _state():
    return RuntimeState.bootstrap(load_story_package(ROOT / "data" / "stories" / "continuity-initiative"))


def _reply(prose, *, relocates=(), changes=()):
    return {
        "prose": prose,
        "attempt": {"about": list(relocates), "relocates": list(relocates)},
        "clarify": [],
        "additions": [],
        "changes": list(changes),
        "commitments": [],
        "discovery": None,
    }


def _place_reply(thing, to):
    return {"op": "place", "thing": thing, "to": to, "by": "Claire"}


def _assert_auto_boarded(published, prose):
    assert published.startswith(f"{prose} Claire gets into the driver's seat of her truck.")


def test_a_listed_but_missing_move_is_repaired():
    state = _state()
    first = _reply("Claire walks outside to her truck.", relocates=("Claire",))
    repaired = _reply(
        "Claire walks outside to her truck.",
        relocates=("Claire",),
        changes=(_place_reply("Claire", "outside the house"),),
    )

    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": first},
            {"kind": "draft", "piece": 1, "reply": repaired},
        ]
    )
    result = run_draft_line(state, "Walk to the truck.", fake)

    assert result.records[0].repair.attempted
    assert world_for(state.package, state.facts).parent(state.package.world.protagonist_id) == "truck_driver_seat"
    assert fake.log[1]["payload"]["repair"]["problems"][0]["problem"] == (
        "Claire is listed as moving but no change moves Claire. If the player asked to go there, add the place "
        "change; if not, keep the reply as it is."
    )


def test_an_unrepaired_missing_move_still_publishes():
    state = _state()
    first = _reply("Claire heads for the truck, but the draft does not record the move.", relocates=("Claire",))
    repaired = _reply("Claire stays in the kitchen despite the prose.", relocates=("Claire",))
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": first},
            {"kind": "draft", "piece": 1, "reply": repaired},
        ]
    )
    result = run_draft_line(
        state,
        "Walk to the truck.",
        fake,
    )

    _assert_auto_boarded(result.published, repaired["prose"])
    assert result.records[0].repair.attempted
    assert len(fake.log) == 2


def test_an_unusable_repair_of_a_missing_move_publishes_the_first_draft():
    state = _state()
    first = _reply("Claire heads outside, but the move is not recorded.", relocates=("Claire",))
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": first},
            {"kind": "draft", "piece": 1, "raw": "not json"},
        ]
    )

    result = run_draft_line(state, "Walk to the truck.", fake)

    _assert_auto_boarded(result.published, first["prose"])
    assert result.records[0].raw_replies == [json.dumps(first)]
    assert result.records[0].repair is None


def test_a_failed_repair_call_publishes_the_first_draft():
    state = _state()
    first = _reply("Claire heads outside, but the move is not recorded.", relocates=("Claire",))
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": first},
            {"kind": "error", "piece": 1},
        ]
    )

    result = run_draft_line(state, "Walk to the truck.", fake)

    _assert_auto_boarded(result.published, first["prose"])
    assert result.records[0].raw_replies == [json.dumps(first)]
    assert result.records[0].repair is None


def test_an_ordinary_repair_still_replaces_a_rejected_first_draft():
    state = _state()
    first = _reply(
        "Claire examines the kitchen.",
        changes=({"op": "damage", "thing": "Claire", "value": "not allowed", "by": "Claire"},),
    )
    repaired = _reply("Claire examines the kitchen safely.")
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": first},
            {"kind": "draft", "piece": 1, "reply": repaired},
        ]
    )

    result = run_draft_line(state, "Look around.", fake)

    assert result.published == repaired["prose"]
    assert result.records[0].repair.attempted


def test_an_ordinary_failed_repair_keeps_the_infrastructure_record():
    state = _state()
    first = _reply(
        "Claire examines the kitchen.",
        changes=({"op": "damage", "thing": "Claire", "value": "not allowed", "by": "Claire"},),
    )
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": first},
            {"kind": "error", "piece": 1},
        ]
    )

    result = run_draft_line(state, "Look around.", fake)

    assert result.published == ""
    assert result.records[0].stop == "infrastructure"


def test_an_ordinary_rejected_repair_keeps_the_repair_record():
    state = _state()
    first = _reply(
        "Claire examines the kitchen.",
        changes=({"op": "damage", "thing": "Claire", "value": "not allowed", "by": "Claire"},),
    )
    repaired = _reply(
        "Claire examines the kitchen.",
        changes=({"op": "damage", "thing": "Claire", "value": "also not allowed", "by": "Claire"},),
    )
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": first},
            {"kind": "draft", "piece": 1, "reply": repaired},
        ]
    )

    result = run_draft_line(state, "Look around.", fake)

    assert result.records[0].repair.attempted
    assert len(result.records[0].raw_replies) == 2


def test_a_rejected_repair_of_a_missing_move_publishes_the_first_draft():
    state = _state()
    first = _reply("Claire heads outside, but the move is not recorded.", relocates=("Claire",))
    repaired = _reply(
        "Claire heads outside and promises to return.",
        relocates=("Claire",),
        changes=(_place_reply("Claire", "outside the house"),),
    )
    repaired["commitments"] = [{"kind": "promise", "by": "Claire", "about": ["returning"], "text": "I will return."}]
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": first},
            {"kind": "draft", "piece": 1, "reply": repaired},
            {
                "kind": "review",
                "piece": 1,
                "reply": {"answers_command": "yes", "changes_match": "no", "discovery_met": None, "conflicts": []},
            },
        ]
    )

    result = run_draft_line(state, "Walk to the truck.", fake)

    _assert_auto_boarded(result.published, first["prose"])
    assert result.records[0].raw_replies == [json.dumps(first)]
    assert result.records[0].repair is None
    assert world_for(state.package, state.facts).parent(state.package.world.protagonist_id) != "outside_house"


def test_relocating_only_a_thing_needs_no_repair():
    state = _state()
    reply = _reply("Claire shifts her watch in her hand.", relocates=("Claire's watch",))
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": reply}])

    result = run_draft_line(state, "Move my watch.", fake)

    assert result.published == reply["prose"]
    assert result.records[0].repair is None
    assert len(fake.log) == 1


def test_the_laptop_can_be_fetched_from_the_truck():
    state = _state()
    first = _reply(
        "Claire walks outside to her truck.",
        relocates=("Claire",),
        changes=(_place_reply("Claire", "outside the house"),),
    )
    fetch = _reply(
        "Claire takes her laptop from the truck.",
        relocates=("Claire's laptop",),
        changes=(_place_reply("Claire's laptop", "Claire"),),
    )
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": first}])
    run_draft_line(state, "Walk to the truck.", model)
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": fetch}])
    result = run_draft_line(state, "Get my laptop from the truck.", model)

    assert result.published == fetch["prose"]
    assert world_for(state.package, state.facts).parent("player_laptop") == state.package.world.protagonist_id


def test_missing_move_requires_sequence_changes():
    state = _state()
    reply = _reply("Claire heads outside.", relocates=("Claire",))
    reply["changes"] = {"op": "place", "thing": "Claire"}

    assert missing_player_move_names(reply, state) == ()


def test_missing_move_returns_no_names_for_an_unparsed_reply():
    state = _state()

    assert missing_player_move_names(None, state) == ()


def test_missing_move_requires_sequence_relocates():
    state = _state()
    reply = _reply("Claire heads outside.", relocates=("Claire",))
    reply["attempt"]["relocates"] = {"Claire": True}

    assert missing_player_move_names(reply, state) == ()


def test_missing_move_ignores_non_mapping_and_non_place_changes():
    state = _state()
    reply = _reply("Claire heads outside.", relocates=("Claire",))
    reply["changes"] = [None, {"op": "state", "thing": "Claire"}]

    assert missing_player_move_names(reply, state) == (("Claire", 0),)


def test_missing_move_requires_bound_change_and_relocate_names(monkeypatch):
    state = _state()
    protagonist_id = state.package.world.protagonist_id
    reply = _reply("Claire heads outside.", relocates=(None, "Claire"))
    reply["changes"] = [{"op": "place", "thing": "not available"}]
    bindings = {
        "not available": NameBinding("unavailable", entity_id=protagonist_id),
        "Claire": NameBinding("unavailable", entity_id=protagonist_id),
    }

    monkeypatch.setattr(
        "storygame.runtime.draft_repair.bind_name",
        lambda _state, name: bindings.get(name, NameBinding("unavailable")),
    )

    assert missing_player_move_names(reply, state) == ()


def test_call_limit_publishes_missing_move_prose_without_fallback():
    state = _state()
    reply = _reply("Claire heads outside.", relocates=("Claire",))
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": reply}])

    result = run_draft_line(state, "Walk to the truck.", fake, calls_used=3)

    _assert_auto_boarded(result.published, reply["prose"])
    assert not result.records[0].fallback


def test_a_compound_line_does_not_repair_a_missing_move_twice():
    state = _state()
    reply = _reply("Claire heads outside.", relocates=("Claire",))
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": reply}])

    result = run_draft_line(state, "Walk to the truck.", fake, repair_used=True)

    _assert_auto_boarded(result.published, reply["prose"])
    assert len(fake.log) == 1
    assert result.records[0].repair is None


def test_call_limit_uses_fallback_for_an_ordinary_reply():
    state = _state()
    reply = _reply(
        "Claire examines the kitchen.",
        changes=({"op": "damage", "thing": "Claire", "value": "not allowed", "by": "Claire"},),
    )
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": reply}])

    result = run_draft_line(state, "Look around.", fake, calls_used=3)

    assert result.records[0].fallback
    assert result.records[0].stopped_by_call_limit
    assert result.published != reply["prose"]
