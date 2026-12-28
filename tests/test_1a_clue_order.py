from __future__ import annotations

from pathlib import Path

from storygame.runtime.candidate_matcher import uniquely_matched_authored_handoff
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import (
    ALREADY_ESTABLISHED,
    PLAYER_AUDIENCE,
    PREREQUISITE_MISSING,
    explain_reveal,
)
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
CARD_REVEAL = "k_sl_1a_b_r0"
CARD_FILES_REVEAL = "k_sl_1a_b_r1"
RECORDING_REVEAL = "k_sl_1a_b_r2"
RESEARCH_FILES_REVEAL = "k_sl_1a_d_r1"


def _provider(knowledge_id: str):
    knowledge = PACKAGE.knowledge_indexes.by_id[knowledge_id]
    return lambda _command: {
        "segments": [{"kind": "narration", "text": knowledge.delivery_text or knowledge.statement}],
        "selected_knowledge_ids": [knowledge_id],
    }


def _engine(knowledge_id: str) -> RuntimeEngine:
    return RuntimeEngine(RuntimeState.bootstrap(PACKAGE), _provider(knowledge_id))


def _put_laptop_with_player(engine: RuntimeEngine) -> None:
    engine.state.active_event_ids.update({"SL-1A-B", "SL-1A-D"})
    world = world_for(PACKAGE, engine.state.facts)
    assert world.move("player_laptop", "truck_passenger_seat").ok
    assert world.move("player", "truck_driver_seat").ok


def _card_recovered_engine() -> RuntimeEngine:
    engine = _engine(CARD_REVEAL)
    engine.turn("Feel underneath the drawer.")
    _put_laptop_with_player(engine)
    return engine


def test_remaining_files_waits_for_the_first_read() -> None:
    engine = _card_recovered_engine()
    remaining_files = PACKAGE.knowledge_indexes.by_id[RESEARCH_FILES_REVEAL]

    for command in ("Read the files on my laptop.", sw("Read $friend.first's remaining files.")):
        projection = KnowledgeProjector().project(engine.state, PLAYER_AUDIENCE, command)
        assert RESEARCH_FILES_REVEAL not in {candidate.id for candidate in projection.candidates}
        eligibility = explain_reveal(engine.state, PLAYER_AUDIENCE, remaining_files)
        assert not eligibility.eligible
        assert eligibility.reason == PREREQUISITE_MISSING

    laptop_projection = KnowledgeProjector().project(engine.state, PLAYER_AUDIENCE, "Read the files on my laptop.")
    assert CARD_FILES_REVEAL in {candidate.id for candidate in laptop_projection.candidates}


def test_recording_first_leaves_remaining_files_as_the_fallback() -> None:
    engine = _card_recovered_engine()
    engine.provider = _provider(RECORDING_REVEAL)
    engine.turn("Play the damaged recording on the memory card.")

    remaining_files = PACKAGE.knowledge_indexes.by_id[RESEARCH_FILES_REVEAL]
    eligibility = explain_reveal(engine.state, PLAYER_AUDIENCE, remaining_files)
    assert eligibility.eligible
    handoff = uniquely_matched_authored_handoff(
        sw("Read $friend.first's remaining files."),
        KnowledgeProjector()
        .project(engine.state, PLAYER_AUDIENCE, sw("Read $friend.first's remaining files."))
        .candidates,
    )
    assert handoff is not None
    assert handoff.candidate.id == RESEARCH_FILES_REVEAL


def test_first_read_closes_remaining_files() -> None:
    engine = _card_recovered_engine()
    engine.provider = _provider(CARD_FILES_REVEAL)
    engine.turn(sw("Insert $friend.first's memory card into my laptop."))

    remaining_files = PACKAGE.knowledge_indexes.by_id[RESEARCH_FILES_REVEAL]
    eligibility = explain_reveal(engine.state, PLAYER_AUDIENCE, remaining_files)
    assert not eligibility.eligible
    assert eligibility.reason == ALREADY_ESTABLISHED
