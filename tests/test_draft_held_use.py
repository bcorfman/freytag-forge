from __future__ import annotations

from pathlib import Path

import storygame.runtime.draft_turn as draft_turn
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_request import build_draft_payload
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.entry_snapshots import check_entry_snapshots, load_entry_snapshot, state_from_snapshot
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]
STORY_ROOT = ROOT / "data/stories/continuity-initiative"
PACKAGE = load_story_package(STORY_ROOT)
COMMAND = "Read the text on Josephine's phone."


def _state(scene_id: str = "1A") -> RuntimeState:
    return state_from_snapshot(
        PACKAGE,
        load_entry_snapshot(STORY_ROOT, scene_id),
        STORY_ROOT,
    )


def _reply(*, prose: str, about: list[str], changes: list[dict] | None = None) -> dict:
    return {
        "prose": prose,
        "attempt": {"about": about, "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": changes or [],
        "commitments": [],
        "discovery": None,
    }


def _model(reply: dict) -> FakeModel:
    return FakeModel([{"kind": "draft", "piece": 1, "reply": reply}])


def test_held_use_picks_up_named_phone_before_request_and_commit() -> None:
    state = _state()
    model = _model(_reply(prose="Claire reads the text on Josephine's phone.", about=["Josephine's phone"]))

    result = run_draft_line(state, COMMAND, model)

    request = model.requests[0].payload
    phone = next(row for row in request["scene"]["things"] if row["name"] == "Josephine's phone")
    assert request["command"] == COMMAND
    assert phone["held_by"] == "Claire"
    assert "placed" not in phone
    assert world_for(state.package, state.facts).holder("friend_phone") == "player"
    assert result.records[-1].outcome == "committed"


def test_a_take_verb_command_is_not_given_an_engine_pickup() -> None:
    state = _state()
    command = "Lift Josephine's phone."
    model = _model(_reply(prose="Claire lifts Josephine's phone.", about=["Josephine's phone"]))

    run_draft_line(state, command, model)

    request = model.requests[0].payload
    phone = next(row for row in request["scene"]["things"] if row["name"] == "Josephine's phone")
    assert request["command"] == command
    assert "Claire picked up" not in request["command"]
    assert phone.get("held_by") is None


def test_held_use_command_is_sent_alone() -> None:
    state = _state()
    model = _model(_reply(prose="Claire reads the text on Josephine's phone.", about=["Josephine's phone"]))

    run_draft_line(state, COMMAND, model)

    request = model.requests[0].payload
    assert request["command"] == COMMAND
    assert "picked up" not in str(request)


def test_request_things_list_has_the_phone_held_by_claire() -> None:
    state = _state()
    model = _model(_reply(prose="Claire reads the text on Josephine's phone.", about=["Josephine's phone"]))

    run_draft_line(state, COMMAND, model)

    phone = next(row for row in model.requests[0].payload["scene"]["things"] if row["name"] == "Josephine's phone")
    assert phone["held_by"] == "Claire"
    assert "kitchen floor" not in str(phone)


def test_phone_stays_in_claires_hands_after_the_turn() -> None:
    state = _state()
    model = _model(_reply(prose="Claire reads the text on Josephine's phone.", about=["Josephine's phone"]))

    run_draft_line(state, COMMAND, model)

    assert world_for(state.package, state.facts).parent("friend_phone") == state.package.world.protagonist_id


def test_laptop_is_sent_alone_too() -> None:
    state = _state("1C")
    command = "Lift the lid of my laptop."
    model = _model(_reply(prose="Claire lifts the lid of her laptop.", about=["Claire's laptop"]))
    assert world_for(state.package, state.facts).move("player_laptop", state.package.world.protagonist_id).ok

    run_draft_line(state, command, model)

    request = model.requests[0].payload
    laptop = next(row for row in request["scene"]["things"] if row["name"] == "Claire's laptop")
    assert request["command"] == command
    assert laptop["held_by"] == "Claire"


def test_every_take_verb_skips_the_engine_pickup() -> None:
    for command in (
        "Take Josephine's phone.",
        "Grab Josephine's phone.",
        "Pick up Josephine's phone.",
        "Get Josephine's phone.",
        "Collect Josephine's phone.",
        "Hold Josephine's phone.",
    ):
        state = _state()
        model = _model(_reply(prose="Claire handles Josephine's phone.", about=["Josephine's phone"]))

        run_draft_line(state, command, model)

        request = model.requests[0].payload
        phone = next(row for row in request["scene"]["things"] if row["name"] == "Josephine's phone")
        assert request["command"] == command
        assert phone.get("held_by") is None


def test_a_please_take_verb_command_is_still_passed_through_unchanged() -> None:
    state = _state()
    command = "  PLEASE Lift Josephine's phone.  "
    model = _model(_reply(prose="Claire lifts Josephine's phone.", about=["Josephine's phone"]))

    run_draft_line(state, command, model)

    request = model.requests[0].payload
    phone = next(row for row in request["scene"]["things"] if row["name"] == "Josephine's phone")
    assert request["command"] == command
    assert phone.get("held_by") is None


def test_an_exact_take_verb_is_not_treated_as_a_phone_use(monkeypatch) -> None:
    state = _state()
    monkeypatch.setattr(draft_turn, "_command_names_thing", lambda *_args: True)

    command = "lift"
    assert draft_turn._prepare_held_use(state, command) == command
    assert world_for(state.package, state.facts).parent("friend_phone") == "kitchen"


def test_other_phone_commands_still_get_the_engine_pickup() -> None:
    for command in ("Read the text on Josephine's phone.", "Wipe the screen of Josephine's phone."):
        state = _state()
        model = _model(_reply(prose="Claire uses Josephine's phone.", about=["Josephine's phone"]))

        run_draft_line(state, command, model)

        assert model.requests[0].payload["command"] == command


def test_a_command_that_merely_contains_a_take_verb_still_gets_the_pickup() -> None:
    state = _state()
    command = "Read the text on Josephine's phone before you lift it."
    model = _model(_reply(prose="Claire reads Josephine's phone.", about=["Josephine's phone"]))

    run_draft_line(state, command, model)

    assert model.requests[0].payload["command"] == command


def test_a_held_use_request_is_narrowed_on_the_players_words() -> None:
    state = _state()
    model = _model(_reply(prose="Claire opens Josephine's phone.", about=["Josephine's phone"]))

    run_draft_line(state, "Open Josephine's phone.", model)

    payload = model.requests[0].payload
    assert payload["command"] == "Open Josephine's phone."
    assert "state" not in payload["reply_format"]["changes"]
    claire = next(row for row in payload["scene"]["people"] if row["name"] == "Claire")
    assert all("can_be" not in condition for condition in claire.get("conditions", []))


def test_a_held_use_request_things_match_the_bare_line_request() -> None:
    held_state = _state()
    held_model = _model(_reply(prose="Claire opens Josephine's phone.", about=["Josephine's phone"]))

    run_draft_line(held_state, "Open Josephine's phone.", held_model)
    bare_world = world_for(held_state.package, held_state.facts)
    assert bare_world.move("friend_phone", "player").ok
    projection = KnowledgeProjector().project(held_state, PLAYER_AUDIENCE, "")
    bare_payload = build_draft_payload(held_state, command="Open Josephine's phone.", projection=projection)

    held_payload = held_model.requests[0].payload
    assert held_payload["scene"]["things"] == bare_payload["scene"]["things"]
    assert held_payload["scene"]["people"] == bare_payload["scene"]["people"]


def test_a_held_use_line_that_names_a_person_still_shows_that_persons_values() -> None:
    state = _state()
    assert world_for(state.package, state.facts).move("neighbor", "kitchen").ok
    model = _model(_reply(prose="Claire shows the phone to Frank.", about=["Josephine's phone", "Frank"]))

    run_draft_line(state, "Show Josephine's phone to Frank.", model)

    frank = next(row for row in model.requests[0].payload["scene"]["people"] if row["name"] == "Frank")
    assert any("can_be" in condition for condition in frank.get("conditions", []))


def test_held_use_does_not_add_step_for_phone_already_held() -> None:
    state = _state()
    world = world_for(state.package, state.facts)
    assert world.move("friend_phone", "player").ok
    model = _model(_reply(prose="Claire reads the text on Josephine's phone.", about=["Josephine's phone"]))

    run_draft_line(state, COMMAND, model)

    request = model.requests[0].payload
    assert request["command"] == COMMAND
    assert next(row for row in request["scene"]["things"] if row["name"] == "Josephine's phone")["held_by"] == "Claire"


def test_held_use_does_not_pick_up_an_unnamed_phone() -> None:
    state = _state()
    model = _model(_reply(prose="Claire reads the wall calendar.", about=["wall calendar"]))

    run_draft_line(state, "Read the wall calendar.", model)

    assert model.requests[0].payload["command"] == "Read the wall calendar."
    assert world_for(state.package, state.facts).parent("friend_phone") == "kitchen"


def test_held_use_failed_line_leaves_phone_in_place() -> None:
    state = _state()
    before = world_for(state.package, state.facts).parent("friend_phone")
    model = _model(
        _reply(
            prose="Claire tries to move the phone.",
            about=["Josephine's phone"],
            changes=[
                {"op": "place", "thing": "Josephine's phone", "to": "nowhere", "by": "Claire"},
            ],
        )
    )

    result = run_draft_line(state, COMMAND, model, repair_used=True)

    assert result.records[-1].stop == "piece_failure"
    assert world_for(state.package, state.facts).parent("friend_phone") == before


def test_held_use_ignores_a_named_thing_without_use_held() -> None:
    state = _state()
    model = _model(_reply(prose="Claire reads the mug of tea.", about=["mug of tea"]))

    run_draft_line(state, "Read the mug of tea.", model)

    assert model.requests[0].payload["command"] == "Read the mug of tea."
    assert world_for(state.package, state.facts).holder("friend_tea_mug") is None


def test_held_use_package_field_and_entry_snapshots() -> None:
    phone = next(item for item in PACKAGE.world.items if item.id == "friend_phone")

    assert phone.use_held is True
    assert check_entry_snapshots(STORY_ROOT) == [
        "carry-in gate problem: scene 3A fact case_handed_over consumer k_sl_3a_j_r1 is not supplied"
    ]
