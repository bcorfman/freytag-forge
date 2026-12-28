from __future__ import annotations

import json

from storygame.runtime.draft_changes import apply_changes
from storygame.runtime.draft_reply import parse_draft_reply
from storygame.runtime.draft_travel import reachable_places
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_source.helpers import compiled_story_copy, patch_source
from tests.story_words import sw
from tests.test_draft_additions import reply

PLAYER = sw("$player.first")


def _state(tmp_path) -> RuntimeState:
    root = compiled_story_copy(tmp_path)
    patch_source(root / "source", "catalog.yaml", "items.friend_drawer.axes", [{"locked": [], "unlocked": []}])
    patch_source(root / "source", "catalog.yaml", "items.friend_tea_mug.opens", ["friend_drawer"])
    state = RuntimeState.bootstrap(load_story_package(root))
    assert "friend_home" in reachable_places(state)[0]
    return state


def _change(*, value: str, thing: str = "drawer"):
    return parse_draft_reply(
        json.dumps(
            reply(
                changes=[{"op": "state", "thing": thing, "by": PLAYER, "value": value}],
            )
        )
    ).changes[0]


def _apply(state, value: str, *, thing: str = "drawer"):
    return apply_changes(state, (_change(value=value, thing=thing),))


def _key_to_player(state):
    assert world_for(state.package, state.facts).move("friend_tea_mug", "player").ok


def test_lock_change_unlock_with_held_tied_key_records_usual_shape(tmp_path):
    state = _state(tmp_path)
    _key_to_player(state)

    applied = _apply(state, "unlocked")

    assert not applied.refusals
    assert applied.records == (
        {
            "op": "state",
            "thing": "friend_drawer",
            "by": "player",
            "value": "unlocked",
            "axis": "locked",
            "previous": "locked",
        },
    )


def test_lock_change_refuses_without_a_held_key(tmp_path):
    state = _state(tmp_path)

    applied = _apply(state, "unlocked")

    assert applied.refusals == ({"step": 7, "code": "lock_needs_key", "fields": ["changes.0"]},)


def test_lock_change_refuses_key_lying_on_the_floor(tmp_path):
    state = _state(tmp_path)
    world = world_for(state.package, state.facts)
    assert world.move("friend_tea_mug", "kitchen").ok

    applied = _apply(state, "unlocked")

    assert applied.refusals[0]["code"] == "lock_needs_key"


def test_lock_change_refuses_untied_key_held_by_person(tmp_path):
    state = _state(tmp_path)
    world = world_for(state.package, state.facts)
    assert world.move("friend_phone", "player").ok

    applied = _apply(state, "unlocked")

    assert applied.refusals[0]["code"] == "lock_needs_key"


def test_lock_change_locks_back_with_the_held_key(tmp_path):
    state = _state(tmp_path)
    _key_to_player(state)
    assert not _apply(state, "unlocked").refusals

    applied = _apply(state, "locked")

    assert not applied.refusals
    assert applied.records[0]["value"] == "locked"
    assert applied.records[0]["previous"] == "unlocked"


def test_lock_change_same_state_is_not_refused(tmp_path):
    state = _state(tmp_path)

    applied = _apply(state, "locked")

    assert not applied.refusals
    assert applied.records[0]["value"] == "locked"


def test_lock_change_open_closed_container_axis_needs_no_key(tmp_path):
    state = _state(tmp_path)

    applied = _apply(state, "open")

    assert not applied.refusals
    assert applied.records[0]["axis"] == "open"
    assert applied.records[0]["value"] == "open"


def test_lock_change_refusal_changes_nothing_in_facts(tmp_path):
    state = _state(tmp_path)
    before = set(state.facts.asserted)

    applied = _apply(state, "unlocked")

    assert applied.refusals[0]["code"] == "lock_needs_key"
    assert set(state.facts.asserted) == before


def test_lock_change_reason_is_exact():
    from storygame.runtime.draft_repair import reason_for

    assert reason_for(7, "lock_needs_key") == "A lock changes only when the person holds a key that goes with it."
