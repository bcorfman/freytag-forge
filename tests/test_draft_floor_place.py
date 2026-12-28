from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.draft_changes import apply_changes
from storygame.runtime.draft_reply import Change, parse_draft_reply
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw
from tests.test_draft_additions import reply


def _state() -> RuntimeState:
    return RuntimeState.bootstrap(load_story_package(Path("data/stories/continuity-initiative")))


def _apply(state: RuntimeState, destination: str, *, thing: str = "manuscript pages"):
    change = parse_draft_reply(
        json.dumps(reply(changes=[{"op": "place", "thing": thing, "to": destination, "by": sw("$player.first")}]))
    ).changes[0]
    return apply_changes(state, (change,))


def test_a_bare_floor_commits_the_thing_to_the_area_it_is_in():
    state = _state()

    applied = _apply(state, "floor")

    assert not applied.refusals
    assert world_for(state.package, state.facts).parent("manuscript_pages") == "kitchen"


def test_the_floor_with_an_article_commits_the_same_way():
    state = _state()

    applied = _apply(state, "the floor")

    assert not applied.refusals
    assert world_for(state.package, state.facts).parent("manuscript_pages") == "kitchen"


def test_a_bare_floor_with_no_area_drops_the_person_move():
    state = _state()
    world = world_for(state.package, state.facts)
    assert world.set_unplaced("player", "somewhere").ok

    applied = _apply(state, "floor", thing=sw("$player.first"))

    assert applied.refusals == ()
    assert applied.dropped_moves == ({"person": sw("$player.first"), "target": "floor", "reason": "no_such_place"},)


def test_other_unbound_destinations_keep_the_refusal():
    applied = _apply(_state(), "the moon")

    assert applied.refusals == ({"step": 7, "code": "name_not_available", "fields": ["changes.0.to"]},)


def test_a_place_without_a_destination_keeps_the_refusal():
    state = _state()
    change = Change(op="place", thing="manuscript pages", by=sw("$player.first"), to=None, under=None, value=None)

    applied = apply_changes(state, (change,))

    assert applied.refusals == ({"step": 7, "code": "name_not_available", "fields": ["changes.0.to"]},)


def test_a_real_entity_named_floor_wins_over_the_floor_fallback():
    state = _state()
    world = world_for(state.package, state.facts)
    floor = world.create("floor", parent="kitchen", fixed=False)
    assert floor.ok

    applied = _apply(state, "floor")

    assert not applied.refusals
    assert applied.records[0]["redirected_from"] == floor.id
    assert world.parent("manuscript_pages") == "kitchen"
