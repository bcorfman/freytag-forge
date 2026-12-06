from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_repair import _REASONS
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw
from tests.test_draft_additions import addition, reply

ROOT = Path(__file__).parents[1]
STORY_ROOT = ROOT / "data/stories/continuity-initiative"


def _state():
    package = load_story_package(STORY_ROOT)
    return state_from_snapshot(package, load_entry_snapshot(STORY_ROOT, "2B"), STORY_ROOT)


def _run(state, draft, line="Put the photograph of an unknown person on the build record."):
    return run_draft_line(
        state,
        line,
        FakeModel([{"kind": "draft", "piece": 1, "reply": reply(**draft)}]),
        repair_used=True,
    )


PLAYER = sw("$player.first")


def _move(thing, to, by=PLAYER, under=False):
    return {"op": "place", "thing": thing, "to": to, "by": by, "under": under}


def test_new_placing_on_a_plain_thing_lands_where_that_thing_is():
    """The plain build record redirects the photograph into the archive."""
    state = _state()
    result = _run(state, {"changes": [_move("photograph of an unknown person", sw("$author_record.noun"))]})
    assert result.records[0].outcome == "committed"
    assert world_for(state.package, state.facts).parent("friend_photograph") == "secret_system_archive"


def test_new_redirect_is_recorded():
    """A redirected placement records the original destination."""
    state = _state()
    result = _run(state, {"changes": [_move("photograph of an unknown person", sw("$author_record.noun"))]})
    place = next((change for change in result.records[0].changes if change.op == "place"), None)
    assert place is not None
    assert place.redirected_from == "author_record"


def test_new_placing_on_a_plain_thing_inside_an_open_container_lands_in_that_container():
    """A plain target inside an open container redirects only to that container."""
    state = _state()
    world = world_for(state.package, state.facts)
    assert world.place("friend_drawer", "secret_system_archive").ok
    assert world.place("author_record", "friend_drawer").ok
    assert world.set_axis("friend_drawer", "open").ok
    result = _run(
        state,
        {"changes": [_move("photograph", sw("$author_record.noun"))]},
        "Put the photograph of an unknown person on the build record.",
    )
    assert result.records[0].outcome == "committed"
    assert world_for(state.package, state.facts).parent("friend_photograph") == "friend_drawer"


def test_new_new_thing_in_an_unreachable_place_is_refused():
    """An addition below an unreachable open container is refused by parent reachability."""
    state = _state()
    world = world_for(state.package, state.facts)
    assert world.place("friend_drawer", "friend_home").ok
    assert world.set_axis("friend_drawer", "open").ok
    result = _run(
        state,
        {"additions": [addition(name="unreachable note", parent="drawer")]},
        "Examine the drawer.",
    )
    refusal = result.records[0].refusals[0] if result.records[0].refusals else None
    assert refusal is not None and refusal.code == "parent_unreachable"
    assert refusal.fields == ["additions.0.parent"]
    assert world_for(state.package, state.facts).resolve("unreachable note") is None


def test_new_new_thing_in_an_unreachable_place_has_a_repair_sentence():
    """The new parent-unreachable guard has a repair sentence."""
    assert "parent_unreachable" in _REASONS
