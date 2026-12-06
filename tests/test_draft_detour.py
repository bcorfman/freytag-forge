from __future__ import annotations

from pathlib import Path

import pytest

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


def state() -> RuntimeState:
    result = RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))
    world = world_for(result.package, result.facts)
    assert world.set_status("friend_phone", "destroyed").ok
    assert world.set_status("key_evidence", "destroyed").ok
    result.facts.assert_fact(Fact(predicate="off_route", subject="story", value="true"))
    return result


def reply(**overrides):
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


def valid_detour():
    return {"thing": "mug of tea", "to": sw("$player.first"), "at_risk": "reading glasses"}


def test_off_route_offers_a_detour():
    current = state()
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": reply()}])
    result = run_draft_line(current, "Study the mug.", model, repair_used=True)
    payload = model.requests[0].payload
    assert [line for line in payload["instructions"] if line.startswith(("Give ", "Put it", "Show in the prose"))] == [
        sw("Give $player.first one new aim that can be done here in a few turns."),
        "Put it in the detour field.",
        "Show in the prose why it matters now.",
    ]
    assert payload["reply_format"]["detour"] == {
        "required": ["thing", "to", "at_risk"],
        "thing": sw("The name or ref of who or what must get somewhere. Use $player.first for a place to reach."),
        "to": "The name or ref of the place, person or thing it must reach.",
        "at_risk": "The name or ref of one thing that is lost if time runs out. Not a person.",
    }
    assert payload["outline"]["goal"] == "None now. The planned story can no longer finish."
    assert result.records[0].detour.event == "offered"


def test_a_detour_starts(tmp_path):
    current = state()
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": reply(detour=valid_detour())}])
    result = run_draft_line(current, "Study the mug.", model, repair_used=True)
    record = result.records[0]
    assert record.detour.id == "d1" and record.detour.event == "started"
    assert current.facts.matching("detour_status", "d1")[0].value == "active"
    assert sw("$player.first must get hold of the mug of tea before time runs out.") in record.text
    store = RuntimeStateSqliteStore(tmp_path / "detour.sqlite")
    store.save("detour", current)
    current = store.load("detour", current.package)
    next_model = FakeModel([{"kind": "draft", "piece": 1, "reply": reply()}])
    run_draft_line(current, "Study again.", next_model, repair_used=True)
    assert next_model.requests[0].payload["outline"]["goal"] == sw("$player.first must get hold of the mug of tea.")
    assert next_model.requests[0].payload["outline"]["pressure"].endswith("Turns left: 6.")


@pytest.mark.parametrize(
    "detour,code",
    [
        ({"thing": "missing", "to": sw("$player.first"), "at_risk": "mug of tea"}, "detour_name_not_available"),
        ([], "detour_bad_format"),
        ({"thing": "back door", "to": sw("$player.first"), "at_risk": "mug of tea"}, "detour_cannot_move"),
        ({"thing": "mug of tea", "to": "back door", "at_risk": "mug of tea"}, "detour_bad_place"),
        ({"thing": "mug of tea", "to": "kitchen", "at_risk": "mug of tea"}, "detour_already_met"),
        ({"thing": "mug of tea", "to": sw("$player.first"), "at_risk": "lake photograph"}, "detour_needed"),
        ({"thing": "mug of tea", "to": sw("$player.first"), "at_risk": sw("$friend.first")}, "detour_bad_risk"),
    ],
)
def test_a_bad_detour_is_dropped(detour, code):
    current = state()
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": reply(detour=detour)}])
    record = run_draft_line(current, "Study the mug.", model, repair_used=True).records[0]
    assert record.detour.event == "refused" and record.detour.code == code
    assert not current.facts.matching("detour_status", "d1")


@pytest.mark.parametrize("detour", ["absent", None])
def test_a_missing_detour_never_repairs(detour):
    current = state()
    said = reply(**({} if detour == "absent" else {"detour": detour}))
    for _ in range(3):
        model = FakeModel([{"kind": "draft", "piece": 1, "reply": said}])
        result = run_draft_line(current, "Study the mug.", model, repair_used=True)
        assert result.records[0].detour.event == "offered"
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": reply()}])
    result = run_draft_line(current, "Study the mug.", model, repair_used=True)
    assert result.records[0].detour is None
    assert "detour" not in model.requests[0].payload["reply_format"]


def test_a_warned_offer_is_dropped():
    current = state()
    assert world_for(current.package, current.facts).move("friend", "kitchen", by="player").ok
    model = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(
                    detour=valid_detour(),
                    changes=[
                        {
                            "op": "damage",
                            "thing": sw("$friend.first"),
                            "value": "incapacitated",
                            "by": sw("$player.first"),
                        }
                    ],
                ),
            },
            {
                "kind": "review",
                "piece": 1,
                "reply": {"answers_command": "yes", "changes_match": "yes", "discovery_met": None, "conflicts": []},
            },
        ]
    )
    run_draft_line(current, sw("Knock out $friend.first."), model, repair_used=True)
    assert current.pending_draft["record"]["detour"] == {"id": None, "event": "refused", "code": "detour_warned"}
    record = resolve_draft_warning(current, "continue").records[0]
    assert record.detour.event == "refused" and record.detour.code == "detour_warned"


def test_badly_formed_warned_offer_is_held_as_refused():
    current = state()
    assert world_for(current.package, current.facts).move("friend", "kitchen", by="player").ok
    model = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(
                    detour=[],
                    changes=[
                        {
                            "op": "damage",
                            "thing": sw("$friend.first"),
                            "value": "incapacitated",
                            "by": sw("$player.first"),
                        }
                    ],
                ),
            },
            {
                "kind": "review",
                "piece": 1,
                "reply": {"answers_command": "yes", "changes_match": "yes", "discovery_met": None, "conflicts": []},
            },
        ]
    )
    run_draft_line(current, sw("Knock out $friend.first."), model, repair_used=True)
    assert current.pending_draft["record"]["detour"] == {"id": None, "event": "refused", "code": "detour_warned"}


def test_leaving_the_route_is_said_once():
    current = state()
    assert world_for(current.package, current.facts).move("friend", "kitchen", by="player").ok
    first = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(
                    changes=[
                        {
                            "op": "damage",
                            "thing": sw("$friend.first"),
                            "value": "incapacitated",
                            "by": sw("$player.first"),
                        }
                    ],
                ),
            },
            {
                "kind": "review",
                "piece": 1,
                "reply": {"answers_command": "yes", "changes_match": "yes", "discovery_met": None, "conflicts": []},
            },
        ]
    )
    run_draft_line(current, sw("Knock out $friend.first."), first, repair_used=True)
    assert current.pending_draft is not None
    held_text = current.pending_draft["record"]["text"]
    assert held_text.count("The story as planned can no longer finish.") == 0
    record = resolve_draft_warning(current, "continue").records[0]
    assert record.text.count("The story as planned can no longer finish.") == 0
