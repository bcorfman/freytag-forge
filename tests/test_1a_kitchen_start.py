from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.seating import board_vehicle
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


class _Response:
    def __init__(self, body: object) -> None:
        self.body = json.dumps(body).encode()

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self) -> bytes:
        return self.body


def _opening_state():
    state = RuntimeState.bootstrap(PACKAGE)
    return state, world_for(PACKAGE, state.facts)


def test_1a_bootstrap_places_player_in_the_kitchen_and_keeps_truck_cargo() -> None:
    _, world = _opening_state()

    assert world.parent("player") == "kitchen"
    assert world.parent("player_truck") == "outside_house"
    assert world.parent("player_laptop") == "truck_center_console"


def test_1a_opening_and_turn_prompts_keep_kitchen_grounding_and_hide_card(monkeypatch) -> None:
    captured: list[dict[str, object]] = []

    def open_request(request, **_kwargs: object) -> _Response:
        captured.append(json.loads(request.data))
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"Fixture."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    state, _ = _opening_state()
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)

    provider.opening()
    provider("Search the kitchen for signs of a struggle.")

    assert len(captured) == 2
    situation = sw("$friend.first's house is quiet. She and her tablet and work bag are missing.")
    removed_ambient_sentences = (
        sw(
            sw(
                "A drawer on $friend.first's workstation has $player.first's initials, $player.in"
                "itials.upper, newly carved into it."
            )
        ),
        sw("$player.first did not carve them."),
    )
    for payload in captured:
        user_prompt = payload["user"]
        assert "workstation is across the kitchen" in user_prompt
        assert situation in user_prompt
        scene_prompt = user_prompt.split("SCENE:\n", 1)[1].split("\n\nCONSTRAINTS:", 1)[0]
        assert all(sentence not in scene_prompt for sentence in removed_ambient_sentences)
        assert "phone" not in scene_prompt.casefold()
        assert "splinter" not in user_prompt.casefold()
        assert "still thrown" not in user_prompt.casefold()
        phone_lines = {line.strip() for line in user_prompt.splitlines() if "phone" in line.casefold()}
        assert phone_lines <= {
            sw(
                "- Say who owns a thing the first time you name it: $friend.first's phone, $player.first's phone, $player.first's laptop, $player.first's watch."  # noqa: E501
            ),
            sw(
                "- $friend.first's phone stores only $friend.first's things. $player.first's phone stores only $player.first's things. $player.first's laptop stores only $player.first's things. $player.first's watch stores only $player.first's things."  # noqa: E501
            ),
            sw("- $friend.first's phone is on the kitchen floor."),
            sw("- $player.first's phone is in $player.first's pocket."),
        }
        assert sw("- $friend.first's phone is on the kitchen floor.") in phone_lines
        assert sw("$key_evidence.noun") not in user_prompt.casefold()
        assert "taped" not in user_prompt.casefold()


def test_1a_entry_text_ends_with_kitchen_entry() -> None:
    entry_text = PACKAGE.scenes[0].metadata.entry_text.rstrip()
    assert "making herself walk into the kitchen" in entry_text
    assert entry_text.endswith(sw("called for $friend.nickname."))


def test_1a_boarding_from_the_kitchen_seats_player_and_leaves_truck_outside() -> None:
    _, world = _opening_state()

    result = board_vehicle(world, PACKAGE, sw("Get in $player.first's truck."), lambda *_args: True)

    assert result.steps[0] == sw("$player.first gets into the driver's seat of her truck.")
    assert world.parent("player") == "truck_driver_seat"
    assert world.parent("player_truck") == "outside_house"


def test_1a_prompts_do_not_expose_the_hidden_card_placement(monkeypatch) -> None:
    captured: list[dict[str, object]] = []

    def open_request(request, **_kwargs: object) -> _Response:
        captured.append(json.loads(request.data))
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"Fixture."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    state, _ = _opening_state()
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)

    provider.opening()
    provider("Search the kitchen for signs of a struggle.")

    for payload in captured:
        prompt = payload["user"].casefold()
        assert sw("$key_evidence.noun") not in prompt
        assert "taped" not in prompt
