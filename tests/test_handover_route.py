from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_pending import resolve_draft_warning
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.story_words import sw

ROOT = Path(__file__).parents[1]
PACKAGE = load_story_package(ROOT / "data/stories/continuity-initiative")
HANDOVER_FACTS = ("key_evidence_recovered", "friend_warning_known")


def _state(*, facts: tuple[str, ...] = HANDOVER_FACTS) -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    for fact_id in facts:
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    return state


def _handover_reply() -> dict:
    return {
        "prose": sw("$player.first gives the memory card to $officer.full."),
        "attempt": {"about": ["memory card", "officer"], "relocates": ["memory card"]},
        "clarify": [],
        "additions": [],
        "changes": [
            {
                "op": "place",
                "thing": "memory card",
                "to": "officer",
                "by": sw("$player.first"),
            }
        ],
        "commitments": [],
        "discovery": None,
    }


def _card_read_reply() -> dict:
    return {
        "prose": sw("$player.first plugs the memory card into the laptop."),
        "attempt": {"about": ["memory card", "laptop"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": "o1",
    }


def _review() -> dict:
    return {"answers_command": "yes", "changes_match": "yes", "discovery_met": "yes", "conflicts": []}


def test_handing_the_card_to_the_officer_warns_then_commits_the_handover() -> None:
    state = _state()
    world = world_for(state.package, state.facts)
    assert world.reveal("key_evidence").ok
    assert world.move("key_evidence", "player", by="player").ok
    assert world.move("player", "kitchen", by="player").ok
    assert world.move("officer", "kitchen", by="player").ok

    result = run_draft_line(
        state,
        "Give the memory card to the officer.",
        FakeModel([{"kind": "draft", "piece": 1, "reply": _handover_reply()}]),
        repair_used=True,
    )

    assert result.records[0].stop == "warning"
    assert result.records[0].warning.sources == ["story_break"]
    assert world_for(state.package, state.facts).holder("key_evidence") == "player"

    continued = resolve_draft_warning(state, "continue")

    assert sw("$player.first gives the memory card") in continued.published
    assert world_for(state.package, state.facts).holder("key_evidence") == "officer"
    assert all(
        Fact(predicate=fact_id, subject="story", value="true") in state.facts.asserted
        for fact_id in ("card_handed_over", "card_away", "patrol_departed")
    )


def test_returned_unread_card_leaves_scene_one_a_without_a_stall() -> None:
    state, engine = scene_engine(
        PACKAGE,
        "1A",
        true_facts=("key_evidence_recovered", "card_handed_over", "card_returned_1a"),
        turn_index=12,
    )
    state.scene_entered_at_turn = 0
    engine._activate_pacing()
    idle = json.dumps(
        {
            "prose": sw("$player.first looks around."),
            "attempt": {"about": [], "relocates": []},
            "clarify": [],
            "additions": [],
            "changes": [],
            "commitments": [],
            "discovery": None,
        }
    )
    model = FakeModel([{"kind": "draft", "piece": 1, "raw": idle}] * 3)

    for _ in range(3):
        run_draft_line(state, "Look around.", model, earlier=[])
        if state.current_scene_id != "1A":
            break

    assert state.current_scene_id != "1A"
    assert Fact(predicate="card_read_1a", subject="story", value="true") in state.facts.asserted


def test_returned_card_reading_claim_publishes_the_live_discovery_prose() -> None:
    state = _state(facts=("key_evidence_recovered", "card_returned_1a"))
    state.active_event_ids.add("SL-1A-B")
    world = world_for(state.package, state.facts)
    assert world.reveal("key_evidence").ok
    assert world.move("key_evidence", "player", by="player").ok
    assert world.move("player", "truck_driver_seat", by="player").ok
    assert world.move("player_laptop", "player", by="player").ok
    live_prose = PACKAGE.knowledge_indexes.by_id["k_sl_1a_b_r1"].delivery_text

    result = run_draft_line(
        state,
        "Plug the memory card into the laptop.",
        FakeModel(
            [
                {"kind": "draft", "piece": 1, "reply": _card_read_reply()},
                {"kind": "review", "piece": 1, "reply": _review()},
            ]
        ),
        earlier=[],
    )

    assert live_prose in result.published
    assert sw("$player.first plugs the memory card into the laptop.") not in result.published


def test_card_held_by_the_officer_makes_reading_discovery_ineligible() -> None:
    state = _state(facts=("key_evidence_recovered", "card_handed_over", "card_away", "patrol_departed"))
    state.active_event_ids.add("SL-1A-B")
    world = world_for(state.package, state.facts)
    assert world.reveal("key_evidence").ok
    assert world.move("key_evidence", "officer", by="player").ok
    assert world.move("player", "truck_driver_seat", by="player").ok
    assert world.move("player_laptop", "player", by="player").ok
    refused_claim = _card_read_reply()
    refused_claim["discovery"] = None
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _card_read_reply()},
            {"kind": "draft", "piece": 1, "reply": refused_claim},
        ]
    )

    result = run_draft_line(state, "Plug the memory card into the laptop.", fake, earlier=[])

    assert "k_sl_1a_b_r1" not in fake.requests[0].handles.values()
    assert PACKAGE.knowledge_indexes.by_id["k_sl_1a_b_r1"].delivery_text not in result.published
