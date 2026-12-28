"""The 2B heist text is delivered live, not refused for carrying the name-choice scene's bait line.

A staging replay answered every matched cart, radio and distraction command with "That did not work." because the
authored text of SL-2B-A ended with the line that belongs to SL-2B-B, which the live leak check refuses.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.story_words import sw
from tests.test_draft_turn import reply

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
BAIT_LINE = "left behind as bait"


@pytest.mark.parametrize("claim_id", ["k_sl_2b_a_r1", "k_sl_2b_a_r2", "k_sl_2b_a_r3"])
def test_taking_the_case_does_not_carry_the_bait_line(claim_id: str) -> None:
    text = PACKAGE.knowledge_indexes.by_id[claim_id].delivery_text
    assert BAIT_LINE not in text.casefold()
    assert "RETAINED" in text


@pytest.mark.parametrize("claim_id", ["k_sl_2b_a_r1", "k_sl_2b_a_r2", "k_sl_2b_a_r3"])
def test_taking_the_case_still_shows_the_file_and_who_signed_the_order(claim_id: str) -> None:
    text = PACKAGE.knowledge_indexes.by_id[claim_id].delivery_text
    assert "left behind on purpose" in text
    assert "is signed with the title of" in text


@pytest.mark.parametrize(
    "command, tipped_text",
    [
        ("Shove the binder cart.", "nothing is left standing"),
        ("Distract the clerk.", "wanted at the far stacks"),
        ("Use the clerk's radio.", "wanted at the far stacks"),
    ],
)
def test_a_matched_heist_command_is_delivered_by_the_live_draft_path(command: str, tipped_text: str) -> None:
    state, _engine = scene_engine(PACKAGE, "2B")
    model_reply = reply(sw("$player.first makes her move."), attempt={"about": [], "relocates": []})
    result = run_draft_line(
        state, command, FakeModel([{"kind": "draft", "piece": 1, "reply": model_reply}] * 3), earlier=[], line_index=1
    )
    assert "That did not work" not in result.published
    assert tipped_text in result.published
    assert any(fact.predicate == "case_taken" for fact in state.facts.asserted)


def test_no_middle_claim_text_carries_a_guarded_term_owned_by_a_same_scene_sibling() -> None:
    """The live leak check refuses a reply that says another claim's guarded term before that claim is earned."""
    import re

    from storygame.runtime.narration_safety import guarded_narration_terms

    indexes = PACKAGE.knowledge_indexes
    scenes = {"2A", "2B", "2C", "3A", "3B", "3C"}

    def normal(text: str) -> str:
        return re.sub(r"\s+", " ", re.sub(r"[^\w\s']", " ", text.casefold())).strip()

    found = []
    for claim in PACKAGE.knowledge.knowledge:
        text = claim.delivery_text
        claim_scenes = set(claim.available_in_scenes) & scenes
        if not text or not claim_scenes:
            continue
        padded = f" {normal(text)} "
        for term in guarded_narration_terms(indexes):
            if f" {normal(term)} " not in padded:
                continue
            owners = set(indexes.leak_term_to_knowledge.get(term, ()))
            siblings = {
                owner
                for owner in owners
                if claim_scenes & set(indexes.by_id[owner].available_in_scenes) and owner != claim.id
            }
            if owners and claim.id not in owners and siblings == owners:
                found.append((claim.id, term))
    # These six passed the live staging replays (2A and 3A both exit), so their owners are earned by then.
    proven_live = {
        ("k_sl_2a_b_r1", "return line"),
        ("k_sl_2a_g_r1", "return line"),
        ("k_sl_3a_c_r1", "broadcast levels"),
        ("k_sl_3a_c_r1", "command and broadcast levels"),
        ("k_sl_3a_c_r2", "broadcast levels"),
        ("k_sl_3a_c_r2", "command and broadcast levels"),
    }
    assert not set(found) - proven_live
