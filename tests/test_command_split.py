"""Command splitting contract coverage."""

from pathlib import Path

import pytest

from storygame.runtime.command_split import split_command
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


@pytest.mark.unit
@pytest.mark.parametrize(
    ("command", "expected"),
    [
        (
            "Go out to your truck and bring your laptop inside.",
            ["Go out to your truck.", "Bring your laptop inside."],
        ),
        (
            "Pick up Josephine's phone and put it in your pocket.",
            ["Pick up Josephine's phone.", "Put it in your pocket."],
        ),
        (
            "Put Josephine's phone in your pocket and walk out to the truck.",
            ["Put Josephine's phone in your pocket.", "Walk out to the truck."],
        ),
        (
            "Open Josephine's drawer and take the memory card.",
            ["Open Josephine's drawer.", "Take the memory card."],
        ),
        (
            "Hand Josephine's phone to the man and walk back to the bench.",
            ["Hand Josephine's phone to the man.", "Walk back to the bench."],
        ),
        (
            "Show Claire's badge to the guard and open the gate.",
            ["Show Claire's badge to the guard.", "Open the gate."],
        ),
        (
            "Put Josephine’s phone in your pocket and walk out to the truck.",
            ["Put Josephine’s phone in your pocket.", "Walk out to the truck."],
        ),
        (
            "Take Josephine's phone out and throw it hard against the kitchen wall.",
            ["Take Josephine's phone out.", "Throw it hard against the kitchen wall."],
        ),
        (
            "Leave the house and drive to the park with Josephine's phone.",
            ["Leave the house.", "Drive to the park with Josephine's phone."],
        ),
        (
            "Walk over to the man watching you and hand him Josephine's phone.",
            ["Walk over to the man watching you.", "Hand him Josephine's phone."],
        ),
        ("Unplug Josephine's phone and hold it.", ["Unplug Josephine's phone.", "Hold it."]),
        (
            "Open the drawer, take the card, then close the drawer.",
            ["Open the drawer.", "Take the card.", "Close the drawer."],
        ),
        (
            "Plug the memory card into your laptop and read the files.",
            ["Plug the memory card into your laptop.", "Read the files."],
        ),
        (
            "Conceal the memory card and pretend to know nothing.",
            ["Conceal the memory card.", "Pretend to know nothing."],
        ),
        ("Look at the phone and the laptop.", ["Look at the phone and the laptop."]),
        ("Search the kitchen and the living room.", ["Search the kitchen and the living room."]),
        ("Check who has Josephine's phone now.", ["Check who has Josephine's phone now."]),
        (
            "Look around the bench for anything Josephine left.",
            ["Look around the bench for anything Josephine left."],
        ),
        ("Ask Daniel where he and Josephine met.", ["Ask Daniel where he and Josephine met."]),
        ("Look at Claire's laptop and Josephine's phone.", ["Look at Claire's laptop and Josephine's phone."]),
        ("Watch Josephine's car drive away.", ["Watch Josephine's car drive away."]),
        ("Ask Josephine's neighbor where she went.", ["Ask Josephine's neighbor where she went."]),
        ("Tell Daniel to wait and watch the gate.", ["Tell Daniel to wait and watch the gate."]),
        ('Say "run and hide" to Daniel.', ['Say "run and hide" to Daniel.']),
        ("Look carefully at Josephine's phone.", ["Look carefully at Josephine's phone."]),
        (
            "Go out to your truck. Bring your laptop inside.",
            ["Go out to your truck. Bring your laptop inside."],
        ),
    ],
)
def test_split_command(command: str, expected: list[str]) -> None:
    assert split_command(command) == expected


@pytest.mark.unit
def test_try_command_accepts_either_parse() -> None:
    result = split_command("Try to open the back door and see if it is locked.")
    assert result in (
        ["Try to open the back door and see if it is locked."],
        ["Try to open the back door.", "See if it is locked."],
    )


def test_engine_provider_receives_split_command() -> None:
    received: list[str] = []

    def provider(command: str) -> dict[str, object]:
        received.append(command)
        return {"segments": [{"kind": "narration", "text": "The move is clear."}]}

    engine = RuntimeEngine(RuntimeState.bootstrap(PACKAGE), provider)
    engine.turn("Go out to your truck and bring your laptop inside.")

    assert received == ["Go out to your truck. Bring your laptop inside."]
    assert engine.last_player_command == received[0]
