from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_threads import apply_thread_effects
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.world_model import world_for
from tests.story_words import sw, sw_data
from tests.test_draft_turn import state_for

ROOT = Path(__file__).parents[1]
CASES = sw_data(json.loads((ROOT / "tests/fixtures/draft_turn/cases.json").read_text()))
T02 = next(case for case in CASES if case["id"] == "T02")
T08 = next(case for case in CASES if case["id"] == "T08")
DEFAULT_REPLY = sw("$player.first examines the paper boat.")


def _quiet_choose(monkeypatch):
    import storygame.runtime.draft_cue_wiring as wiring

    original = wiring.choose_cue

    def choose(records, **kwargs):
        kwargs.update(beat_now=False, beat_next=False, nudge_now=False)
        return original(records, **kwargs)

    monkeypatch.setattr(wiring, "choose_cue", choose)


def _reply(text=DEFAULT_REPLY):
    return {
        "prose": text,
        "attempt": {"about": ["paper boat"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }


def _open_and_pursue(state, monkeypatch, pursuits=2):
    _quiet_choose(monkeypatch)
    first_model = FakeModel(T02["calls"])
    first = run_draft_line(state, T02["line"], first_model, line_index=1)
    earlier = first.records
    for line_index in range(2, pursuits + 2):
        model = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply()}])
        result = run_draft_line(
            state,
            "Examine the paper boat.",
            model,
            earlier=earlier,
            line_index=line_index,
        )
        earlier = (*earlier, *result.records)
    return earlier


def _open_promise(state, monkeypatch):
    _quiet_choose(monkeypatch)
    fake = FakeModel(T08["calls"])
    result = run_draft_line(state, T08["line"], fake, line_index=1)
    event = next(event for event in result.records[0].thread_events if event.promiser)
    return result.records, event.deadline_turn


def test_a_promise_about_a_plain_thing_starts_one_thread(monkeypatch):
    state = state_for()
    _quiet_choose(monkeypatch)
    first = run_draft_line(state, T02["line"], FakeModel(T02["calls"]), line_index=1)
    paper_boat = next(addition.id for addition in first.records[0].additions if addition.role == "scenery")
    record = first.records[0].model_validate(
        {
            **first.records[0].model_dump(mode="python"),
            "line_index": 2,
            "command": "Promise to keep the paper boat safe.",
            "turn_before": 1,
            "turn_after": 2,
            "about_ids": [paper_boat],
            "commitments": [{"kind": "promise", "by": "player", "to": "player", "about": [paper_boat]}],
            "thread_events": [],
        }
    )
    result = apply_thread_effects(state, record)

    assert [event.event for event in result.thread_events] == ["opened"]


def test_the_closing_line_is_sent_after_two_pursuits(monkeypatch):
    state = state_for()
    earlier = _open_and_pursue(state, monkeypatch)
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first sets the paper boat down."))}])

    result = run_draft_line(state, "Wait.", fake, earlier=earlier, line_index=4)

    assert fake.log[-1]["payload"]["instructions"][-1] == (
        "If this action concerns the paper boat, settle it now: pay it off through the goal, "
        "or show plainly it holds nothing more."
    )
    assert result.records[-1].cues[-1].model_dump() == {
        "kind": "closing",
        "thread_id": "t1",
        "entity_id": "n_paper_boat_1",
        "opportunity_id": None,
    }


def test_an_expired_promise_is_cued(monkeypatch):
    state = state_for()
    earlier, deadline = _open_promise(state, monkeypatch)
    promise = next(event for record in earlier for event in record.thread_events if event.promiser)
    for fact in state.facts.matching("thread_thing", promise.thread_id):
        state.facts.retract_fact(fact)
    state.facts.assert_fact(Fact(predicate="thread_thing", subject=promise.thread_id, value="manuscript_pages"))
    for fact in state.facts.matching("thread_target", promise.thread_id):
        state.facts.retract_fact(fact)
    state.facts.assert_fact(Fact(predicate="thread_target", subject=promise.thread_id, value="manuscript_pages"))
    assert world_for(state.package, state.facts).move(promise.promiser, "kitchen", by="player").ok
    state.turn_index = deadline - 2
    before = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first waits."))}])

    before_result = run_draft_line(state, "Wait.", before, earlier=earlier, line_index=2)
    assert not any("settle it now" in line for line in before.log[-1]["payload"]["instructions"])
    assert not any(cue.kind == "closing" for record in before_result.records for cue in record.cues)

    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first waits again."))}])

    deadline_result = run_draft_line(state, "Wait.", fake, earlier=(*earlier, *before_result.records), line_index=3)

    assert any("settle it now" in line for line in fake.log[-1]["payload"]["instructions"])
    assert deadline_result.records[-1].cues[-1].model_dump() == {
        "kind": "closing",
        "thread_id": promise.thread_id,
        "entity_id": "manuscript_pages",
        "opportunity_id": None,
    }


def test_out_of_view_sends_no_cue(monkeypatch):
    state = state_for()
    earlier = _open_and_pursue(state, monkeypatch)
    thing = earlier[-1].thread_events[-1].thing
    world = world_for(state.package, state.facts)
    assert world.move(thing, "outside_house", by="player").ok
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first waits."))}])

    run_draft_line(state, "Wait.", fake, earlier=earlier, line_index=4)

    assert not any("settle it now" in line for line in fake.log[-1]["payload"]["instructions"])


def test_the_least_recently_sent_goes_first(monkeypatch):
    state = state_for()
    earlier = _open_and_pursue(state, monkeypatch)
    first = earlier[-1].model_validate(
        {
            **earlier[-1].model_dump(mode="python"),
            "cues": [{"kind": "closing", "thread_id": "t1", "entity_id": "n_paper_boat_1"}],
        }
    )
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first waits."))}])

    run_draft_line(state, "Wait.", fake, earlier=(*earlier, first), line_index=5)

    assert any("settle it now" in line for line in fake.log[-1]["payload"]["instructions"])


def test_only_the_last_piece_carries_it(monkeypatch):
    state = state_for()
    earlier = _open_and_pursue(state, monkeypatch)
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first examines the paper boat."))},
            {"kind": "draft", "piece": 2, "reply": _reply(sw("$player.first examines the paper boat."))},
        ]
    )

    run_draft_line(state, "Examine the paper boat and examine the paper boat.", fake, earlier=earlier, line_index=4)

    assert all("settle it now" not in line for line in fake.log[0]["payload"]["instructions"])
    assert any("settle it now" in line for line in fake.log[1]["payload"]["instructions"])


def test_off_route_drops_goal_cues(monkeypatch):
    state = state_for()
    earlier, deadline = _open_promise(state, monkeypatch)
    promise = next(event for record in earlier for event in record.thread_events if event.promiser)
    for fact in state.facts.matching("thread_thing", promise.thread_id):
        state.facts.retract_fact(fact)
    state.facts.assert_fact(Fact(predicate="thread_thing", subject=promise.thread_id, value="manuscript_pages"))
    for fact in state.facts.matching("thread_target", promise.thread_id):
        state.facts.retract_fact(fact)
    state.facts.assert_fact(Fact(predicate="thread_target", subject=promise.thread_id, value="manuscript_pages"))
    assert world_for(state.package, state.facts).move(promise.promiser, "kitchen", by="player").ok
    state.turn_index = deadline - 1
    state.facts.assert_fact(Fact(predicate="off_route", subject="story", value="true"))
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first waits."))}])

    run_draft_line(state, "Wait.", fake, earlier=earlier, line_index=4)

    assert any("settle it now" in line for line in fake.log[-1]["payload"]["instructions"])
