from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from storygame.runtime.draft_changes import _ordinary_non_holder, apply_changes
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_names import NameBinding
from storygame.runtime.draft_repair import missing_player_move_names
from storygame.runtime.draft_reply import Change
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _state() -> RuntimeState:
    return RuntimeState.bootstrap(PACKAGE)


def _change(thing: str, to: str) -> Change:
    return Change("place", thing, sw("$player.first"), to, None, None)


def _reply(prose: str, *, about=(), relocates=(), changes=(), discovery=None) -> dict:
    return {
        "prose": prose,
        "attempt": {"about": list(about), "relocates": list(relocates)},
        "clarify": [],
        "additions": [],
        "changes": list(changes),
        "commitments": [],
        "discovery": discovery,
    }


def test_putting_the_card_in_the_laptop_still_reveals_the_files():
    state = _state()
    world = world_for(state.package, state.facts)
    assert world.reveal("key_evidence").ok
    assert world.move("key_evidence", "player").ok
    assert world.move("player_laptop", "player").ok

    result = apply_changes(state, (_change("memory card", sw("$player.first's laptop")),))

    assert result.refusals == ()
    assert result.dropped_changes[0]["reason"] == "destination_cannot_hold"
    assert world.parent("key_evidence") == "player"


def test_a_dropped_insert_leaves_the_card_where_it_was():
    state = _state()
    world = world_for(state.package, state.facts)
    assert world.reveal("key_evidence").ok
    assert world.move("key_evidence", "player").ok
    assert world.move("player_laptop", "player").ok

    result = apply_changes(state, (_change("memory card", sw("$player.first's laptop")),))

    assert result.records == ()
    assert result.refusals == ()
    assert world.parent("key_evidence") == "player"


def test_only_an_ordinary_thing_is_a_non_holder():
    state = _state()
    world = world_for(state.package, state.facts)

    assert _ordinary_non_holder(world, "key_evidence")
    for entity_id in ("kitchen", "player", "captives", "friend_drawer", "friend_workstation"):
        assert not _ordinary_non_holder(world, entity_id)


def test_non_holder_requires_a_plain_thing_without_seating():
    class World:
        def __init__(self, *, thing=None, declared_seat=None, seats=()):
            self.thing = thing
            self.declared_seat = declared_seat
            self.seats = seats

        def is_a(self, entity_id, kind):
            return kind == "thing" and entity_id == self.thing

        def declared_seat_of(self, _entity_id):
            return self.declared_seat

        def seat_positions(self, _entity_id):
            return self.seats

    assert not _ordinary_non_holder(World(), "not-a-thing")
    assert not _ordinary_non_holder(World(thing="seat", declared_seat="truck"), "seat")
    assert not _ordinary_non_holder(World(thing="bench", seats=("left",)), "bench")


def test_a_non_holder_that_is_not_ordinary_still_refuses_the_insert(monkeypatch):
    state = _state()
    world = world_for(state.package, state.facts)
    assert world.reveal("key_evidence").ok
    assert world.move("key_evidence", "player").ok
    assert world.move("player_laptop", "player").ok

    monkeypatch.setattr("storygame.runtime.draft_changes._ordinary_non_holder", lambda _world, _entity: False)
    result = apply_changes(state, (_change("memory card", sw("$player.first's laptop")),))

    assert result.dropped_changes == ()
    assert result.refusals == ({"step": 7, "code": "move_refused", "fields": ["changes.0"]},)


