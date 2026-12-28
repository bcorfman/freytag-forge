"""Command splitting contract coverage."""

from pathlib import Path

import pytest

from storygame.runtime.command_split import split_command
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


@pytest.mark.unit
@pytest.mark.parametrize(
    ("command", "expected"),
    [
        (
            "Go out to the truck and bring my laptop inside.",
            ["Go out to the truck.", "Bring my laptop inside."],
        ),
        (
            sw("Pick up $friend.first's phone and put it in my pocket."),
            [sw("Pick up $friend.first's phone."), "Put it in my pocket."],
        ),
        (
            sw("Put $friend.first's phone in my pocket and walk out to the truck."),
            [sw("Put $friend.first's phone in my pocket."), "Walk out to the truck."],
        ),
        (
            sw("Open $friend.first's drawer and take the memory card."),
            [sw("Open $friend.first's drawer."), "Take the memory card."],
        ),
        (
            sw("Hand $friend.first's phone to the man and walk back to the bench."),
            [sw("Hand $friend.first's phone to the man."), "Walk back to the bench."],
        ),
        (
            sw("Show $player.first's badge to the guard and open the gate."),
            [sw("Show $player.first's badge to the guard."), "Open the gate."],
        ),
        (
            sw("Put $friend.first’s phone in my pocket and walk out to the truck."),
            [sw("Put $friend.first’s phone in my pocket."), "Walk out to the truck."],
        ),
        (
            sw("Take $friend.first's phone out and throw it hard against the kitchen wall."),
            [sw("Take $friend.first's phone out."), "Throw it hard against the kitchen wall."],
        ),
        (
            sw("Leave the house and drive to the park with $friend.first's phone."),
            ["Leave the house.", sw("Drive to the park with $friend.first's phone.")],
        ),
        (
            sw("Walk over to the man watching me and hand him $friend.first's phone."),
            ["Walk over to the man watching me.", sw("Hand him $friend.first's phone.")],
        ),
        (sw("Unplug $friend.first's phone and hold it."), [sw("Unplug $friend.first's phone."), "Hold it."]),
        (
            "Open the drawer, take the card, then close the drawer.",
            ["Open the drawer.", "Take the card.", "Close the drawer."],
        ),
        (
            "Plug the memory card into my laptop and read the files.",
            ["Plug the memory card into my laptop.", "Read the files."],
        ),
        (
            "Conceal the memory card and pretend to know nothing.",
            ["Conceal the memory card.", "Pretend to know nothing."],
        ),
        ("Look at the phone and the laptop.", ["Look at the phone and the laptop."]),
        ("Search the kitchen and the living room.", ["Search the kitchen and the living room."]),
        (sw("Check who has $friend.first's phone now."), [sw("Check who has $friend.first's phone now.")]),
        (
            sw("Look around the bench for anything $friend.first left."),
            [sw("Look around the bench for anything $friend.first left.")],
        ),
        (
            sw("Ask $theorist.first where he and $friend.first met."),
            [sw("Ask $theorist.first where he and $friend.first met.")],
        ),
        (
            sw("Look at $player.first's laptop and $friend.first's phone."),
            [sw("Look at $player.first's laptop and $friend.first's phone.")],
        ),
        (sw("Watch $friend.first's car drive away."), [sw("Watch $friend.first's car drive away.")]),
        (sw("Ask $friend.first's neighbor where she went."), [sw("Ask $friend.first's neighbor where she went.")]),
        (
            sw("Tell $theorist.first to wait and watch the gate."),
            [sw("Tell $theorist.first to wait and watch the gate.")],
        ),
        (sw('Say "run and hide" to $theorist.first.'), [sw('Say "run and hide" to $theorist.first.')]),
        (sw("Look carefully at $friend.first's phone."), [sw("Look carefully at $friend.first's phone.")]),
        (
            "Go out to the truck. Bring my laptop inside.",
            ["Go out to the truck. Bring my laptop inside."],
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
    engine.turn("Go out to the truck and bring my laptop inside.")

    assert received == ["Go out to the truck. Bring my laptop inside."]
    assert engine.last_player_command == received[0]
