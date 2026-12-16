from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.facts import Fact
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw
from tests.test_draft_additions import addition, payload, place_addition, reply

ROOT = Path(__file__).parents[1]
STORY_ROOT = ROOT / "data/stories/continuity-initiative"
PLAYER = sw("$player.first")


def _state():
    package = load_story_package(STORY_ROOT)
    return state_from_snapshot(package, load_entry_snapshot(STORY_ROOT, "2B"), STORY_ROOT)


def _payload(state):
    return payload(state)


def _run(state, draft, line="Examine the archive."):
    return run_draft_line(
        state,
        line,
        FakeModel([{"kind": "draft", "piece": 1, "reply": reply(**draft)}]),
        repair_used=True,
    )


def _refusal(state, draft, code):
    before = _payload(state)
    result = _run(state, draft)
    refusal = result.records[0].refusals[0]
    assert refusal.code == code
    assert _payload(state) == before
    return result


def _place(thing, to, *, by=PLAYER, under=False):
    return {"op": "place", "thing": thing, "to": to, "by": by, "under": under}


def test_bad_parent_addition_is_dropped():
    state = _state()
    result = _run(state, {"additions": [addition(parent="build record")]})
    assert result.records[0].stop is None
    assert result.records[0].refusals[0].code == "bad_parent"


def test_still_refuses_fixed_thing_moved():
    """Pins refusal of moving a newly declared fixed thing."""
    _refusal(
        _state(),
        {
            "additions": [addition(name="fixed note", ref="new1", fixed=True)],
            "changes": [_place("new1", "records archive")],
        },
        "fixed_thing_moved",
    )


def test_unconnected_new_place_is_dropped():
    """An addition-only place refusal does not reject otherwise valid prose."""
    state = _state()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": reply(additions=[place_addition(parent="los angeles park")])},
            {
                "kind": "review",
                "piece": 1,
                "reply": {"answers_command": "yes", "changes_match": "yes", "discovery_met": None, "conflicts": []},
            },
        ]
    )
    result = run_draft_line(state, "Examine the archive.", fake, repair_used=True)
    assert result.records[0].stop is None
    assert result.records[0].refusals[0].code == "place_unconnected"


def test_still_refuses_move_character_to_a_thing_in_another_place():
    """Pins out-of-reach refusal when a character targets a thing elsewhere."""
    state = _state()
    world = world_for(state.package, state.facts)
    assert world.place("player", "friend_home").ok
    _refusal(state, {"changes": [_place("photograph", sw("$author_record.noun"))]}, "out_of_reach")
    assert world.parent("friend_photograph") == "player"


def test_drops_move_character_onto_a_plain_thing():
    """Pins the recorded drop of moving a character onto a reachable plain thing."""
    state = _state()
    result = _run(state, {"changes": [_place(PLAYER, sw("$author_record.noun"))]})
    assert result.records[0].outcome == "committed"
    assert result.records[0].refusals == []
    assert [item.model_dump() for item in result.records[0].dropped_moves] == [
        {"person": "Kristin", "target": "build record", "reason": "cannot_hold_person"}
    ]
    assert world_for(state.package, state.facts).parent("player") == "secret_system_archive"


def test_still_refuses_placing_under_a_thing_that_cannot_hold():
    """Pins dropping an under-placement on a non-holder."""
    state = _state()
    result = _run(state, {"changes": [_place("photograph", sw("$author_record.noun"), under=True)]})
    assert result.records[0].refusals == []
    assert result.records[0].dropped_changes[0].reason == "destination_cannot_hold"
    assert world_for(state.package, state.facts).parent("friend_photograph") == "player"


def test_still_refuses_placing_on_a_thing_in_another_place():
    """Pins out-of-reach refusal for a plain destination in another area."""
    state = _state()
    world = world_for(state.package, state.facts)
    assert world.place("player", "friend_home").ok
    _refusal(state, {"changes": [_place("photograph", sw("$author_record.noun"))]}, "out_of_reach")
    assert world.parent("friend_photograph") == "player"


def test_still_refuses_placing_on_a_thing_a_character_holds():
    """Pins dropping a placement on a plain destination carried by another character."""
    state = _state()
    world = world_for(state.package, state.facts)
    assert world.place("author_record", "theorist").ok
    result = _run(state, {"changes": [_place("photograph", sw("$author_record.noun"))]})
    assert result.records[0].refusals == []
    assert result.records[0].dropped_changes[0].reason == "destination_cannot_hold"
    assert world.parent("friend_photograph") == "player"


def test_still_refuses_placing_on_a_hidden_thing():
    """Pins refusal when the plain destination is hidden."""
    state = _state()
    state.facts.assert_fact(Fact(predicate="wk_hidden", subject="author_record", value="true"))
    _refusal(state, {"changes": [_place("photograph", sw("$author_record.noun"))]}, "name_not_available")


def test_still_refuses_placing_on_a_thing_in_a_closed_container():
    """Pins closed-container refusal for a non-player actor."""
    state = _state()
    world = world_for(state.package, state.facts)
    assert world.place("friend_drawer", "secret_system_archive").ok
    assert world.place("author_record", "friend_drawer").ok
    assert world.set_axis("friend_drawer", "closed").ok
    _refusal(state, {"changes": [_place("photograph", sw("$author_record.noun"), by="theorist")]}, "name_not_available")


def test_still_allows_a_new_thing_in_a_reachable_place():
    """Pins acceptance of a new thing directly in the reachable archive."""
    state = _state()
    result = _run(state, {"additions": [addition(name="archive note", parent="records archive")]})
    assert result.records[0].stop is None
    assert world_for(state.package, state.facts).resolve("archive note") is not None
