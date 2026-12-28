from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import _prepare_seated_use, run_draft_line
from storygame.runtime.draft_wire import render_draft
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _state(*, seated: bool = False, outside: bool = False) -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    world = world_for(PACKAGE, state.facts)
    if outside:
        assert world.move("player", "outside_house").ok
    if seated:
        assert world.move("player", "truck_driver_seat").ok
    return state


def _reply(prose: str, *, about=(), relocates=(), changes=(), discovery=None):
    return {
        "prose": prose,
        "attempt": {"about": list(about), "relocates": list(relocates)},
        "clarify": [],
        "additions": [],
        "changes": list(changes),
        "commitments": [],
        "discovery": discovery,
    }


def _review(*, discovery_met="no", conflicts=(), answers_command="yes", changes_match="yes"):
    return {
        "answers_command": answers_command,
        "changes_match": changes_match,
        "discovery_met": discovery_met,
        "conflicts": [
            {"caused_by": "draft", "draft_words": "the draft", "fact": "f1", "uncertain": False} for _ in conflicts
        ],
    }


def _run(state, command, reply):
    return run_draft_line(state, command, FakeModel([{"kind": "draft", "piece": 1, "reply": reply}]))


def test_sitting_in_the_workstation_chair_does_not_append_a_second_sitting_line():
    state = _state()
    assert world_for(PACKAGE, state.facts).set_axis("workstation_chair", "upright").ok
    prose = sw("$player.first sits down in the wooden chair.")

    result = _run(
        state,
        "Sit in the wooden chair.",
        _reply(
            prose,
            about=("wooden chair",),
            relocates=(sw("$player.first"),),
            changes=({"op": "place", "thing": sw("$player.first"), "to": "wooden chair", "by": sw("$player.first")},),
        ),
    )

    assert result.published == prose
    assert world_for(PACKAGE, state.facts).current_seat("player") == "workstation_chair"


def test_examining_the_mug_while_seated_does_not_repeat_sitting():
    state = _state()
    world = world_for(PACKAGE, state.facts)
    assert world.set_axis("workstation_chair", "upright").ok
    assert world.move("player", "workstation_chair").ok
    prose = sw("$player.first looks at the mug.")

    result = _run(state, "Examine the mug.", _reply(prose, about=("mug",)))

    assert result.published == prose
    assert world_for(PACKAGE, state.facts).current_seat("player") == "workstation_chair"


def test_going_to_the_truck_from_indoors_seats_her():
    state = _state()
    result = _run(
        state,
        "Go to the truck.",
        _reply(sw("$player.first goes to her truck."), about=("truck",), relocates=(sw("$player.first"),), changes=()),
    )
    assert world_for(PACKAGE, state.facts).parent("player") == "truck_driver_seat"
    assert result.records[0].outcome == "committed"


def test_naming_the_drivers_seat_from_indoors_seats_her():
    state = _state()
    result = _run(
        state,
        "Go to the driver's seat.",
        _reply(
            sw("$player.first takes the driver's seat."),
            about=("driver's seat",),
            relocates=(sw("$player.first"),),
            changes=({"op": "place", "thing": sw("$player.first"), "to": "driver's seat", "by": sw("$player.first")},),
        ),
    )
    assert world_for(PACKAGE, state.facts).parent("player") == "truck_driver_seat"
    assert result.records[0].outcome == "committed"


def test_route_walk_already_boards_before_the_model_reply():
    state = _state()
    result = _run(
        state,
        "Go to the truck.",
        _reply(sw("$player.first goes to her truck."), about=("truck",), relocates=(sw("$player.first"),), changes=()),
    )
    assert not result.records[0].changes


def test_going_to_the_truck_seats_her_when_the_reply_reports_no_move():
    state = _state()
    result = _run(state, "Head out to the truck.", _reply(sw("$player.first stays in the kitchen.")))

    assert world_for(PACKAGE, state.facts).parent("player") == "truck_driver_seat"
    assert result.records[0].outcome == "committed"


def test_a_reported_walk_outside_still_seats_her():
    state = _state()
    result = _run(
        state,
        "Go to the truck.",
        _reply(
            sw("$player.first walks outside."),
            changes=({"op": "place", "thing": sw("$player.first"), "to": "outside", "by": sw("$player.first")},),
        ),
    )

    assert world_for(PACKAGE, state.facts).parent("player") == "truck_driver_seat"
    assert result.records[0].outcome == "committed"


def test_part_of_the_vehicles_name_does_not_seat_her():
    state = _state()
    result = _run(state, sw("Go to $player.first's old apartment."), _reply(sw("$player.first goes to her apartment.")))

    assert world_for(PACKAGE, state.facts).parent("player") == "kitchen"
    assert result.records[0].outcome == "committed"


def test_looking_or_asking_about_the_truck_moves_nobody():
    for command in ("Look at the truck.", sw("Ask $neighbor.first about the truck.")):
        state = _state()
        result = _run(state, command, _reply(sw("$player.first considers the truck.")))

        assert world_for(PACKAGE, state.facts).parent("player") == "kitchen"
        assert result.records[0].outcome == "committed"


