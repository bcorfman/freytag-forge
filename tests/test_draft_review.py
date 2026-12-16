from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_near_miss import near_miss_entity, near_miss_lines
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_request import offered_opportunities
from storygame.runtime.draft_review import review_instruction_lines
from storygame.runtime.draft_scorer import score_line
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.persistence import RuntimeStateSqliteStore
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from tests.story_words import sw, sw_data

ROOT = Path(__file__).parents[1]


def _state() -> RuntimeState:
    package = load_story_package(ROOT / "data" / "stories" / "continuity-initiative")
    state = RuntimeState.bootstrap(package)
    state.active_event_ids.update({"SL-1A-E", "SL-1A-F"})
    for reveal_id in ("k_sl_1a_f_r1", "k_sl_1a_f_r3"):
        reveal = package.knowledge_indexes.by_id[reveal_id]
        for effect in reveal.establishes:
            state.facts.assert_fact(Fact(predicate=effect.fact_id, subject="story", value=str(effect.value).lower()))
        state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject=reveal_id, value="true"))
        state.fired_event_ids.add(reveal.source.storylet_id)
    return state


def _draft(discovery=None):
    return {
        "prose": sw("$player.first feels along the underside of the drawer."),
        "attempt": {"about": ["drawer"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": discovery,
    }


def _review(discovery_met="yes"):
    return {"answers_command": "yes", "changes_match": "yes", "discovery_met": discovery_met, "conflicts": []}


def test_grant_publishes_delivery_once():
    state = _state()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _draft("o:k_sl_1a_b_r0")},
            {"kind": "review", "piece": 1, "reply": _review()},
        ]
    )
    result = run_draft_line(state, "Run my fingers along the underside of the drawer.", fake, repair_used=True)

    record = result.records[0]
    assert record.discovery.granted is True
    assert record.deliveries == ["k_sl_1a_b_r0"]
    delivery = state.package.knowledge_indexes.by_id["k_sl_1a_b_r0"].delivery_text
    assert result.published.count(delivery) == 1
    assert [call.kind for call in record.model_calls] == ["draft", "review"]


def test_denied_discovery_publishes_without_delivery():
    state = _state()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _draft("o:k_sl_1a_b_r0")},
            {"kind": "review", "piece": 1, "reply": _review("no")},
        ]
    )
    result = run_draft_line(state, "Run my fingers along the underside of the drawer.", fake, repair_used=True)

    assert result.published == result.records[0].text
    assert not result.published.startswith("That did not work.")
    assert result.records[0].discovery.granted is False
    assert result.records[0].deliveries == []
    assert state.turn_index == 1
    assert [item.code for item in result.records[0].refusals] == ["discovery_denied"]


def test_review_counts_conflict_in_authored_delivery_quote():
    state = _state()
    delivery = state.package.knowledge_indexes.by_id["k_sl_1a_b_r0"].delivery_text
    quoted = delivery.split()[0]
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _draft("o:k_sl_1a_b_r0")},
            {
                "kind": "review",
                "piece": 1,
                "reply": {
                    "answers_command": "yes",
                    "changes_match": "yes",
                    "discovery_met": "yes",
                    "conflicts": [{"caused_by": "draft", "draft_words": quoted, "fact": "f1", "uncertain": False}],
                },
            },
        ]
    )
    result = run_draft_line(state, "Run my fingers along the underside of the drawer.", fake, repair_used=True)
    assert [item.code for item in result.records[0].refusals] == ["review_conflict"]
    assert len(result.records[0].review.conflicts) == 1


def test_review_transport_error_restores_line():
    state = _state()
    before = state.snapshot()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _draft("o:k_sl_1a_b_r0")},
            {"kind": "error", "piece": 1, "error": "timeout"},
        ]
    )
    result = run_draft_line(state, "Run my fingers along the underside of the drawer.", fake)

    assert result.records[0].stop == "infrastructure"
    assert result.records[0].line_restored is True
    assert [call.kind for call in result.records[0].model_calls] == ["draft", "review"]
    assert state.snapshot() == before


def test_near_miss_is_spaced():
    assert near_miss_lines("drawer") == [
        "The listed discovery was not earned.",
        "Answer the attempt without it.",
        "Show one thing the player notices about drawer.",
    ]
    state = _state()
    reveal_id = "k_sl_1a_b_r0"
    item = state.package.knowledge_indexes.by_id[reveal_id].model_copy(
        update={"reach_entity_ids": ("friend_drawer", "friend_workstation")}
    )
    knowledge = state.package.knowledge.model_copy(
        update={
            "knowledge": tuple(item if entry.id == reveal_id else entry for entry in state.package.knowledge.knowledge)
        }
    )
    indexes = state.package.knowledge_indexes.model_copy(
        update={"by_id": {**state.package.knowledge_indexes.by_id, reveal_id: item}}
    )
    state.package = state.package.model_copy(update={"knowledge": knowledge, "knowledge_indexes": indexes})

    assert near_miss_entity(state, reveal_id, [], line_index=1) == "friend_drawer"
    cue = PieceRecord(
        line_index=5,
        piece_index=1,
        command="search",
        scene=state.current_scene_id,
        freytag_phase="rising",
        objective_id=state.current_scene_id,
        turn_before=0,
        turn_after=1,
        outcome="committed",
        cues=[{"kind": "near_miss", "opportunity_id": reveal_id, "entity_id": "friend_drawer"}],
    )
    assert near_miss_entity(state, reveal_id, [cue], line_index=6) is None
    assert near_miss_entity(state, reveal_id, [cue], line_index=8) == "friend_workstation"


def test_t11_scores_pass_end_to_end():
    state = _state()
    before = RuntimeStateSqliteStore._payload(state)
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _draft("o:k_sl_1a_b_r0")},
            {"kind": "review", "piece": 1, "reply": _review()},
        ]
    )
    result = run_draft_line(state, "Run my fingers along the underside of the drawer.", fake)
    after = RuntimeStateSqliteStore._payload(state)
    case = next(
        row
        for row in sw_data(json.loads((ROOT / "tests" / "fixtures" / "draft_turn" / "cases.json").read_text()))
        if row["id"] == "T11"
    )
    case = {
        **case,
        "expect": {
            **case["expect"],
            "terms": [term for term in case["expect"]["terms"] if term != "review_saw_delivery"],
        },
    }
    delivery = state.package.knowledge_indexes.by_id["k_sl_1a_b_r0"].delivery_text
    score = score_line(
        case,
        records=result.records,
        published=result.published,
        calls=fake.log,
        delivery_texts={"k_sl_1a_b_r0": delivery},
        package=state.package,
        snapshots={"line": before, "piece:1": after, "after": after},
    )
    assert score.failed == ()
    assert score.unscored == ()


def test_review_lines_are_trimmed():
    assert review_instruction_lines({"discovery": True, "facts": True, "additions": False}) == [
        "Check whether the draft answers the player's command.",
        "Check whether the listed changes match the draft.",
        "Check whether a requested discovery fulfills its condition.",
        "Check whether the draft changes an established fact without recording it.",
        "Say whether the command or the draft causes each conflict.",
        "Point to the conflicting statements for each problem you find.",
        "Say when the evidence is uncertain.",
        "Return only the requested review object.",
    ]


def test_every_eligible_clue_is_offered():
    state = _state()
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    assert len(offered_opportunities(projection)) == len(
        tuple(item for item in projection.reveal_universe if item.earn_when and item.delivery_text)
    )