def test_a_different_move_refusal_is_not_dropped(monkeypatch):
    state = _state()
    world = world_for(state.package, state.facts)
    assert world.reveal("key_evidence").ok
    assert world.move("key_evidence", "player").ok
    assert world.move("player_laptop", "player").ok
    original_world_for = __import__("storygame.runtime.draft_changes", fromlist=["world_for"]).world_for

    class FailingWorld:
        def __init__(self, wrapped):
            self._wrapped = wrapped

        def __getattr__(self, name):
            return getattr(self._wrapped, name)

        def move(self, *_args, **_kwargs):
            return SimpleNamespace(ok=False, reason="some other refusal")

    monkeypatch.setattr(
        "storygame.runtime.draft_changes.world_for",
        lambda package, facts: FailingWorld(original_world_for(package, facts)),
    )
    result = apply_changes(state, (_change("memory card", sw("$player.first's laptop")),))

    assert result.dropped_changes == ()
    assert result.refusals == ({"step": 7, "code": "move_refused", "fields": ["changes.0"]},)


def test_an_out_of_reach_place_change_is_still_refused():
    state = _state()
    world = world_for(state.package, state.facts)
    assert world.move("player_laptop", "player").ok

    result = apply_changes(state, (_change(sw("$player.first's laptop"), "outside the house"),))

    assert result.dropped_changes == ()
    assert result.refusals == ({"step": 7, "code": "out_of_reach", "fields": ["changes.0"]},)


def test_going_to_a_named_place_without_a_move_is_repaired():
    state = _state()
    world = world_for(state.package, state.facts)
    assert world.move("player", "outside_house").ok
    first = _reply(
        sw("$player.first heads back towards the house, intending to go to the kitchen."),
        about=("kitchen",),
    )
    repaired = _reply(
        sw("$player.first heads back towards the house and goes to the kitchen."),
        about=("kitchen",),
        relocates=(sw("$player.first"),),
        changes=({"op": "place", "thing": sw("$player.first"), "to": "kitchen", "by": sw("$player.first")},),
    )

    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": first},
            {"kind": "draft", "piece": 1, "reply": repaired},
        ]
    )
    result = run_draft_line(
        state,
        "Go back to the kitchen.",
        fake,
    )

    assert result.records[0].repair.attempted
    assert world_for(state.package, state.facts).parent("player") == "kitchen"
    assert (
        sw("If your story text has $player.first go there")
        in fake.log[1]["payload"]["repair"]["problems"][0]["problem"]
    )


def test_looking_about_the_current_place_needs_no_repair():
    state = _state()
    reply = _reply(sw("$player.first looks around the kitchen."), about=("kitchen",))

    result = run_draft_line(
        state,
        "Look around the kitchen.",
        FakeModel([{"kind": "draft", "piece": 1, "reply": reply}]),
    )

    assert result.records[0].repair is None


def test_about_a_possessive_place_name_is_repaired():
    state = _state()
    world = world_for(state.package, state.facts)
    assert world.move("player", "outside_house").ok
    reply = _reply(sw("$player.first looks toward $player.first's kitchen."), about=(sw("$player.first's kitchen"),))

    assert missing_player_move_names(reply, state) == ((sw("$player.first's kitchen"), 0),)


def test_about_a_bound_place_name_is_repaired():
    state = _state()
    world = world_for(state.package, state.facts)
    assert world.move("player", "outside_house").ok
    reply = _reply(sw("$player.first looks toward the kitchen."), about=("kitchen",))

    assert missing_player_move_names(reply, state) == (("kitchen", 0),)


def test_about_a_place_needs_no_repair_after_the_player_moved():
    state = _state()
    reply = _reply(
        sw("$player.first goes back outside."),
        about=("outside the house",),
        relocates=(sw("$player.first"),),
        changes=({"op": "place", "thing": sw("$player.first"), "to": "outside the house", "by": sw("$player.first")},),
    )

    assert missing_player_move_names(reply, state) == ()


def test_an_unbound_place_binding_does_not_trigger_repair(monkeypatch):
    state = _state()
    world = world_for(state.package, state.facts)
    assert world.move("player", "outside_house").ok
    reply = _reply(sw("$player.first looks toward the kitchen."), about=("not a bound name",))
    monkeypatch.setattr(
        "storygame.runtime.draft_repair._bind_place_name",
        lambda _state, _name: NameBinding("unavailable", entity_id="kitchen"),
    )

    assert missing_player_move_names(reply, state) == ()
