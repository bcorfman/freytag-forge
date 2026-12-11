from __future__ import annotations

import json

import pytest

from storygame.runtime.draft_additions import apply_additions
from storygame.runtime.draft_repair import reason_for
from storygame.runtime.draft_reply import ReplyRefused, parse_draft_reply
from storygame.runtime.draft_travel import reachable_places
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_source.helpers import compiled_story_copy, patch_source
from tests.test_draft_additions import addition, reply


def _state(tmp_path, *, unreachable_target=False):
    root = compiled_story_copy(tmp_path)
    patch_source(root / "source", "catalog.yaml", "items.friend_drawer.axes", [{"locked": [], "unlocked": []}])
    if unreachable_target:
        patch_source(root / "source", "catalog.yaml", "items.facility_gate.axes", [{"locked": [], "unlocked": []}])
    package = load_story_package(root)
    state = RuntimeState.bootstrap(package)
    assert "friend_home" in reachable_places(state)[0]
    return state


def _parsed(item):
    return parse_draft_reply(json.dumps(reply(additions=[item]))).additions[0]


def _refuse(item, code="bad_value", field="additions.0.opens"):
    with pytest.raises(ReplyRefused) as caught:
        _parsed(item)
    assert caught.value.code == code
    assert caught.value.field == field


def test_draft_opens_parser_accepts_and_keeps_opens():
    parsed = _parsed({**addition(name="a ring"), "opens": "drawer"})

    assert parsed.opens == "drawer"


def test_draft_opens_parser_refuses_character():
    _refuse(
        {
            **addition(name="a witness", kind="character", person={"part": "A witness.", "motivation": "To help."}),
            "opens": "drawer",
        }
    )


def test_draft_opens_parser_refuses_area():
    _refuse({**addition(name="a new room", kind="area"), "opens": "drawer"})


def test_draft_opens_applies_tie_and_records_target(tmp_path):
    state = _state(tmp_path)
    parsed = _parsed({**addition(name="a ring"), "opens": "drawer"})

    applied = apply_additions(state, (parsed,))

    assert not applied.refusals
    target_id = world_for(state.package, state.facts).matching_ids_loose("drawer")[0]
    record = applied.records[0]
    assert world_for(state.package, state.facts).opens(record["id"]) == (target_id,)
    assert record["opens"] == target_id


def test_draft_opens_refuses_target_created_in_same_reply(tmp_path):
    state = _state(tmp_path)
    additions = parse_draft_reply(
        json.dumps(
            reply(
                additions=[
                    {**addition(name="a ring", ref="new1"), "opens": "new2"},
                    addition(name="a new lockbox", ref="new2"),
                ]
            )
        )
    ).additions
    before_ids = world_for(state.package, state.facts).entity_ids()
    before_facts = set(state.facts.asserted)

    applied = apply_additions(state, additions)

    assert applied.refusals == ({"step": 7, "code": "bad_opens", "fields": ["additions.0.opens"]},)
    assert world_for(state.package, state.facts).entity_ids() == before_ids
    assert set(state.facts.asserted) == before_facts


def test_draft_opens_refuses_unknown_target(tmp_path):
    applied = apply_additions(_state(tmp_path), (_parsed({**addition(name="a ring"), "opens": "missing thing"}),))

    assert applied.refusals[0]["code"] == "bad_opens"
    assert applied.refusals[0]["fields"] == ["additions.0.opens"]


def test_draft_opens_refuses_non_lockable_target(tmp_path):
    applied = apply_additions(_state(tmp_path), (_parsed({**addition(name="a ring"), "opens": "laptop"}),))

    assert applied.refusals[0]["code"] == "bad_opens"


def test_draft_opens_refuses_lockable_target_out_of_reach(tmp_path):
    applied = apply_additions(
        _state(tmp_path, unreachable_target=True),
        (_parsed({**addition(name="a ring"), "opens": "facility gate"}),),
    )

    assert applied.refusals[0]["code"] == "bad_opens"


def test_draft_opens_refusal_creates_nothing(tmp_path):
    state = _state(tmp_path)
    before_ids = world_for(state.package, state.facts).entity_ids()
    before_facts = set(state.facts.asserted)

    applied = apply_additions(state, (_parsed({**addition(name="a ring"), "opens": "missing thing"}),))

    assert applied.records == ()
    assert world_for(state.package, state.facts).entity_ids() == before_ids
    assert set(state.facts.asserted) == before_facts


def test_draft_opens_without_field_is_unchanged(tmp_path):
    state = _state(tmp_path)
    parsed = _parsed(addition(name="a ring"))

    applied = apply_additions(state, (parsed,))

    assert parsed.opens is None
    assert "opens" not in applied.records[0]
    assert world_for(state.package, state.facts).opens(applied.records[0]["id"]) == ()


def test_draft_opens_reason_is_exact():
    assert reason_for(7, "bad_opens") == "A thing may open only a locked or unlocked thing that is here."
