from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

ROOT = Path(__file__).parents[1]
PACKAGE = load_story_package(ROOT / "data/stories/continuity-initiative")
BROKEN = '{"prose": "The officer grabs for the card.", "attempt": '


def _reading_state() -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    for fact_id in ("key_evidence_recovered", "card_returned_1a"):
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    state.active_event_ids.add("SL-1A-B")
    world = world_for(state.package, state.facts)
    assert world.reveal("key_evidence").ok
    assert world.move("key_evidence", "player", by="player").ok
    assert world.move("player", "truck_driver_seat", by="player").ok
    assert world.move("player_laptop", "player", by="player").ok
    return state


def _prose_only() -> str:
    return json.dumps({"prose": "The officer grabs for the card.", "attempt": {"about": [], "relocates": []}})


def test_unreadable_replies_on_a_find_publish_the_written_text_and_record_it() -> None:
    state = _reading_state()
    claim = PACKAGE.knowledge_indexes.by_id["k_sl_1a_b_r1"]
    model = FakeModel([{"kind": "draft", "piece": 1, "raw": raw} for raw in (BROKEN, BROKEN, _prose_only())])

    result = run_draft_line(state, "Plug the memory card into the laptop.", model, earlier=[])

    assert claim.delivery_text in result.published
    assert "grabs for the card" not in result.published
    assert "was not done" not in result.published
    assert len(model.requests) == 2
    for effect in claim.establishes:
        if effect.op == "assert":
            assert Fact(predicate=effect.fact_id, subject="story", value="true") in state.facts.asserted
    assert result.records[-1].fallback is False


def test_unreadable_replies_on_an_ordinary_command_still_ask_for_prose_only() -> None:
    state = _reading_state()
    model = FakeModel([{"kind": "draft", "piece": 1, "raw": raw} for raw in (BROKEN, BROKEN, _prose_only())])

    run_draft_line(state, "Hum a tune.", model, earlier=[])

    assert len(model.requests) == 3
    assert sw("$player.first")
