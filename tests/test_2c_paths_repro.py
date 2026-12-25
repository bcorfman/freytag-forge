"""Stage 5 characterization of the consolidated 2C case-choice route."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bench.core import advance_state_to_scene
from storygame.runtime.candidate_matcher import uniquely_matched_authored_handoff
from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
COPY_REVEALS = {"k_sl_2c_d_r3", "k_sl_2c_d_r4", "k_sl_2c_d_r5"}
MESSAGE_REVEALS = COPY_REVEALS
COPY_PATH_FACTS = {"route_plan_ready", "executive_office_required_for_broadcast"}


class _Response:
    def __init__(self, body: object) -> None:
        self.body = json.dumps(body).encode()

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self) -> bytes:
        return self.body


def _normal_response(_request: object, **_kwargs: object) -> _Response:
    return _Response(
        {
            "narration": json.dumps(
                {
                    "segments": [{"kind": "narration", "text": "The scene continues."}],
                    "selected_knowledge_ids": [],
                }
            )
        }
    )


def _engine(monkeypatch: pytest.MonkeyPatch) -> tuple[RuntimeState, RuntimeEngine, CloudflareTurnProvider]:
    monkeypatch.setenv("FREYTAG_SEMANTIC_REVEAL", "0")
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", _normal_response)
    state = RuntimeState.bootstrap(PACKAGE)
    advance_state_to_scene(PACKAGE, state, "2C")
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    return state, RuntimeEngine(state, provider), provider


def _has_fact(state: RuntimeState, fact_id: str) -> bool:
    return any(fact.predicate == fact_id and fact.value == "true" for fact in state.facts.asserted)


def _fact_values(state: RuntimeState, fact_ids: set[str]) -> dict[str, bool]:
    return {fact_id: _has_fact(state, fact_id) for fact_id in sorted(fact_ids)}


def _run_until_exit(
    state: RuntimeState,
    engine: RuntimeEngine,
    commands: tuple[str, ...],
    *,
    assert_no_copy_match: bool = False,
) -> tuple[object, tuple[str, ...], int]:
    selected: list[str] = []
    projector = KnowledgeProjector()
    for turn_number in range(1, 61):
        command = commands[turn_number - 1] if turn_number <= len(commands) else "Look around."
        if assert_no_copy_match:
            projection = projector.project(state, PLAYER_AUDIENCE, command)
            matched = uniquely_matched_authored_handoff(command, projection.candidates)
            assert matched is None or matched.candidate.id not in COPY_REVEALS
        result = engine.turn(command)
        selected.extend(result.selected_knowledge_ids)
        if state.current_scene_id != "2C":
            return result, tuple(selected), turn_number
    pytest.fail("2C did not exit within the 60-turn cap")


def _continue_3a(state: RuntimeState, engine: RuntimeEngine) -> tuple[tuple[str, ...], object]:
    selected: list[str] = []
    commands = (
        "Find Josephine by the stolen radio.",
        "Read the experiment records.",
        "Interview the senior official about the surface gates.",
        "Start the coordinated uprising.",
    )
    for command in commands + ("Look around.",) * 20:
        result = engine.turn(command)
        selected.extend(result.selected_knowledge_ids)
        if state.current_scene_id != "3A":
            return tuple(selected), result
    pytest.fail("3A did not exit within the scripted cap")


def test_2c_static_requires_establishes_and_bridges() -> None:
    knowledge = PACKAGE.knowledge_indexes.by_id
    expected_2c = {
        "k_sl_2c_c_r1": (
            ("purge_window_missed", "case_kept", "case_handed_over", "case_swapped"),
            ("executive_offer_heard",),
        ),
        "k_sl_2c_d_r3": (
            (),
            (
                "case_kept",
                "detention_sectors_sealed",
                "carts_gone",
                "executive_offer_active",
                "antagonist_split_known",
                "purge_clock_started",
                "route_plan_ready",
                "executive_office_required_for_broadcast",
                "combined_broadcast_rescue_plan_known",
                "case_decided",
            ),
        ),
        "k_sl_2c_d_r4": (
            (),
            (
                "case_handed_over",
                "executive_offer_active",
                "antagonist_split_known",
                "purge_clock_started",
                "route_plan_ready",
                "executive_office_required_for_broadcast",
                "combined_broadcast_rescue_plan_known",
                "case_decided",
            ),
        ),
        "k_sl_2c_d_r5": (
            (),
            (
                "case_swapped",
                "executive_expects_decoy",
                "executive_offer_active",
                "antagonist_split_known",
                "purge_clock_started",
                "route_plan_ready",
                "executive_office_required_for_broadcast",
                "combined_broadcast_rescue_plan_known",
                "case_decided",
            ),
        ),
    }
    for reveal_id, (required, established) in expected_2c.items():
        reveal = knowledge[reveal_id]
        assert tuple(item.fact_id for item in reveal.requires) == required
        assert tuple(item.fact_id for item in reveal.establishes) == established

    expected_3a = {
        "k_sl_3a_a_r1": ((), ("friend_reached", "uprising_prepared")),
        "k_sl_3a_a_r2": ((), ("friend_reached", "uprising_prepared")),
        "k_sl_3a_b_r1": (("friend_reached",), ("behavioral_experiments_known", "conditioned_release_plan_known")),
        "k_sl_3a_b_r2": ((), ("behavioral_experiments_known",)),
        "k_sl_3a_c_r1": (
            ("friend_reached", "military_override_codes_available", "official_freed_3a"),
            (
                "detention_uprising_started",
                "signal_given_by_player",
                "blocks_sealed_late",
                "antagonist_framed_officials_known",
            ),
        ),
        "k_sl_3a_c_r2": (
            ("friend_reached", "military_override_codes_available", "official_freed_3a", "blocks_sealed_late"),
            ("detention_uprising_started", "signal_given_by_player", "official_left_behind"),
        ),
        "k_sl_3a_c_r3": (
            ("friend_reached", "military_override_codes_available", "official_freed_3a", "blocks_sealed_late"),
            ("detention_uprising_started",),
        ),
        "k_sl_3a_f_r1": (("friend_reached",), ("wrist_tags_read",)),
        "k_sl_3a_g_r1": (("friend_reached",), ("radio_loop_known",)),
        "k_sl_3a_h_r1": (
            ("friend_reached", "behavioral_experiments_known", "lemon_cake_calendar_read"),
            ("friend_private_proof",),
        ),
        "k_sl_3a_i_r1": (("friend_reached",), ("checkpoint_opened",)),
        "k_sl_3a_j_r1": (
            (),
            ("official_believes", "military_override_codes_available", "override_codes_deadline_known"),
        ),
        "k_sl_3a_j_r2": (
            ("friend_reached",),
            ("official_believes", "military_override_codes_available", "override_codes_deadline_known"),
        ),
        "k_sl_3a_j_r3": (
            ("radio_loop_known",),
            ("official_believes", "military_override_codes_available", "override_codes_deadline_known"),
        ),
        "k_sl_3a_k_route_effects": (("signal_window_missed",), ("detention_uprising_started", "blocks_sealed_late")),
        "k_sl_3a_l_r1": (("friend_reached", "military_override_codes_available"), ("authorization_kept_3a",)),
        "k_sl_3a_m_r1": (("friend_reached", "military_override_codes_available"), ("signal_refusal_heard",)),
        "k_sl_3a_m_r2": (("friend_reached",), ("signal_refusal_heard",)),
        "k_sl_3a_n_r1": (
            ("official_believes",),
            (
                "official_freed_3a",
                "antagonist_framed_officials_known",
                "detention_lockdown_spreading",
                "blocks_sealed_late",
            ),
        ),
        "k_sl_3a_o_r1": (("official_believes", "detention_lockdown_spreading"), ("official_refusal_heard",)),
        "k_sl_3a_o_r2": (("detention_lockdown_spreading", "official_freed_3a"), ("official_refusal_heard",)),
    }
    for reveal_id, (required, established) in expected_3a.items():
        assert tuple(item.fact_id for item in knowledge[reveal_id].requires) == required
        assert tuple(item.fact_id for item in knowledge[reveal_id].establishes) == established

    pacing = next(item for item in PACKAGE.pacing.scenes if item.scene_id == "2C")
    assert (pacing.min_turns, pacing.nudge_after_turns, pacing.handoff_after_turns) == (8, 9, 16)
    transition = next(item for item in PACKAGE.pacing.transitions if item.id == "t_2c_3a")
    assert [(item.fact_id, item.equals) for item in transition.triggers] == [
        ("combined_broadcast_rescue_plan_known", True),
        ("transfer_stairs_reached", True),
    ]
    assert transition.required_dependencies == ("theorist",)

    bridge = next(item for item in PACKAGE.storylet_routes.bridge_events if item.id == "bridge_2c_combined_plan")
    assert bridge.activation.all_facts_true == (
        "purge_clock_started",
        "route_plan_ready",
        "executive_office_required_for_broadcast",
    )
    assert tuple(item.fact_id for item in bridge.operations) == ("combined_broadcast_rescue_plan_known",)

    stairs_opened = next(item for item in PACKAGE.storylet_routes.bridge_events if item.id == "bridge_2c_stairs_opened")
    assert stairs_opened.activation.all_facts_true == ("transfer_door_opened",)
    assert tuple(item.fact_id for item in stairs_opened.operations) == ("transfer_stairs_reached",)

    stairs_forced = next(item for item in PACKAGE.storylet_routes.bridge_events if item.id == "bridge_2c_stairs_forced")
    assert stairs_forced.activation.all_facts_true == ("transfer_door_forced",)
    assert tuple(item.fact_id for item in stairs_forced.operations) == ("transfer_stairs_reached",)

    bridge_3a = next(item for item in PACKAGE.storylet_routes.bridge_events if item.id == "bridge_3a_command_assault")
    assert bridge_3a.activation.all_facts_true == (
        "friend_reached",
        "detention_uprising_started",
        "military_override_codes_available",
    )
    assert bridge_3a.realization_storylets == ("SL-3A-A", "SL-3A-J", "SL-3A-C")
