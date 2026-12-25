"""A go-command naming exactly one reachable place is held to it by repair, never by an engine move."""

from __future__ import annotations

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from tests.test_1a_five_run_fixes import _parent, _state
from tests.test_draft_missing_move import _reply

MISSING_MOVE = (
    "Your reply is about side yard, but no change moves Kristin there. If your story text has Kristin go there, add "
    "the place change. If she stays where she is, rewrite the story text so she stays."
)


def _moved_to_the_yard():
    reply = _reply("Kristin walks through the back hall and out into the side yard.")
    reply["changes"] = [{"op": "place", "thing": "Kristin", "to": "back yard", "by": "Kristin"}]
    return reply


def _stays_put():
    return _reply("Kristin can't go directly into the back yard from here. She needs to go to the back hall first.")


def _clarifies_between_the_hall_and_the_yard():
    reply = _reply("")
    reply["clarify"] = ["back hall", "side yard"]
    return reply


def _run(command, first, second=None, *, place="kitchen"):
    state = _state(2, place)
    replies = [first] if second is None else [first, second]
    if second is None:
        replies = [first, first]
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": item} for item in replies])
    result = run_draft_line(state, command, fake)
    return state, fake, result


def test_a_go_command_answered_with_no_move_gets_one_repair_and_lands_in_the_named_place():
    state, fake, _result = _run("Go into the back yard.", _stays_put(), _moved_to_the_yard())

    assert len(fake.log) == 2
    assert fake.log[1]["payload"]["repair"]["problems"] == [{"field": "attempt.about.0", "problem": MISSING_MOVE}]
    assert _parent(state) == "side_yard"


def test_a_go_command_answered_with_a_clarify_that_lists_the_named_place_is_repaired_instead():
    state, fake, result = _run(
        "Go into the back yard.", _clarifies_between_the_hall_and_the_yard(), _moved_to_the_yard()
    )

    assert len(fake.log) == 2
    assert result.question is None
    assert _parent(state) == "side_yard"


def test_a_go_command_whose_reply_already_lands_in_the_named_place_needs_no_repair():
    state, fake, _result = _run("Go into the back yard.", _moved_to_the_yard())

    assert len(fake.log) == 1
    assert _parent(state) == "side_yard"


def test_the_engine_never_makes_the_move_when_the_repair_reply_still_stays_put():
    state, _fake, _result = _run("Go into the back yard.", _stays_put(), _stays_put())

    assert _parent(state) == "kitchen"


def test_a_clarify_stays_when_the_command_is_not_a_go_command():
    _state_after, fake, result = _run("Look at the back yard.", _clarifies_between_the_hall_and_the_yard())

    assert len(fake.log) == 1
    assert result.question is not None


def test_a_clarify_stays_when_the_command_names_no_place():
    _state_after, fake, result = _run("Go through the door.", _clarifies_between_the_hall_and_the_yard())

    assert len(fake.log) == 1
    assert result.question is not None
