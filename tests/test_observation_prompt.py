from __future__ import annotations

import importlib.util
import re
import socket
from pathlib import Path

import pytest

from storygame.runtime.capture import WorldCapture, build_capture_provider
from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.observation import ObservationRequest
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_source.helpers import compiled_story_copy, patch_source
from tests.story_words import sw

ROOT = Path(__file__).parents[1]
PACKAGE_ROOT = ROOT / "data/stories/continuity-initiative"
PACKAGE = load_story_package(PACKAGE_ROOT)
PROBE_PATH = ROOT / "scripts/ringer/transcript_1a/boarding_probe.py"
PROBE_SPEC = importlib.util.spec_from_file_location("boarding_probe", PROBE_PATH)
assert PROBE_SPEC is not None and PROBE_SPEC.loader is not None
boarding_probe = importlib.util.module_from_spec(PROBE_SPEC)
PROBE_SPEC.loader.exec_module(boarding_probe)


@pytest.fixture(autouse=True)
def no_sockets(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "https://w.example")

    def fail_socket(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("network access is forbidden in observation prompt tests")

    monkeypatch.setattr(socket, "socket", fail_socket)


def _capture(
    command: str,
    request: ObservationRequest | None,
    *,
    move_laptop_to_kristin: bool = False,
) -> tuple[str, object, object]:
    state = boarding_probe._state_at(PACKAGE, "outside_house")
    with boarding_probe._stub_jev(), boarding_probe._stub_item_facts():
        provider = build_capture_provider(state)
        provider.observe_automatically = False
        provider.observation_request = request
        world = world_for(PACKAGE, state.facts)
        if move_laptop_to_kristin:
            assert world.move("player_laptop", "player").ok

        captured: dict[str, str] = {}

        def dispatch(system: str, user: dict[str, object]) -> dict[str, object]:
            captured["system"] = system
            captured["user"] = provider._section_user_prompt(user)
            return {"segments": [], "selected_knowledge_ids": []}

        provider._dispatch = dispatch
        ask = boarding_probe._boarding_ask
        if request is not None and request.kind == "none":

            def ask(_state, questions):
                return {question: {"noul": 0.0} for question in questions}

        WorldCapture(provider, ask).before_turn(command)
        if request is None:
            CloudflareTurnProvider.__call__(provider, command)
        else:
            provider(command)

    assert "user" in captured
    return captured["user"], provider, world_for(PACKAGE, state.facts)


def test_manual_observation_request_off_keeps_legacy_prompt_shape() -> None:
    actual, _provider, _world = _capture("Go to the truck.", None)

    assert "- Just before this:" in actual
    assert sw("THINGS:\n- $player.first. Place: driver's seat.") in actual
    assert sw("$player.first's laptop") not in actual.split("THINGS:", 1)[1].split("CONSTRAINTS:", 1)[0]


def test_observation_request_projects_entering_context_and_calls_narrator() -> None:
    user, provider, _world = _capture(
        "Enter the truck.",
        ObservationRequest("Enter the truck.", "enter", "player_truck"),
    )

    assert provider.last_turn_engine_text is False
    assert sw("- $player.first's laptop. Place: center console.") in user
    assert "- Enter the truck." not in user
    assert user.count("- Already done:") == 1
    assert sw("Already done: $player.first gets into the driver's seat of her truck.") in user
    assert (
        sw(
            "- Show these in your reply: $player.first's laptop, $player.first's phone, "
            "$player.first's watch, truck radio."
        )
        in user
    )


def test_observation_request_uses_current_holder_not_stale_place() -> None:
    user, _provider, _world = _capture(
        "Enter the truck.",
        ObservationRequest("Enter the truck.", "enter", "player_truck"),
        move_laptop_to_kristin=True,
    )

    assert sw("- $player.first's laptop. Held by:") in user
    assert sw("$player.first's laptop. Place: center console.") not in user


def test_observation_request_never_exposes_hidden_story_item() -> None:
    user, _provider, _world = _capture(
        "Enter the truck.",
        ObservationRequest("Enter the truck.", "enter", "player_truck"),
    )

    assert sw("$friend.first's $key_evidence.noun") not in user
    assert "key_evidence" not in user


def test_non_observation_action_adds_no_projection_lines() -> None:
    user, _provider, _world = _capture(
        "Approach the truck.",
        ObservationRequest("Approach the truck.", "none", "player_truck"),
    )

    assert sw("$player.first's laptop") not in user
    assert "Show these in your reply:" not in user


def test_observation_prompt_is_deterministic() -> None:
    request = ObservationRequest("Enter the truck.", "enter", "player_truck")

    first, _provider, _world = _capture("Enter the truck.", request)
    second, _provider, _world = _capture("Enter the truck.", request)

    assert first == second


def test_observation_added_lines_do_not_contain_entity_ids() -> None:
    user, _provider, world = _capture(
        "Enter the truck.",
        ObservationRequest("Enter the truck.", "enter", "player_truck"),
    )
    added_lines = [
        line
        for line in user.splitlines()
        if sw("$player.first's laptop") in line or "Show these in your reply:" in line
    ]

    for entity_id in world.entity_ids():
        assert all(re.search(rf"(?<!\w){re.escape(entity_id)}(?!\w)", line) is None for line in added_lines)


def test_observation_request_excludes_boarding_notice_from_completed_actions() -> None:
    user, _provider, _world = _capture(
        "Enter the truck.",
        ObservationRequest("Enter the truck.", "enter", "player_truck"),
    )

    assert sw("- Already done: $player.first gets into the driver's seat of her truck.") in user
    assert (
        sw(
            "Already done: $player.first gets into the driver's seat of her truck. $player.first's laptop sits on "
            "the center console."
        )
        not in user
    )
    assert sw("- $player.first's laptop. Place: center console.") in user


def test_default_prompt_keeps_boarding_notice_in_completed_actions() -> None:
    user, _provider, _world = _capture("Enter the truck.", None)

    assert (
        sw(
            "- Just before this: $player.first gets into the driver's seat of her truck. "
            "$player.first's laptop sits on "
            "the center console."
        )
        in user
    )


def test_observation_prompt_without_notice_steps_keeps_only_the_seat_step(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from storygame.runtime import capture as capture_module
    from storygame.runtime.seating import SeatingResult

    original_board_vehicle = capture_module.board_vehicle

    def board_without_notice(*args: object, **kwargs: object) -> SeatingResult:
        result = original_board_vehicle(*args, **kwargs)
        return SeatingResult(result.command, (result.steps[0],), result.asked, result.issues, result.command_consumed)

    monkeypatch.setattr(capture_module, "board_vehicle", board_without_notice)
    user, _provider, _world = _capture(
        "Enter the truck.",
        ObservationRequest("Enter the truck.", "enter", "player_truck"),
    )

    assert sw("- Already done: $player.first gets into the driver's seat of her truck.") in user
    assert (
        sw(
            "- Already done: $player.first gets into the driver's seat of her truck. $player.first's laptop sits on "
            "the center console."
        )
        not in user
    )


def test_seating_result_notice_steps_are_steps_and_default_to_empty() -> None:
    from storygame.runtime.seating import SeatingResult

    notice = sw("$player.first's laptop sits on the center console.")
    result = SeatingResult(
        sw("$player.first gets into the driver's seat of her truck. ") + notice,
        (sw("$player.first gets into the driver's seat of her truck."), notice),
        True,
        (),
        notice_steps=(notice,),
    )

    assert set(result.notice_steps) <= set(result.steps)
    assert SeatingResult("command", (), False, ()).notice_steps == ()


def _capture_drawer_observation_prompt(
    tmp_path,
    *,
    contents_complete: bool,
    move_card: bool = False,
    keep_item_in_drawer: bool = False,
    request: ObservationRequest | None,
) -> tuple[str, object]:
    from storygame.runtime.capture import WorldCapture, build_capture_provider
    from storygame.runtime.facts import Fact
    from storygame.runtime.world_model import apply_world_effects

    root = compiled_story_copy(tmp_path)
    if contents_complete:
        patch_source(root, "source/catalog.yaml", "items.friend_drawer.contents_complete", True)

    package = load_story_package(root)
    state = boarding_probe._state_at(package, "kitchen")
    with boarding_probe._stub_jev(), boarding_probe._stub_item_facts():
        provider = build_capture_provider(state)
        provider.observe_automatically = False
        provider.observation_request = request
        world = world_for(package, state.facts)
        if move_card:
            state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
            apply_world_effects(package, state.facts)
            assert world.parent("key_evidence") == "player"
        if keep_item_in_drawer:
            assert world.move("friend_phone", "friend_drawer").ok

        captured: dict[str, str] = {}

        def dispatch(system: str, user: dict[str, object]) -> dict[str, object]:
            captured["system"] = system
            captured["user"] = provider._section_user_prompt(user)
            return {"segments": [], "selected_knowledge_ids": []}

        provider._dispatch = dispatch
        WorldCapture(provider, boarding_probe._boarding_ask).before_turn("Search beneath the drawer.")
        if request is None:
            CloudflareTurnProvider.__call__(provider, "Search beneath the drawer.")
        else:
            provider("Search beneath the drawer.")

    assert "user" in captured
    return captured["user"], package


def test_complete_empty_drawer_scope_gets_empty_constraint_after_card_is_taken(tmp_path) -> None:
    user, _package = _capture_drawer_observation_prompt(
        tmp_path,
        contents_complete=True,
        move_card=True,
        request=ObservationRequest("Search beneath the drawer.", "look", "friend_drawer"),
    )

    assert "- Nothing is left in or under the drawer. Searching the drawer finds nothing." in user
    assert "holds nothing else the player can find" not in user
    assert sw("- $friend.first's $key_evidence.noun. Held by: $player.first.") in user
    assert sw("- $friend.first's $key_evidence.noun. Place: drawer.") not in user


def test_unmarked_empty_drawer_scope_gets_no_empty_constraint(tmp_path) -> None:
    user, _package = _capture_drawer_observation_prompt(
        tmp_path,
        contents_complete=False,
        move_card=True,
        request=ObservationRequest("Search beneath the drawer.", "look", "friend_drawer"),
    )

    assert "- Nothing is left in or under the drawer. Searching the drawer finds nothing." not in user


def test_complete_drawer_scope_with_known_item_gets_no_empty_constraint(tmp_path) -> None:
    user, _package = _capture_drawer_observation_prompt(
        tmp_path,
        contents_complete=True,
        keep_item_in_drawer=True,
        request=ObservationRequest("Search beneath the drawer.", "look", "friend_drawer"),
    )

    assert sw("- $friend.first's phone. Place: drawer.") in user
    assert "- Nothing is left in or under the drawer. Searching the drawer finds nothing." not in user


def test_complete_drawer_scope_does_not_change_default_prompt(tmp_path) -> None:
    declared_user, declared_package = _capture_drawer_observation_prompt(
        tmp_path,
        contents_complete=True,
        request=None,
    )
    expected = boarding_probe._control_prompt(declared_package, "kitchen", "Search beneath the drawer.")["user"]

    assert declared_user == expected
