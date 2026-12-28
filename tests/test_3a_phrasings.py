"""3A: the ways players naturally ask for the paper, spend it, free the official, and give the word."""

from __future__ import annotations

import pytest

from tests.story_words import sw
from tests.test_3a_the_word import _has, _say, _start

ASK = "Ask the official for the gate authorization."


@pytest.mark.parametrize(
    "command",
    [
        "Question the imprisoned senior official.",
        "Ask the senior official for surface-gate authorization.",
        "Ask the captive official for his authorization code.",
        "Question the grey-haired man about the surface-gate authorization.",
        "Talk to the grey-haired man.",
        "Demand the authorization from the man behind the glass.",
    ],
)
def test_before_the_reunion_the_official_does_not_believe_a_stranger_and_points_at_friend(command: str) -> None:
    state = _start()
    text = _say(state, command)
    assert "Show me something they did not write for me" in text
    assert "who down here has he been watching all night" in text
    assert not _has(state, "military_override_codes_available")


@pytest.mark.parametrize(
    "command",
    [
        "Ask the senior official for surface-gate authorization.",
        "Question the grey-haired man about the surface-gate authorization.",
        "Talk to the grey-haired man.",
        "Show my data case to the senior official.",
        "Show the grey-haired captive my data case.",
        "Talk to the senior official.",
        "Approach the man behind the window.",
        "Question the man behind the window.",
        "Request the surface-gate authorization.",
        "Show my photograph to the senior official.",
        "Go to the treatment-wing window.",
    ],
)
def test_after_the_reunion_any_natural_approach_to_the_official_gets_the_paper(command: str) -> None:
    state = _start("friend_reached")
    text = _say(state, command)
    assert "folded paper" in text
    assert _has(state, "official_believes") and _has(state, "military_override_codes_available")


@pytest.mark.parametrize("command", ["Free the captives.", "Open the detention cells.", "Release the prisoners."])
def test_going_for_the_captives_first_plays_the_real_reunion(command: str) -> None:
    state = _start()
    text = _say(state, command)
    assert sw("joins $friend.first beside the captives") in text
    assert _has(state, "friend_reached")


@pytest.mark.parametrize(
    "command",
    [
        "Use my authorization on the treatment-wing door reader.",
        "Use the one-use authorization on the treatment-wing door.",
        "Insert my surface-gate authorization into the reader.",
        "Swipe the authorization at the detention block reader.",
    ],
)
def test_spending_the_paper_on_a_door_is_refused_by_friend_not_improvised(command: str) -> None:
    state = _start("friend_reached")
    _say(state, ASK)
    text = _say(state, command)
    assert "The word first." in text
    assert state.current_scene_id == "3A"
    assert _has(state, "military_override_codes_available") and not _has(state, "detention_uprising_started")


@pytest.mark.parametrize(
    "command",
    [
        "Give my word to the captives.",
        "Broadcast the truth over my stolen radio.",
        "Send the word to the prisoners.",
        "Give the rise signal to the captives.",
        sw("Tell $friend.first to start the rise."),
    ],
)
def test_giving_the_word_before_the_paper_is_answered_by_friend(command: str) -> None:
    state = _start("friend_reached")
    text = _say(state, command)
    assert "Not into a sealed building" in text
    assert not _has(state, "detention_uprising_started")


@pytest.mark.parametrize(
    "command",
    [
        "Give my word to the captives.",
        "Broadcast the truth over my stolen radio.",
        "Send the word to the prisoners.",
        "Give the rise signal to the captives.",
        sw("Tell $friend.first to start the rise."),
        sw("Nod to $friend.first."),
        "Start the uprising.",
    ],
)
def test_giving_the_word_with_the_paper_in_hand_starts_the_uprising(command: str) -> None:
    state = _start("friend_reached")
    _say(state, ASK)
    text = _say(state, command)
    assert _has(state, "detention_uprising_started"), text
    assert state.current_scene_id == "3B"


def test_the_spent_login_is_paid_off_in_3b_and_counted_in_3c_on_one_continuous_play() -> None:
    state = _start("friend_reached")
    _say(state, ASK)
    free = _say(state, sw("Have $theorist.first open the treatment-wing door."))
    assert "swings wide" in free
    texts = [_say(state, "Give my word to the captives.")]
    assert state.current_scene_id == "3B"
    assert "Scratch the login" in texts[0]
    for _ in range(12):
        if state.current_scene_id != "3B":
            break
        texts.append(_say(state, "Wait."))
    joined = " ".join(texts)
    assert _has(state, "radio_feint_used") and _has(state, "human_security_control")
    assert "It already knows my name" not in joined
    assert state.current_scene_id == "3C"
    assert "Two are missing." in joined


def test_without_freeing_him_3b_and_3c_do_not_mention_a_spent_login() -> None:
    state = _start("friend_reached")
    _say(state, ASK)
    texts = [_say(state, "Give my word to the captives.")]
    for _ in range(12):
        if state.current_scene_id == "3C":
            break
        texts.append(_say(state, "Wait."))
    joined = " ".join(texts)
    assert "Scratch the login" not in joined and "Two are missing." not in joined
    assert not _has(state, "login_spent_3b")


@pytest.mark.parametrize(
    "command",
    [
        sw("Hand $friend.first my surface-gate authorization."),
        sw("Give $friend.first the authorization."),
        sw("Give the paper to $friend.first."),
        sw("Pass $friend.first the one-use authorization."),
        sw("Hand the authorization over to $friend.first."),
    ],
)
def test_handing_the_paper_to_friend_is_pushed_back_not_improvised(command: str) -> None:
    state = _start("friend_reached")
    _say(state, ASK)
    text = _say(state, command)
    assert "The word first." in text
    assert not _has(state, "detention_uprising_started")


@pytest.mark.parametrize(
    "command",
    [
        sw("Signal $friend.first to start the evacuation."),
        sw("Tell $friend.first to start the uprising."),
        sw("Give $friend.first the go-ahead."),
        sw("Cue $friend.first to begin."),
        sw("Motion to $friend.first to move the captives."),
    ],
)
def test_signalling_friend_to_start_is_one_authored_turn_not_a_double_print(command: str) -> None:
    state = _start("friend_reached")
    _say(state, ASK)
    text = _say(state, command)
    assert text.count("keys the stolen radio") + text.count("keys the radio herself") == 1
    assert state.current_scene_id == "3B"
