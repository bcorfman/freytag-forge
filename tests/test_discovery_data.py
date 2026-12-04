from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_request import build_draft_payload
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.knowledge import KnowledgeProjector, explain_reveal
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

ROOT = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(ROOT)


def _state(*, warning: bool = False, patrol: bool = False, card: bool = False) -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    state.active_event_ids.update({"SL-1A-H", "SL-1A-C", "SL-1A-D"})
    facts = (
        ("friend_warning_known", warning),
        ("patrol_in_house", patrol),
        ("key_evidence_recovered", card),
    )
    for fact_id, enabled in facts:
        if enabled:
            state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    return state


def test_officers_research_requires_the_patrol_inside() -> None:
    item = PACKAGE.knowledge_indexes.by_id["k_sl_1a_c_r1"]
    assert not explain_reveal(_state(warning=True), PLAYER_AUDIENCE, item).eligible
    assert not explain_reveal(_state(warning=True, patrol=False), PLAYER_AUDIENCE, item).eligible
    assert explain_reveal(_state(warning=True, patrol=True), PLAYER_AUDIENCE, item).eligible


def test_officers_research_is_available_through_the_projection() -> None:
    item = PACKAGE.knowledge_indexes.by_id["k_sl_1a_c_r1"]
    projection = KnowledgeProjector().project(
        _state(warning=True, patrol=True), PLAYER_AUDIENCE, "Listen to the officers."
    )
    assert item.id in {candidate.id for candidate in projection.candidates}


def test_officers_research_is_available_through_the_engine() -> None:
    state = _state(warning=True, patrol=True)
    delivery = PACKAGE.knowledge_indexes.by_id["k_sl_1a_c_r1"].delivery_text
    engine = RuntimeEngine(
        state,
        lambda _input: {
            "segments": [{"kind": "narration", "text": delivery}],
            "selected_knowledge_ids": ["k_sl_1a_c_r1"],
        },
    )

    proposal = engine.turn(sw("Listen to the officers ask about $friend.first's research."))

    assert proposal.selected_knowledge_ids == ("k_sl_1a_c_r1",)


def test_new_draft_opportunities_follow_their_conditions() -> None:
    ready = _state(warning=True, patrol=True, card=True)
    projection = KnowledgeProjector().project(ready, PLAYER_AUDIENCE, "Inspect the room.")
    payload = build_draft_payload(ready, command="Inspect the room.", projection=projection)
    opportunities = {row["earn_when"] for row in payload["opportunities"]}
    assert {
        "listens to the emergency broadcast on the truck radio long enough to catch it repeating",
        sw("watches or listens while the officers ask about $friend.first's research"),
        sw("reads the rest of the files on the $key_evidence.noun"),
    } <= opportunities

    not_ready = _state()
    projection = KnowledgeProjector().project(not_ready, PLAYER_AUDIENCE, "Inspect the room.")
    payload = build_draft_payload(not_ready, command="Inspect the room.", projection=projection)
    unavailable = {row["earn_when"] for row in payload.get("opportunities", ())}
    assert not unavailable.intersection(opportunities)