def test_looking_at_the_truck_adds_no_move():
    state = _state()
    result = _run(state, "Look at the truck.", _reply(sw("$player.first looks at her truck."), about=("truck",)))
    assert world_for(PACKAGE, state.facts).parent("player") == "kitchen"
    assert result.records[0].outcome == "committed"


def test_getting_out_of_the_truck_does_not_reseat_her():
    state = _state(seated=True)
    result = _run(
        state,
        "Get out of the truck.",
        _reply(
            sw("$player.first gets out of the truck."),
            about=("truck",),
            relocates=(sw("$player.first"),),
            changes=({"op": "place", "thing": sw("$player.first"), "to": "outside", "by": sw("$player.first")},),
        ),
    )
    assert world_for(PACKAGE, state.facts).parent("player") == "outside_house"
    assert result.records[0].outcome == "committed"


def test_reading_the_card_indoors_without_the_laptop_moves_nobody_and_offers_nothing():
    state = _state()
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-B")
    world = world_for(PACKAGE, state.facts)
    assert world.move("friend_phone", "player").ok
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first looks at the card."))}])
    result = run_draft_line(state, "Read the files on the memory card.", fake)
    assert world_for(PACKAGE, state.facts).parent("player") == "kitchen"
    assert world_for(PACKAGE, state.facts).parent("friend_phone") == "player"
    assert "k_sl_1a_b_r1" not in fake.requests[0].handles.values()
    assert result.records[0].outcome == "committed"


def test_the_card_is_readable_indoors_once_she_brings_the_laptop_in():
    state = _state(seated=True)
    world = world_for(PACKAGE, state.facts)
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-B")
    assert world.move("friend_phone", "player").ok
    take = _run(
        state,
        "Take my laptop.",
        _reply(
            sw("$player.first picks up her laptop."),
            about=("laptop",),
            changes=({"op": "place", "thing": "laptop", "to": sw("$player.first"), "by": sw("$player.first")},),
        ),
    )
    assert take.records[0].outcome == "committed"
    assert world_for(PACKAGE, state.facts).holder("player_laptop") == "player"
    _run(
        state,
        "Go inside.",
        _reply(
            sw("$player.first goes back inside."),
            about=("inside",),
            relocates=(sw("$player.first"),),
            changes=({"op": "place", "thing": sw("$player.first"), "to": "inside", "by": sw("$player.first")},),
        ),
    )
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first reads the card."))},
            {"kind": "review", "piece": 1, "reply": _review()},
        ]
    )
    result = run_draft_line(state, "Read the files on the memory card.", fake)
    assert world_for(PACKAGE, state.facts).parent("player") == "friend_home"
    assert "k_sl_1a_b_r1" in fake.requests[0].handles.values()
    assert result.records[0].outcome == "committed"


def test_plugging_the_card_in_from_the_seat_opens_the_laptop_and_offers_the_files():
    state = _state(seated=True)
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-B")
    world = world_for(PACKAGE, state.facts)
    assert world.move("friend_phone", "player").ok
    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": _reply(sw("$player.first plugs in the card."), discovery="o:k_sl_1a_b_r1"),
            },
            {"kind": "review", "piece": 1, "reply": _review()},
        ]
    )
    result = run_draft_line(state, "Plug the memory card into the laptop.", fake)
    assert world_for(PACKAGE, state.facts).axis_values("player_laptop")["closed"] == "open"
    assert "k_sl_1a_b_r1" in fake.requests[0].handles.values()
    assert result.records[0].outcome == "committed"


def test_plugging_the_card_in_reads_it_whatever_the_reviewer_says():
    state = _state(seated=True)
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-B")
    world = world_for(PACKAGE, state.facts)
    assert world.move("friend_phone", "player").ok
    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": _reply(sw("$player.first plugs in the card."), discovery="o:k_sl_1a_b_r1"),
            },
            {"kind": "review", "piece": 1, "reply": _review(conflicts=(True,))},
        ]
    )

    result = run_draft_line(state, "Plug the memory card into the laptop.", fake)

    assert "k_sl_1a_b_r1" in fake.requests[0].handles.values()
    assert result.records[0].outcome == "committed"
    assert result.records[0].discovery.granted is True


def test_reading_the_card_at_the_laptop_needs_no_claim_from_the_reply():
    state = _state(seated=True)
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-B")
    world = world_for(PACKAGE, state.facts)
    assert world.move("friend_phone", "player").ok
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first reads the card."))},
            {"kind": "review", "piece": 1, "reply": _review()},
        ]
    )

    result = run_draft_line(state, "Read the memory card.", fake)

    assert result.records[0].outcome == "committed"
    assert "k_sl_1a_b_r1" in fake.requests[0].handles.values()
    assert [request.kind for request in fake.requests] == ["draft"]


def test_nothing_is_granted_when_the_laptop_is_out_of_reach_or_the_card_is_not_used():
    for command, move_laptop in (("Read the memory card.", True), ("Show the memory card.", False)):
        state = _state(seated=True)
        state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
        state.active_event_ids.add("SL-1A-B")
        world = world_for(PACKAGE, state.facts)
        assert world.move("friend_phone", "player").ok
        if move_laptop:
            assert world.move("player_laptop", "kitchen").ok
        fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first looks at the card."))}])

        result = run_draft_line(state, command, fake)

        assert result.records[0].discovery is None


