from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from tests.story_words import sw
from tests.test_draft_review import _draft, _review

ROOT = Path(__file__).parents[1]
DISCOVERY = "o:k_sl_1a_b_r0"
COMMAND = "Run my fingers slowly along the underside of the drawer."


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


def test_a_denied_discovery_publishes_without_a_repair():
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
    assert record.repair is None
    assert record.discovery is not None and record.discovery.granted is False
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
    assert [item.code for item in record.refusals] == ["discovery_denied"]
    assert [call.kind for call in record.model_calls] == ["draft", "review"]
    assert record.deliveries == []


def test_a_denied_discovery_does_not_get_a_repair():
    state = _state()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _draft(DISCOVERY)},
            {"kind": "review", "piece": 1, "reply": _review("no")},
            {"kind": "draft", "piece": 1, "reply": _clean_reply()},
        ]
    )

    result = run_draft_line(state, COMMAND, fake)

    assert len(fake.requests) == 2
    assert result.records[0].repair is None


def test_a_denied_discovery_ignores_a_counted_conflict():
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

    assert not result.published.startswith("That did not work.")
    assert [item.code for item in result.records[0].refusals] == ["discovery_denied"]
    assert state.turn_index == 1


def test_no_condition_asks_for_what_the_reply_cannot_show():
    package = load_story_package(ROOT / "data" / "stories" / "continuity-initiative")
    conditions = {item.id: item.earn_when for item in package.knowledge.knowledge if item.earn_when}

    assert conditions["k_sl_2b_b_r4"] == (
        sw(
            "tells $theorist.first to leave his name on the brass plate, or walks off with th"
            "e case before he can scrape it"
        )
    )
    assert conditions["k_sl_2b_b_r5"] == sw("lets $theorist.first scrape his name off the brass plate")
    assert conditions["k_sl_3b_d_r1"] == sw(
        "answers, switches on, or listens to $antagonist.first's channel, or hears his remote voice"
    )
