from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_request import build_draft_payload, offered_opportunities
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from tests.refusal_helpers import is_engine_refusal
from tests.story_words import sw

ROOT = Path(__file__).parents[1]


def _state_with_offer() -> RuntimeState:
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


def _projection(state: RuntimeState):
    return KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")


def _reply(**overrides):
    value = {
        "prose": sw("$player.first studies the drawer."),
        "attempt": {"about": ["drawer"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
    value.update(overrides)
    return value


def test_offer_uses_opaque_handles_in_offer_order():
    state = _state_with_offer()
    projection = _projection(state)

    assert offered_opportunities(projection) == {"o1": "k_sl_1a_b_r0", "o2": "k_sl_1a_f_r2"}
    payload = build_draft_payload(state, command="Inspect the drawer.", projection=projection)

    assert [row["handle"] for row in payload["opportunities"]] == ["o1", "o2"]
    assert all(set(row) == {"handle", "earn_when"} for row in payload["opportunities"])


def test_an_opportunity_row_has_no_needs():
    state = _state_with_offer()
    projection = _projection(state)
    payload = build_draft_payload(state, command="Inspect the drawer.", projection=projection)

    assert all(set(row) == {"handle", "earn_when"} for row in payload["opportunities"])


def test_a_reply_asking_for_a_reveal_whose_thing_it_moved_away_is_still_refused():
    state = _state_with_offer()
    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": _reply(
                    discovery="o1",
                    changes=[
                        {
                            "op": "place",
                            "thing": sw("$player.first"),
                            "to": "outside the house",
                            "by": sw("$player.first"),
                        }
                    ],
                ),
            }
        ]
    )

    result = run_draft_line(state, "Inspect the drawer.", fake, repair_used=True)

    assert result.records[0].refusals[0].model_dump(mode="json") == {
        "step": 8,
        "code": "discovery_not_eligible",
        "fields": ["discovery"],
    }


def test_offer_leaves_out_secret_text_and_ids():
    state = _state_with_offer()
    projection = _projection(state)
    payload_text = json.dumps(build_draft_payload(state, command="Inspect the drawer.", projection=projection))

    for reveal in projection.candidates:
        if reveal.id in offered_opportunities(projection).values():
            assert reveal.id not in payload_text
            assert (reveal.delivery_text or "") not in payload_text
            assert reveal.statement not in payload_text


def test_no_offer_sends_nothing_about_discovery():
    package = load_story_package(ROOT / "data" / "stories" / "continuity-initiative")
    state = RuntimeState.bootstrap(package)
    projection = _projection(state)
    payload = build_draft_payload(state, command="Inspect the room.", projection=projection)

    assert offered_opportunities(projection) == {}
    assert "opportunities" not in payload
    assert payload["reply_format"]["discovery"] is None
    assert all("discovery" not in line.casefold() for line in payload["instructions"])


def test_unoffered_handle_is_refused():
    state = _state_with_offer()
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(discovery="o99")}])

    result = run_draft_line(state, "Inspect the drawer.", fake, repair_used=True)

    assert result.published == result.records[0].text
    assert is_engine_refusal(result.published)
    assert result.records[0].refusals[0].model_dump(mode="json") == {
        "step": 8,
        "code": "unknown_handle",
        "fields": ["discovery"],
    }
