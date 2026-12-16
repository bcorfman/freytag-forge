from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from tests.test_draft_review import _draft, _review

ROOT = Path(__file__).parents[1]
DISCOVERY = "o:k_sl_1a_b_r0"
COMMAND = "Run my fingers along the underside of the drawer."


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


def _clean_reply():
    return _draft()


def test_a_denied_discovery_after_a_repair_publishes_without_it():
    state = _state()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _draft(DISCOVERY)},
            {"kind": "review", "piece": 1, "reply": _review("no")},
            {"kind": "draft", "piece": 1, "reply": _clean_reply()},
        ]
    )

    result = run_draft_line(state, COMMAND, fake)

    record = result.records[0]
    assert result.published == record.text
    assert "That did not work." not in result.published
    assert record.repair is not None and record.repair.attempted
    assert record.discovery is None
    assert [item.code for item in record.refusals] == ["discovery_denied"]
    assert record.deliveries == []


def test_a_repeated_denied_claim_publishes_without_it():
    state = _state()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _draft(DISCOVERY)},
            {"kind": "review", "piece": 1, "reply": _review("no")},
            {"kind": "draft", "piece": 1, "reply": _draft(DISCOVERY)},
        ]
    )

    result = run_draft_line(state, COMMAND, fake)

    record = result.records[0]
    assert "That did not work." not in result.published
    assert record.discovery is not None and record.discovery.granted is False
    assert [item.code for item in record.refusals] == ["discovery_denied", "discovery_denied_before"]
    assert [call.kind for call in record.model_calls] == ["draft", "review", "draft"]
    assert record.deliveries == []


def test_a_denied_discovery_still_gets_its_one_repair():
    state = _state()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _draft(DISCOVERY)},
            {"kind": "review", "piece": 1, "reply": _review("no")},
            {"kind": "draft", "piece": 1, "reply": _clean_reply()},
        ]
    )

    result = run_draft_line(state, COMMAND, fake)

    assert len(fake.requests) == 3
    assert "repair" in fake.requests[2].payload
    assert result.records[0].repair is not None and result.records[0].repair.attempted


def test_a_denied_discovery_with_a_counted_conflict_is_still_refused():
    state = _state()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _draft(DISCOVERY)},
            {
                "kind": "review",
                "piece": 1,
                "reply": {
                    **_review("no"),
                    "conflicts": [{"caused_by": "draft", "draft_words": "drawer", "fact": "f1", "uncertain": False}],
                },
            },
        ]
    )

    result = run_draft_line(state, COMMAND, fake, repair_used=True)

    assert result.published.startswith("That did not work.")
    assert [item.code for item in result.records[0].refusals] == ["discovery_denied", "review_conflict"]
    assert state.turn_index == 0


def test_no_condition_asks_for_what_the_reply_cannot_show():
    package = load_story_package(ROOT / "data" / "stories" / "continuity-initiative")
    conditions = {item.id: item.earn_when for item in package.knowledge.knowledge if item.earn_when}

    assert conditions["k_sl_2b_b_r4"] == "tells Brandon to leave his name in the build record"
    assert conditions["k_sl_2b_b_r5"] == "lets Brandon erase his name from the build record"
    assert conditions["k_sl_3b_d_r1"] == (
        "accesses, examines, inspects, reads, or checks Charles's remote channel or executive screen"
    )
