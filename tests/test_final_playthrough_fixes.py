"""Fixes from the final full playthrough: 3C pump call and barrier, Kristin's answer on air, 2A side gate."""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.facts import Fact
from storygame.story_package.loader import load_story_package
from tests.test_draft_turn import reply

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
IGNORED = reply("Kristin glances around and moves on.", attempt={"about": [], "relocates": []})
CALL = "Water's in the maintenance tunnel."
PUMPS = "Power the maintenance pumps."
STORY = Path("data/stories/continuity-initiative")


def _has(state, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


def _play(command: str, facts: tuple[str, ...], *, fired: tuple[str, ...] = (), narrated: tuple[str, ...] = ()):
    snapshot = load_entry_snapshot(STORY, "3C")
    state = state_from_snapshot(PACKAGE, snapshot, STORY)
    for fact_id in facts:
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    state.fired_event_ids.update(fired)
    for claim in narrated:
        state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject=claim, value="true"))
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": IGNORED}] * 3)
    return state, run_draft_line(state, command, model, earlier=[], line_index=1)


def test_the_pump_choice_carries_the_call_when_it_has_not_come() -> None:
    state, result = _play(PUMPS, ("truth_no_longer_containable", "executive_captured"))

    assert CALL in result.published
    assert _has(state, "evacuation_complete")


def test_the_pump_choice_does_not_repeat_a_call_already_made() -> None:
    state, result = _play(PUMPS, ("truth_no_longer_containable", "executive_captured", "pumps_call_given_3c"))

    assert CALL not in result.published
    assert _has(state, "evacuation_complete")


@pytest.mark.parametrize("command", [PUMPS, "Give up the lower levels."])
def test_the_pumps_cannot_be_worked_from_the_broadcast_chamber(command: str) -> None:
    state, result = _play(command, ("truth_no_longer_containable",))

    assert "two levels down" in result.published
    assert _has(state, "barrier_out_of_reach_noted_3c")
    assert not _has(state, "evacuation_complete")


def test_answering_him_on_air_after_the_evidence_is_kristins_own_answer() -> None:
    facts = ("national_facility_locations_broadcast", "truth_no_longer_containable")
    _state, result = _play("Answer Charles on the air.", facts, fired=("SL-3C-A",), narrated=("k_sl_3c_a_r1",))

    assert "holds up her own photograph" in result.published
    assert "Michelle" not in result.published.split("photograph")[0]


@pytest.mark.parametrize("claim", ["k_sl_2a_i_r1", "k_sl_2a_i_r2", "k_sl_2a_i_r3", "k_sl_2a_i_r4"])
def test_every_way_to_get_the_badge_ends_at_the_side_gate(claim: str) -> None:
    item = PACKAGE.knowledge_indexes.by_id[claim]
    text = " ".join(str(part) for part in (item.delivery_text, item.delivery_variants, item.statement))

    assert "The card plate by the side gate takes the county badge" in text
