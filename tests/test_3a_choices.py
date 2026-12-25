"""3A is a scene of three decisions: win the official, free him, and when to give the signal.

Each path runs through the real draft pipeline with a model that only waits, so everything printed here is authored
text that a player command (or the clock) earned.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.entry_seed import bare_state_for_scene
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package

STORY_ROOT = Path(__file__).parents[1] / "data/stories/continuity-initiative"
PACKAGE = load_story_package(STORY_ROOT)
SIGNAL = "Give the signal on the radio."
VOUCH = "Ask Josephine to vouch for me to the senior official."
FREE = "Have Daniel open the treatment-wing door."
OPEN = "Open the treatment-wing door."
IDLE = json.dumps(
    {
        "prose": "Claire waits and listens.",
        "attempt": {"about": [], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
)


def _model(_request: object) -> str:
    return IDLE


def _has(state: RuntimeState, fact_id: str) -> bool:
    return Fact(predicate=fact_id, subject="story", value="true") in state.facts.asserted


def _play(commands: list[str], facts: tuple[str, ...] = ("friend_reached",), turns: int | None = None):
    state = state_from_snapshot(PACKAGE, load_entry_snapshot(STORY_ROOT, "3A"), STORY_ROOT)
    for fact_id in facts:
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    published: list[str] = []
    for index in range(turns or len(commands)):
        command = commands[index] if index < len(commands) else "Wait."
        published.append(run_draft_line(state, command, _model).published or "")
        if state.current_scene_id != "3A":
            break
    return state, published


def test_vouching_wins_the_official_and_the_early_signal_then_leaves_him_behind() -> None:
    state, text = _play([VOUCH, SIGNAL])

    assert "one-use authorization" in text[0]
    assert _has(state, "official_believes") and _has(state, "military_override_codes_available")
    assert "hand is flat on the glass" in text[1]
    assert _has(state, "official_left_behind") and not _has(state, "blocks_sealed_late")
    assert state.current_scene_id == "3B"


def test_freeing_the_official_costs_two_blocks_and_the_signal_takes_him_along() -> None:
    state, text = _play([VOUCH, FREE, SIGNAL])

    assert "Good bones" in text[1] and "boom shut" in text[1]
    assert _has(state, "official_freed_3a") and _has(state, "blocks_sealed_late")
    assert "saying his own name to every camera" in text[2]
    assert not _has(state, "official_left_behind")
    assert state.current_scene_id == "3B"


@pytest.mark.parametrize(
    ("command", "facts", "marker"),
    [
        ("Show the senior official his entry in the data case.", ("friend_reached",), "keeping count"),
        ("Recite the senior official his own entry.", ("friend_reached", "case_handed_over"), "on Diana's desk"),
        ("Say the changed word to the senior official.", ("friend_reached", "radio_loop_known"), "through the wall"),
    ],
)
def test_the_player_can_win_the_official_with_the_data_case_the_handed_over_case_or_the_loop_word(
    command: str, facts: tuple[str, ...], marker: str
) -> None:
    state, text = _play([command], facts)

    assert marker in text[0]
    assert _has(state, "official_believes") and _has(state, "military_override_codes_available")


def test_trying_the_door_or_the_signal_too_early_is_refused_and_hints_what_to_do() -> None:
    state, text = _play([OPEN, "Ask the senior official for the authorization.", SIGNAL, SIGNAL])

    assert "Show me something they did not write for me" in text[0]
    assert "Show me something they did not write for me" in text[1]
    assert "Not into a sealed building" in text[2]
    assert "Not into a sealed building" in text[3]
    assert not _has(state, "military_override_codes_available")
    assert not _has(state, "detention_uprising_started")
    assert state.current_scene_id == "3A"


def test_doing_nothing_loses_two_blocks_but_the_runner_still_brings_the_authorization() -> None:
    state, text = _play([], turns=9)

    assert "Lockdown of the lower blocks begins at the next count" in "".join(text)
    assert "The runner scoops it up" in text[7]
    assert _has(state, "blocks_sealed_late") and _has(state, "official_left_behind")
    assert _has(state, "military_override_codes_available") and not _has(state, "official_believes")


def test_the_door_is_padlocked_after_the_count_and_a_late_signal_still_ends_the_scene() -> None:
    state, text = _play([*["Wait."] * 8, OPEN, SIGNAL])

    assert "That one has a padlock" in text[8]
    assert "two blocks stay shut behind the lockdown" in text[9]
    assert _has(state, "detention_uprising_started") and not _has(state, "official_freed_3a")
    assert state.current_scene_id == "3B"


@pytest.mark.parametrize("reached", [True, False])
def test_an_idle_player_always_leaves_3a(reached: bool) -> None:
    state, text = _play([], facts=("friend_reached",) if reached else (), turns=16)

    assert state.current_scene_id == "3B", text[-1]
    assert _has(state, "signal_recovery_ready") or _has(state, "command_levels_assault_underway")


def test_the_old_medical_level_habits_cannot_strand_the_player() -> None:
    state, text = _play(["Go into the treatment wing.", "Search the records cabinet.", "Go to the medical level."])

    assert state.current_scene_id == "3A"
    assert all(line.startswith("Claire waits and listens.") for line in text)


def test_listening_to_the_radio_teaches_the_word_that_wins_the_official() -> None:
    state, text = _play(
        ["Wait."] * 4 + ["Listen to the radio message.", "Say the changed word to the senior official."]
    )

    assert "code words ride inside it and change one word" in text[4]
    assert _has(state, "radio_loop_known")
    assert "through the wall" in text[5]
    assert _has(state, "official_believes")


@pytest.mark.parametrize(
    "command",
    [
        "Show the senior official my steel data case.",
        "Show my data case to the senior official.",
        "Show the official my data case.",
    ],
)
def test_natural_ways_of_showing_the_data_case_win_the_official(command: str) -> None:
    state, text = _play([command])

    assert "keeping count" in text[0]
    assert _has(state, "official_believes")


def test_winning_the_official_is_followed_by_josephine_offering_the_radio() -> None:
    state, text = _play([VOUCH, "Wait."])

    assert "the word is yours to give" in text[1]
    assert not _has(state, "detention_uprising_started")


def _play_bare(commands: list[str], facts: tuple[str, ...] = ("friend_reached",)):
    """A player who skipped every earlier discovery: authored lines must not trip the known-term guard."""
    state = bare_state_for_scene(PACKAGE, "3A")
    for fact_id in facts:
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    published: list[str] = []
    for command in commands:
        published.append(run_draft_line(state, command, _model).published or "")
        if state.current_scene_id != "3A":
            break
    return state, published


def test_freeing_the_official_works_for_a_player_who_skipped_earlier_discoveries() -> None:
    state, text = _play_bare([VOUCH, OPEN])

    assert "boom shut" in text[1]
    assert _has(state, "official_freed_3a")


@pytest.mark.parametrize(
    "command",
    [
        "Question the imprisoned senior official.",
        "Ask the senior official for surface-gate authorization.",
        "Demand surface-gate authorization from the senior official.",
        "Ask the captive official for his authorization code.",
    ],
)
def test_asking_the_official_for_the_authorization_too_early_gets_the_refusal(command: str) -> None:
    state, text = _play([command])

    assert "Show me something they did not write for me" in text[0] or "Another test" in text[0]
    assert not _has(state, "military_override_codes_available")


def test_showing_the_case_to_the_captive_official_wins_him() -> None:
    state, text = _play(["Show my data case to the captive official."])

    assert "keeping count" in text[0]
    assert _has(state, "official_believes")


def test_a_signal_before_reaching_josephine_is_answered_in_the_story_not_by_the_model() -> None:
    state, text = _play([SIGNAL], facts=())

    assert "Here first" in text[0]
    assert state.current_scene_id == "3A"
    assert not _has(state, "detention_uprising_started")


def test_a_signal_after_the_authorization_but_before_reaching_josephine_still_says_come_here() -> None:
    state, text = _play(["Wait."] * 8 + [SIGNAL], facts=())

    assert "Here first" in text[-1]
    assert state.current_scene_id == "3A"


@pytest.mark.parametrize(
    "command",
    [
        "Question the grey-haired man about the surface-gate authorization.",
        "Ask the grey-haired captive for the surface-gate authorization.",
        "Question the grey-haired captive.",
        "Talk to the grey-haired man.",
        "Demand the authorization from the man behind the glass.",
    ],
)
def test_naming_the_official_by_how_he_looks_gets_the_refusal(command: str) -> None:
    state, text = _play([command])

    assert "Show me something they did not write for me" in text[0]
    assert not _has(state, "military_override_codes_available")


@pytest.mark.parametrize(
    "command",
    [
        "Show my data case to the grey-haired man.",
        "Show the grey-haired captive my data case.",
        "Show his entry to the grey-haired man.",
    ],
)
def test_showing_the_case_to_the_official_by_how_he_looks_wins_him(command: str) -> None:
    state, text = _play([command])

    assert "keeping count" in text[0]
    assert _has(state, "official_believes")


@pytest.mark.parametrize(
    "command",
    [
        "Use my authorization on the treatment-wing door reader.",
        "Use the one-use authorization on the treatment-wing door.",
        "Insert my surface-gate authorization into the reader.",
        "Swipe the authorization at the detention block reader.",
    ],
)
def test_spending_the_authorization_on_a_door_is_refused_by_daniel_not_improvised(command: str) -> None:
    state, text = _play([VOUCH, command])

    assert "Do not spend it on a door" in text[1]
    assert state.current_scene_id == "3A"
    assert _has(state, "military_override_codes_available")


@pytest.mark.parametrize("command", ["Inspect the stolen radio.", "Look at the stolen radio.", "Tune in to the radio."])
def test_looking_closely_at_the_radio_teaches_the_loop(command: str) -> None:
    state, text = _play(["Talk to Josephine.", command], facts=())

    assert "same calm message" in text[1]
    assert _has(state, "radio_loop_known")


@pytest.mark.parametrize("command", ["Free the captives.", "Open the detention cells.", "Release the prisoners."])
def test_freeing_the_captives_before_reaching_josephine_plays_the_real_reunion(command: str) -> None:
    state, text = _play([command], facts=())

    assert "joins Josephine beside the captives" in text[0]
    assert _has(state, "friend_reached")


def test_josephine_offers_the_radio_only_after_she_has_been_reached() -> None:
    state, text = _play(["Show my data case to the captive official.", "Wait."], facts=())

    assert not any("thumb off the key" in line for line in text)

    _, text = _play(["Talk to Josephine.", "Show my data case to the captive official.", "Wait."], facts=())

    assert any("thumb off the key" in line for line in text)


@pytest.mark.parametrize(
    "command",
    [
        "Use my authorization on the emergency surface gates.",
        "Take my authorization to the emergency surface gates.",
        "Carry my authorization to the emergency surface gates.",
        "Show my authorization to the armored team.",
        "Present my emergency-gate authorization to the surface gate reader.",
    ],
)
def test_carrying_the_authorization_to_the_gates_before_the_signal_is_answered_in_the_story(command: str) -> None:
    state, text = _play([VOUCH, command])

    assert "The word first" in text[1]
    assert state.current_scene_id == "3A"
    assert not _has(state, "detention_uprising_started")


@pytest.mark.parametrize(
    "command",
    ["Follow the senior official up the stairs.", "Follow the senior official to the surface gate."],
)
def test_following_the_freed_official_before_the_signal_is_answered_in_the_story(command: str) -> None:
    state, text = _play([VOUCH, OPEN, command])

    assert "Not without the word" in text[2]
    assert state.current_scene_id == "3A"


@pytest.mark.parametrize("win", ["Show my data case to the captive official.", VOUCH])
def test_winning_the_official_shows_the_choice_to_free_him_on_the_win_turn(win: str) -> None:
    state, text = _play([win])

    assert "If that door ever opens" in text[0]
    assert "what it costs" in text[0]
    assert not _has(state, "official_freed_3a")


def test_the_choice_to_free_him_is_shown_once() -> None:
    _, text = _play(["Show my data case to the captive official."] + ["Wait."] * 8, facts=("friend_reached",))

    assert sum("If that door ever opens" in line for line in text) == 1


def test_a_player_who_has_not_won_the_official_still_gets_the_turn_seven_beat() -> None:
    _, text = _play(["Wait."] * 7, facts=("friend_reached",))

    assert "If that door ever opens" in text[6] or "He doesn't trust you" in text[6]


@pytest.mark.parametrize(
    "command",
    [
        "Give my word to the captives.",
        "Broadcast the truth over my stolen radio.",
        "Send the word to the prisoners.",
        "Transmit the signal to the captives.",
    ],
)
def test_natural_ways_of_giving_the_signal_too_early_are_answered_in_the_story(command: str) -> None:
    state, text = _play([command])

    assert "Not into a sealed building" in text[0]
    assert not _has(state, "detention_uprising_started")


@pytest.mark.parametrize(
    "command",
    [
        "Give my word to the captives.",
        "Broadcast the truth over my stolen radio.",
        "Send the word to the prisoners.",
    ],
)
def test_natural_ways_of_giving_the_signal_after_the_authorization_start_the_uprising(command: str) -> None:
    state, text = _play([VOUCH, command])

    assert _has(state, "detention_uprising_started"), text[1]
    assert state.current_scene_id != "3A"


@pytest.mark.parametrize(
    "command",
    [
        "Give the rise signal to the captives.",
        "Broadcast my rise signal over the stolen radio.",
        "Tell Josephine to start the rise.",
    ],
)
def test_more_ways_of_giving_the_signal_are_answered_too_early_in_the_story(command: str) -> None:
    state, text = _play([command])

    assert "Not into a sealed building" in text[0]
    assert not _has(state, "detention_uprising_started")


@pytest.mark.parametrize(
    "command",
    [
        "Give the rise signal to the captives.",
        "Broadcast my rise signal over the stolen radio.",
    ],
)
def test_more_ways_of_giving_the_signal_start_the_uprising_after_the_authorization(command: str) -> None:
    state, text = _play([VOUCH, command])

    assert _has(state, "detention_uprising_started"), text[1]


@pytest.mark.parametrize(
    "command",
    [
        "Introduce Josephine to the senior official.",
        "Bring Josephine to the senior official.",
        "Present Josephine to the captive official.",
        "Ask Josephine to speak for me to the captive official.",
    ],
)
def test_more_ways_of_having_josephine_vouch_win_the_official(command: str) -> None:
    state, text = _play([command])

    assert _has(state, "official_believes"), text[0]
