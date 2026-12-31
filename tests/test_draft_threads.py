from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_pending import resolve_draft_warning
from storygame.runtime.draft_scorer import score_line
from storygame.runtime.draft_threads import apply_thread_effects
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.persistence import RuntimeStateSqliteStore
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw, sw_data

ROOT = Path(__file__).parents[1]
CASES = {row["id"]: row for row in sw_data(json.loads((ROOT / "tests/fixtures/draft_turn/cases.json").read_text()))}
CASES["T02"]["calls"][0]["reply"]["attempt"]["makes"] = ["paper boat"]


def state_for() -> RuntimeState:
    return RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))


def payload(state: RuntimeState) -> str:
    return RuntimeStateSqliteStore._payload(state)


def test_a_lead_is_pursued_and_paid_off() -> None:
    case = CASES["T08"]
    state = state_for()
    result = run_draft_line(state, case["line"], FakeModel(case["calls"]), line_index=1)
    assert any(event.event == "opened" for event in result.records[0].thread_events)


def test_a_plain_new_thing_starts_a_thread_only_when_pursued() -> None:
    case = CASES["T02"]
    state = state_for()
    first = run_draft_line(state, case["line"], FakeModel(case["calls"]), line_index=1)
    assert not first.records[0].thread_events
    reply = {
        "prose": sw("$player.first looks at the paper boat."),
        "attempt": {"about": ["paper boat"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
    second = run_draft_line(
        state,
        "Look at the paper boat.",
        FakeModel([{"kind": "draft", "piece": 1, "reply": reply}]),
        earlier=first.records,
        line_index=2,
    )
    assert any(event.event == "pursued_without_result" for event in second.records[0].thread_events)


def test_authored_things_never_start_a_thread() -> None:
    case = CASES["T09"]
    state = state_for()
    result = run_draft_line(state, case["line"], FakeModel(case["calls"]), line_index=1)
    assert not any(event.event == "opened" for event in result.records[0].thread_events)


def test_an_uncued_promise_lapses() -> None:
    case = CASES["T08"]
    state = state_for()
    result = run_draft_line(state, case["line"], FakeModel(case["calls"]), line_index=1)
    event = next(event for event in result.records[0].thread_events if event.promiser)
    assert event.deadline_turn is not None
    assert any(fact.subject == event.thread_id and fact.predicate == "thread_deadline" for fact in state.facts.asserted)


def test_a_carrying_piece_closes_it_empty(monkeypatch) -> None:
    case = CASES["T08"]
    state = state_for()
    first = run_draft_line(state, case["line"], FakeModel(case["calls"]), line_index=1)
    thread = next(event.thread_id for event in first.records[0].thread_events if event.event == "opened")
    monkeypatch.setattr(
        "storygame.runtime.draft_cue_wiring.choose_cue",
        lambda *args, **kwargs: {"kind": "closing", "thread_id": thread, "entity_id": first.records[0].additions[0].id},
    )
    monkeypatch.setattr("storygame.runtime.draft_cue_wiring.cue_lines", lambda *args, **kwargs: [])
    reply = {
        "prose": "Nothing changes.",
        "attempt": {"about": ["delivery driver"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
    result = run_draft_line(
        state, "Wait.", FakeModel([{"kind": "draft", "piece": 1, "reply": reply}]), earlier=first.records, line_index=2
    )
    assert any(event.event == "closed_empty" for event in result.records[0].thread_events)


@pytest.mark.skip(reason="warning/go-back flow was removed")
def test_a_held_piece_applies_threads_only_on_continue() -> None:
    case = CASES["T19"]
    state = state_for()
    for fact in (
        Fact(predicate="friend_warning_known", subject="story", value="true"),
        Fact(predicate="key_evidence_recovered", subject="story", value="true"),
        Fact(predicate="knowledge_narrated", subject="k_sl_1a_b_r0", value="true"),
        Fact(predicate="knowledge_narrated", subject="k_sl_1a_b_r2", value="true"),
    ):
        state.facts.assert_fact(fact)
    world = world_for(state.package, state.facts)
    world.set_status("friend_phone", "destroyed")
    world.reveal("key_evidence")
    world.move("key_evidence", "player", by="player")
    held = run_draft_line(state, case["line"], FakeModel(case["calls"]), repair_used=True)
    assert held.records[0].stop == "warning"
    assert not held.records[0].thread_events
    assert resolve_draft_warning(state, "continue").records[0].warning.choice == "continue"


def test_t08_and_t09_score_cleanly() -> None:
    for case_id in ("T08", "T09"):
        case = CASES[case_id]
        state = state_for()
        before = payload(state)
        fake = FakeModel(case["calls"])
        result = run_draft_line(state, case["line"], fake)
        score = score_line(
            case,
            records=result.records,
            published=result.published,
            calls=fake.log,
            package=state.package,
            snapshots={"line": before, "after": payload(state)},
        )
        assert score.failed == ()
        assert score.unscored == ()


def test_every_promise_opens_its_own_thread() -> None:
    state = state_for()
    case = CASES["T08"]
    first = run_draft_line(state, case["line"], FakeModel(case["calls"]), line_index=1)
    record = first.records[0].model_dump(mode="python")
    record["commitments"] = [
        {"kind": "promise", "by": "delivery driver", "to": "player", "about": ["player_truck"]},
        {"kind": "promise", "by": "delivery driver", "to": "player", "about": ["player_truck"]},
    ]
    record = first.records[0].model_validate(record)
    opened = [event for event in apply_thread_effects(state, record).thread_events if event.event == "opened"]
    assert len([event for event in opened if event.promiser]) == 3


def test_a_deadline_is_never_under_five_turns() -> None:
    state = state_for()
    case = CASES["T08"]
    result = run_draft_line(state, case["line"], FakeModel(case["calls"]), line_index=1)
    record = result.records[0].model_copy(update={"freytag_phase": "crisis"})
    promise = next(event for event in apply_thread_effects(state, record).thread_events if event.promiser)
    assert promise.deadline_turn - result.records[0].turn_after >= 5


def test_a_plain_thing_is_known_from_facts(tmp_path) -> None:
    state = state_for()
    run_draft_line(state, CASES["T02"]["line"], FakeModel(CASES["T02"]["calls"]), line_index=1)
    store = RuntimeStateSqliteStore(tmp_path / "thread-save.sqlite")
    store.save("thread-test", state)
    loaded = store.load("thread-test", state.package)
    reply = {
        "prose": sw("$player.first looks at the paper boat."),
        "attempt": {"about": ["paper boat"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
    result = run_draft_line(
        loaded,
        "Look at the paper boat.",
        FakeModel([{"kind": "draft", "piece": 1, "reply": reply}]),
        earlier=(),
        line_index=2,
    )
    assert any(event.event == "pursued_without_result" for event in result.records[0].thread_events)


def test_a_thread_opened_on_the_last_turn_is_dangling() -> None:
    state = state_for()
    result = run_draft_line(state, CASES["T08"]["line"], FakeModel(CASES["T08"]["calls"]), line_index=1)
    record = result.records[0].model_copy(update={"story_complete": True})
    assert any(event.event == "dangling" for event in apply_thread_effects(state, record).thread_events)


@pytest.mark.skip(reason="warning/go-back flow was removed")
def test_a_held_warning_saves_no_earlier_records() -> None:
    state = state_for()
    case = CASES["T19"]
    first = run_draft_line(state, CASES["T08"]["line"], FakeModel(CASES["T08"]["calls"]), line_index=1)
    for fact in (
        Fact(predicate="friend_warning_known", subject="story", value="true"),
        Fact(predicate="key_evidence_recovered", subject="story", value="true"),
        Fact(predicate="knowledge_narrated", subject="k_sl_1a_b_r0", value="true"),
        Fact(predicate="knowledge_narrated", subject="k_sl_1a_b_r2", value="true"),
    ):
        state.facts.assert_fact(fact)
    world = world_for(state.package, state.facts)
    world.set_status("friend_phone", "destroyed")
    world.reveal("key_evidence")
    world.move("key_evidence", "player", by="player")
    run_draft_line(state, case["line"], FakeModel(case["calls"]), earlier=first.records, repair_used=True)
    assert state.pending_draft is not None
    assert "earlier" not in state.pending_draft
    assert set(state.pending_draft) >= {"sent_closing_thread_ids", "record"}
