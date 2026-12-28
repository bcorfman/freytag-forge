"""Fixes from Opus's review of the second whole-game run.

Each test names the transcript problem it came from.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.story_package.loader import load_story_package
from storygame.story_source.yamlio import load_document
from tests.scene_harness import scene_engine
from tests.story_words import sw
from tests.test_draft_turn import reply

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
SCENES = Path("data/stories/continuity-initiative/source/scenes")
HAND_OVER_FACTS = (
    "truth_no_longer_containable",
    "executive_captured",
    "pumps_call_given_3c",
    "military_override_codes_available",
)
DENIAL = reply(sw("$player.first looks around, but it is not there."), attempt={"about": [], "relocates": []})


def _text(scene: str) -> str:
    return (SCENES / f"{scene}.yaml").read_text()


def _variant(scene: str, claim_id: str) -> dict:
    found: list[dict] = []

    def walk(node: object) -> None:
        if isinstance(node, dict):
            if node.get("claim_id") == claim_id:
                found.append(node)
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(load_document(SCENES / f"{scene}.yaml"))
    assert len(found) == 1, claim_id
    return found[0]


def _has(state, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


# Run 2, 3B command 3: "$player.first holds the county badge to the diagnostics box" when the pump tech caught her hand.
def test_3b_diagnostics_does_not_assume_a_badge_she_never_took() -> None:
    for claim_id in ("k_sl_3b_a_r1", "k_sl_3b_a_r2", "k_sl_3b_a_r3"):
        assert "badge" not in _variant("3B", claim_id)["text"]


# Run 2, 3B command 7: the forced $antagonist.first line was flat.
def test_3b_antagonist_takes_the_screen_and_the_executive_stops_bargaining() -> None:
    text = _variant("3B", "k_sl_3b_d_r1")["text"]
    assert "You were always going to end up in her office" in text
    assert "stops pretending to bargain" in text


# Run 2, 2C command 2: $theorist.first's "Yes" landed cold, after her offer in the previous reply.
def test_2c_theorists_yes_is_answered_to_her_offer() -> None:
    text = _text("2C")
    assert 'says, "Yes."' not in text
    assert text.count('"Yes," $theorist says to her offer') == 3


# Run 2, 3A turns 2 to 9: the official's condition was cued too late.
def test_3a_friend_cues_what_the_official_will_believe() -> None:
    text = _text("3A")
    cue = (
        "But not into a sealed building. The surface gates need an authorization, and the man behind that window "
        "has it. He thinks I'm another of their tests. He has never seen you. Get us that paper"
    )
    assert text.count(cue) == 1


# Run 2, 1A command 10: "Reach under the workstation drawer for the white corner" found nothing.
@pytest.mark.parametrize(
    "command",
    [
        "Reach under the workstation drawer for the white corner.",
        "Reach under the drawer for the white corner.",
        sw("Feel under the $player.initials.upper drawer for the white corner."),
    ],
)
def test_1a_drawer_search_for_the_white_corner_is_delivered(command: str) -> None:
    for facts in (("patrol_in_house", "officer_rams_drawer_1a"), ()):
        state, engine = scene_engine(PACKAGE, "1A", true_facts=facts, turn_index=6)
        engine._activate_pacing()
        model = FakeModel([{"kind": "draft", "piece": 1, "reply": DENIAL}] * 3)
        result = run_draft_line(state, command, model, earlier=[], line_index=1)
        assert "taped" in result.published, facts


# Run 2, 3C command 7: "Give my gate authorization to $friend.first" got an invented "it's not there".
@pytest.mark.parametrize(
    "command",
    [
        sw("Give my gate authorization to $friend.first."),
        sw("Hand my gate authorization to $friend.first."),
        sw("Pass my authorization to $friend.first."),
        sw("Give my authorization to $friend.nickname."),
        sw("Hand the gate authorization to $friend.first."),
    ],
)
def test_3c_handing_the_authorization_to_friend_is_delivered(command: str) -> None:
    state, engine = scene_engine(PACKAGE, "3C", true_facts=HAND_OVER_FACTS, turn_index=5)
    engine._activate_pacing()
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": DENIAL}] * 3)
    result = run_draft_line(state, command, model, earlier=[], line_index=1)
    assert "That did not work" not in result.published
    assert _has(state, "gate_authorization_with_friend")


@pytest.mark.parametrize(
    "command", ["Look at my gate authorization.", sw("Ask $friend.first about the authorization.")]
)
def test_3c_looking_at_the_authorization_does_not_hand_it_over(command: str) -> None:
    state, engine = scene_engine(PACKAGE, "3C", true_facts=HAND_OVER_FACTS, turn_index=5)
    engine._activate_pacing()
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": DENIAL}] * 3)
    run_draft_line(state, command, model, earlier=[], line_index=1)
    assert not _has(state, "gate_authorization_with_friend")


def test_3c_authorization_hand_over_is_forced() -> None:
    assert PACKAGE.knowledge_indexes.by_id["k_sl_3c_i_r1"].draft_exact_handoff


# Run 2, 2B command 6: "Write my answer on the folded note" was not matched and the model had her write "scrape".
@pytest.mark.parametrize(
    "command",
    [
        "Write my answer on the folded note.",
        "Write my answer on the note.",
        "Write a word on the folded note.",
        "Write one word on the folded note.",
    ],
)
def test_2b_writing_my_answer_on_the_note_is_delivered(command: str) -> None:
    state, _engine = scene_engine(
        PACKAGE,
        "2B",
        true_facts=("case_taken", "archive_crisis_understood", "secret_system_evidence", "theorist_name_erased"),
        turn_index=4,
    )
    denial = reply(
        sw("$player.first looks around, but she has no note to write on."), attempt={"about": [], "relocates": []}
    )
    result = run_draft_line(
        state, command, FakeModel([{"kind": "draft", "piece": 1, "reply": denial}] * 3), earlier=[], line_index=1
    )
    assert "That did not work" not in result.published
    assert _has(state, "friend_reply_received")
