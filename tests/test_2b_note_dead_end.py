"""After the name choice in 2B the runner's note cannot become a dead end.

Staging replay 6: the player chose the name, the model said $player.first had no note, the note's window closed at
turn 7, and nothing else in the scene could earn the friend's reply the exit needs. Seventeen turns, no exit.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.story_words import sw
from tests.test_draft_turn import reply

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
CHOSEN = ("case_taken", "archive_crisis_understood", "secret_system_evidence")


def _fact(state, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


@pytest.mark.parametrize("name_fact", ["theorist_name_kept", "theorist_name_erased"])
def test_an_unanswered_note_is_answered_by_the_runner_at_turn_eight(name_fact: str) -> None:
    state, engine = scene_engine(PACKAGE, "2B", true_facts=(*CHOSEN, name_fact), turn_index=6)
    texts = []
    for _ in range(3):
        engine.turn("Wait.")
        texts.append(state.last_turn_delivery.complication_text or "")
    assert _fact(state, "friend_reply_received")
    assert _fact(state, "friend_resistance_known")
    assert any("runner" in text and "word to them" in text for text in texts)


def test_an_answered_note_is_not_answered_again() -> None:
    state, engine = scene_engine(
        PACKAGE, "2B", true_facts=(*CHOSEN, "theorist_name_kept", "friend_reply_received"), turn_index=6
    )
    texts = []
    for _ in range(3):
        engine.turn("Wait.")
        texts.append(state.last_turn_delivery.complication_text or "")
    assert not any("takes that for an answer" in text for text in texts)


def test_the_note_recovery_does_not_fire_before_the_name_is_chosen() -> None:
    state, engine = scene_engine(PACKAGE, "2B", true_facts=("case_taken",), turn_index=6)
    for _ in range(2):
        engine.turn("Wait.")
    assert not any("takes that for an answer" in (state.last_turn_delivery.complication_text or "") for _ in [0])


@pytest.mark.parametrize(
    "command",
    [
        sw("Write $friend.nickname on the folded note."),
        "Write one word on the note.",
        "Answer the runner.",
        sw("Write $friend.nickname on the note."),
        # Full-run replay: the player wrote her first name and was told there was no note.
        sw("Write $friend.first on the folded note."),
        sw("Write $friend.first on the note."),
        "Write a word on the note.",
        "Write on the folded note.",
        "Write her name on the folded note.",
    ],
)
def test_writing_back_on_the_note_is_delivered_even_if_the_model_denies_the_note(command: str) -> None:
    state, _engine = scene_engine(PACKAGE, "2B", true_facts=(*CHOSEN, "theorist_name_erased"), turn_index=4)
    denial = reply(
        sw("$player.first looks around, but she has no note to write on."), attempt={"about": [], "relocates": []}
    )
    result = run_draft_line(
        state, command, FakeModel([{"kind": "draft", "piece": 1, "reply": denial}] * 3), earlier=[], line_index=1
    )
    assert "That did not work" not in result.published
    assert "presses it into the runner's hand" in result.published
    assert _fact(state, "friend_reply_received")


def test_the_note_claim_is_forced_on_an_exact_command() -> None:
    assert PACKAGE.knowledge_indexes.by_id["k_sl_2b_c_r3"].draft_exact_handoff