def test_please_prefix_still_opens_the_laptop_for_a_card_command():
    state = _state(seated=True)
    world = world_for(PACKAGE, state.facts)
    assert world.move("friend_phone", "player").ok
    _prepare_seated_use(state, "Please plug the memory card into the laptop.")
    assert world_for(PACKAGE, state.facts).axis_values("player_laptop")["closed"] == "open"


def test_phone_name_is_required_for_laptop_preparation():
    state = _state(seated=True)
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-B")
    world = world_for(PACKAGE, state.facts)
    assert world.move("friend_phone", "player").ok
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first checks the laptop."))},
            {"kind": "review", "piece": 1, "reply": _review()},
        ]
    )
    run_draft_line(state, sw("Read $friend.first's phone."), fake)
    assert "k_sl_1a_b_r1" in fake.requests[0].handles.values()
    assert world_for(PACKAGE, state.facts).axis_values("player_laptop")["closed"] == "open"


def test_plugging_without_naming_the_laptop_does_not_open_it():
    state = _state(seated=True)
    world = world_for(PACKAGE, state.facts)
    assert world.move("friend_phone", "player").ok
    _prepare_seated_use(state, "Plug the memory card in.")
    assert world_for(PACKAGE, state.facts).axis_values("player_laptop")["closed"] == "closed"


def test_card_use_does_not_open_an_unreachable_laptop():
    state = _state(seated=True)
    world = world_for(PACKAGE, state.facts)
    assert world.move("friend_phone", "player").ok
    assert world.move("player_laptop", "kitchen").ok
    _prepare_seated_use(state, "Read the memory card.")
    assert world_for(PACKAGE, state.facts).axis_values("player_laptop")["closed"] == "closed"


def test_an_unrelated_held_item_does_not_open_the_laptop():
    state = _state(seated=True)
    world = world_for(PACKAGE, state.facts)
    assert world.move("player_watch", "player").ok
    _prepare_seated_use(state, "Read my watch.")
    assert world_for(PACKAGE, state.facts).axis_values("player_laptop")["closed"] == "closed"


def test_unlisted_card_verb_does_not_open_the_laptop():
    state = _state(seated=True)
    world = world_for(PACKAGE, state.facts)
    assert world.move("friend_phone", "player").ok
    _prepare_seated_use(state, "Study the memory card.")
    assert world_for(PACKAGE, state.facts).axis_values("player_laptop")["closed"] == "closed"


def test_the_reply_says_she_is_in_the_drivers_seat():
    state = _state()
    result = _run(
        state,
        "Go to the truck.",
        _reply(sw("$player.first goes to her truck."), about=("truck",), relocates=(sw("$player.first"),)),
    )
    assert sw("$player.first gets into the driver's seat of her truck.") in result.published


def test_from_the_drivers_seat_the_files_are_offered_without_holding_the_laptop():
    state = _state(seated=True)
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-B")
    world = world_for(PACKAGE, state.facts)
    assert world.move("friend_phone", "player").ok
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first reads the card."))},
            {"kind": "review", "piece": 1, "reply": _review()},
        ]
    )
    run_draft_line(state, "Read the files on the memory card.", fake)
    assert world.parent("player_laptop") == "truck_center_console"
    assert "k_sl_1a_b_r1" in fake.requests[0].handles.values()


def test_the_player_line_names_her_seat():
    state = _state(seated=True)
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first checks the truck."))}])
    run_draft_line(state, "Look at the truck.", fake)
    _, user = render_draft(dict(fake.requests[0].payload))
    assert sw("- $player.first. Place: driver's seat, outside the house.") in user


def test_she_can_walk_back_into_the_house_from_the_seat():
    state = _state(seated=True)
    result = _run(
        state,
        "Go inside.",
        _reply(
            sw("$player.first goes back inside."),
            about=("inside",),
            relocates=(sw("$player.first"),),
            changes=({"op": "place", "thing": sw("$player.first"), "to": "inside", "by": sw("$player.first")},),
        ),
    )
    assert world_for(PACKAGE, state.facts).parent("player") == "friend_home"
    assert result.records[0].outcome == "committed"


def test_an_unreachable_vehicle_is_still_refused():
    state = _state()
    world = world_for(PACKAGE, state.facts)
    assert world.move("player_truck", "los_angeles_park").ok
    reply = _reply(
        sw("$player.first cannot get there."),
        about=("truck",),
        relocates=(sw("$player.first"),),
        changes=({"op": "place", "thing": sw("$player.first"), "to": "truck", "by": sw("$player.first")},),
    )
    result = run_draft_line(
        state,
        "Go to the truck.",
        FakeModel([{"kind": "draft", "piece": 1, "reply": reply}, {"kind": "draft", "piece": 1, "reply": reply}]),
    )
    assert world_for(PACKAGE, state.facts).parent("player") == "kitchen"
    assert result.records[0].outcome != "committed"
