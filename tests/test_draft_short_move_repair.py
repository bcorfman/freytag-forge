"""A go-command that names a reachable place is repaired when the reply moves the player somewhere short of it."""

from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.story_words import sw
from tests.test_1a_five_run_fixes import _parent, _state
from tests.test_draft_missing_move import _reply

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _go(about: list[str], to: str | None, prose: str = sw("$player.first heads for the door.")):
    reply = _reply(prose)
    reply["attempt"]["about"] = about
    if to is not None:
        reply["changes"] = [{"op": "place", "thing": sw("$player.first"), "to": to, "by": sw("$player.first")}]
    return reply


def test_a_reply_that_stops_short_of_the_named_place_asks_for_the_full_move():
    state = _state(9, "kitchen")
    first = _go(["back yard"], "back hall")
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": first} for _ in range(2)])

    run_draft_line(state, "Go into the back yard.", fake)

    assert len(fake.log) == 2
    assert fake.log[1]["payload"]["repair"]["problems"] == [
        {
            "field": "attempt.about.0",
            "problem": (
                sw(
                    "Your reply is about side yard, but the place change moves $player.first to back "
                    "hall. If your story text "
                    "has $player.first go to side yard, change the place change to side yard. If she "
                    "stops at back hall, "
                    "rewrite the story text so it does not say or imply she is going to side yard."
                )
            ),
        }
    ]


def test_the_repair_that_moves_her_all_the_way_lands_her_in_the_named_place():
    state = _state(9, "kitchen")
    first = _go(["back yard"], "back hall")
    fixed = _go(["back yard"], "back yard", sw("$player.first walks out through the back hall into the side yard."))
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": first}, {"kind": "draft", "piece": 1, "reply": fixed}])

    run_draft_line(state, "Go into the back yard.", fake)

    assert _parent(state) == "side_yard"


def test_a_reply_that_already_moves_her_to_the_named_place_needs_no_repair():
    state = _state(9, "kitchen")
    first = _go(["back yard"], "back yard", sw("$player.first walks out into the side yard."))
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": first}])

    run_draft_line(state, "Go into the back yard.", fake)

    assert len(fake.log) == 1
    assert _parent(state) == "side_yard"


def test_a_move_when_the_command_names_no_reachable_place_needs_no_repair():
    state = _state(9, "kitchen")
    first = _go(["tea"], "back hall", sw("$player.first carries the mug to the back hall."))
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": first}])

    run_draft_line(state, "Carry the tea out of the room.", fake)

    assert len(fake.log) == 1


def test_a_reply_that_keeps_her_at_her_post_in_the_finale_is_published_unchanged():
    state, _engine = scene_engine(PACKAGE, "3C", turn_index=3)
    before = world_for(PACKAGE, state.facts).area("player")
    stays = _go(["maintenance network"], None, sw("$player.first stays at the controls and watches the water rise."))
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": stays} for _ in range(2)])

    run_draft_line(state, "Go to the maintenance network.", fake)

    assert world_for(PACKAGE, state.facts).area("player") == before
