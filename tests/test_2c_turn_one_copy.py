from __future__ import annotations

import pytest

from storygame.runtime.candidate_matcher import uniquely_matched_authored_handoff
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
from tests._legacy_package import legacy_package
from tests.story_words import sw
from tests.test_canon_journey import PACKAGE as LOADED_PACKAGE
from tests.test_canon_journey import _ScriptedProvider


def _scene_2c_first_turn() -> tuple[RuntimeState, RuntimeEngine]:
    package = legacy_package(LOADED_PACKAGE, {"k_sl_1a_a_r1"})
    state = RuntimeState.bootstrap(package)
    state.current_scene_id = "2C"
    state.phase = next(scene.metadata.freytag_phase for scene in package.scenes if scene.metadata.scene_id == "2C")
    state._assert_scene_entry_fact("2C")
    state.facts.assert_fact(Fact(predicate="secret_system_evidence", subject="story", value="true"))
    assert state.turn_index == state.scene_entered_at_turn == 0
    assert not state.facts.matching("purge_clock_started")
    engine = RuntimeEngine(state, _ScriptedProvider(package))
    engine._activate_pacing()
    return state, engine


def test_transmitting_secret_system_evidence_does_not_credit_a_2c_case_choice() -> None:
    state, engine = _scene_2c_first_turn()

    command = "Head to the uplink and transmit the copied JANUS files."
    candidates = engine.projector.project(state, "player", command).candidates

    assert uniquely_matched_authored_handoff(command, candidates) is None


@pytest.mark.parametrize(
    ("facts", "expected_delivery"),
    [
        (("theorist_name_kept",), True),
        (("theorist_name_erased",), True),
        ((), True),
        (("theorist_name_kept", "theorist_name_erased"), None),
    ],
)
def test_theorist_ledger_colours_the_single_executive_observation_delivery(
    facts: tuple[str, ...], expected_delivery: bool | None
) -> None:
    state, engine = _scene_2c_first_turn()
    for fact_id in facts:
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))

    command = sw("Tell $executive.first my answer to her offer.")
    projection = engine.projector.project(state, PLAYER_AUDIENCE, command)
    exact_ids = frozenset(
        candidate.id
        for candidate in projection.candidates
        if state.package.knowledge_indexes.by_id[candidate.id].draft_exact_handoff
    )
    matched = uniquely_matched_authored_handoff(command, projection.candidates, whole_command_ids=exact_ids)

    observation_ids = tuple(
        candidate.id for candidate in projection.candidates if candidate.id.startswith("k_sl_2c_c_r")
    )
    if expected_delivery is None:
        assert matched is None
        assert observation_ids == ()
    else:
        assert observation_ids == ("k_sl_2c_c_r1",)
        assert matched is not None
        assert matched.candidate.id == "k_sl_2c_c_r1"
        assert bool(matched.delivery_text) is expected_delivery


def test_reading_transfer_orders_does_not_offer_2c_d_r3_on_turn_one() -> None:
    state, engine = _scene_2c_first_turn()

    projection = engine.projector.project(state, PLAYER_AUDIENCE, "Read the transfer orders.")
    matched = uniquely_matched_authored_handoff("Read the transfer orders.", projection.candidates)

    assert matched is None or matched.candidate.id != "k_sl_2c_d_r3"


@pytest.mark.parametrize(
    "command",
    [
        sw("Demand $friend.first from $executive.full."),
        sw("Demand $friend.first from $executive.first."),
        sw("Ask $executive.first where $friend.first is."),
        sw("Ask $executive.first about $friend.first."),
        sw("Tell $executive.first to release $friend.first."),
        sw("Press $executive.first for $friend.first."),
    ],
)
def test_asking_executive_for_friend_matches_the_offer_exchange(command: str) -> None:
    state, engine = _scene_2c_first_turn()

    projection = engine.projector.project(state, PLAYER_AUDIENCE, command)
    matched = uniquely_matched_authored_handoff(command, projection.candidates)

    assert matched is not None
    assert matched.candidate.id == "k_sl_2c_c_r1"
