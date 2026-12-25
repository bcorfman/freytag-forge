from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.draft_repair import MAX_LINE_CALLS
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]
STORY_ROOT = ROOT / "data/stories/continuity-initiative"
PACKAGE = load_story_package(STORY_ROOT)
REVIEW = json.dumps({"discovery_met": "yes", "answers_command": "yes", "changes_match": "yes", "conflicts": []})


def _state(*, package=PACKAGE, seated: bool = True):
    state = state_from_snapshot(package, load_entry_snapshot(STORY_ROOT, "1A"), STORY_ROOT)
    state.turn_index = 8
    world = world_for(package, state.facts)
    if seated:
        assert world.move("player", "truck_driver_seat").ok
    return state


def _model(prose: str = "Claire waits and listens.", about: list[str] | None = None):
    reply = {
        "prose": prose,
        "attempt": {"about": about or [], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }

    def respond(request):
        return REVIEW if request.kind == "review" else json.dumps(reply)

    return respond


def _parent(state) -> str | None:
    return world_for(state.package, state.facts).parent("player")


def test_stand_from_seat_talk_to_frank_commits_standing_text_and_authored_fence_line():
    state = _state()
    model = _model(
        "Frank stands at the fence with his hands in his jacket. His wife is one of the missing, and he has not slept. "
        "Near 3:40 he saw two vans with no markings he could read, and two men with a clipboard checking the addresses "
        "up and down the street. They skipped the house next door. He says he is not sure what he saw, and he asks "
        "Claire not to tell the patrol he talked.",
        ["Frank"],
    )

    result = run_draft_line(state, "Talk to Frank.", model)

    assert _parent(state) == "outside_house"
    assert result.published.startswith("Claire got out of the truck.")
    assert "Frank stands at the fence with his hands in his jacket." in result.published
    assert "Near 3:40 he saw two vans" in result.published


def test_stand_from_seat_look_at_frank_stays_seated():
    state = _state()

    run_draft_line(state, "Look at Frank.", _model())

    assert _parent(state) == "truck_driver_seat"


def test_stand_from_seat_start_the_truck_stays_seated():
    state = _state()

    run_draft_line(state, "Start the truck.", _model())

    assert _parent(state) == "truck_driver_seat"


def test_stand_from_seat_command_naming_only_held_item_stays_seated():
    state = _state()

    run_draft_line(state, "Use Claire's phone.", _model())

    assert _parent(state) == "truck_driver_seat"


def test_stand_from_seat_look_around_stays_seated():
    state = _state()

    run_draft_line(state, "Look around.", _model())

    assert _parent(state) == "truck_driver_seat"


def test_stand_from_seat_frank_command_when_not_seated_has_no_stand_sentence():
    state = _state(seated=False)

    result = run_draft_line(state, "Talk to Frank.", _model("Claire talks to Frank.", ["Frank"]))

    assert _parent(state) == "kitchen"
    assert "got out of the truck" not in result.published


def test_stand_from_seat_without_leave_text_still_moves_without_sentence():
    items = tuple(
        item.model_copy(update={"leave_text": None}) if item.id == "truck_driver_seat" else item
        for item in PACKAGE.world.items
    )
    package = PACKAGE.model_copy(update={"world": PACKAGE.world.model_copy(update={"items": items})})
    state = _state(package=package)

    result = run_draft_line(state, "Talk to Frank.", _model("Claire talks to Frank.", ["Frank"]))

    assert _parent(state) == "outside_house"
    assert "got out of the truck" not in result.published


def test_stand_from_seat_refused_turn_does_not_move():
    state = _state()
    result = run_draft_line(state, "Talk to Frank.", lambda _request: "not json", repair_used=True)

    assert result.records[-1].outcome != "committed"
    assert _parent(state) == "truck_driver_seat"


def test_stand_from_seat_call_limit_does_not_move():
    state = _state()

    result = run_draft_line(state, "Talk to Frank.", _model(), calls_used=MAX_LINE_CALLS)

    assert result.records[-1].stopped_by_call_limit
    assert _parent(state) == "truck_driver_seat"


@pytest.mark.parametrize("command", ["Drive to the park.", "Get in the truck."])
def test_stand_from_seat_driving_or_boarding_commands_are_not_preceded_by_standing(command: str):
    state = _state()

    result = run_draft_line(state, command, _model())

    assert _parent(state) == "truck_driver_seat"
    assert not result.published.startswith("Claire got out of the truck.")
