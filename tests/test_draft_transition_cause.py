from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_records import _timer_transition, committed_state_fields
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.state import RuntimeState, TurnRecord
from storygame.story_package.loader import load_story_package
from tests.story_words import sw
from tests.test_draft_nudge import _due_state, _reply

ROOT = Path(__file__).parents[1]
STORY_ROOT = ROOT / "data/stories/continuity-initiative"
IDLE_REPLY = {
    "prose": sw("$player.first waits and listens."),
    "attempt": {"about": [], "relocates": []},
    "clarify": [],
    "additions": [],
    "changes": [],
    "commitments": [],
    "discovery": None,
}


def _state(scene_id: str) -> RuntimeState:
    package = load_story_package(STORY_ROOT)
    return state_from_snapshot(package, load_entry_snapshot(STORY_ROOT, scene_id), STORY_ROOT)


def _idle_model() -> FakeModel:
    return FakeModel([{"kind": "draft", "piece": 1, "raw": json.dumps(IDLE_REPLY)}] * 20)


def _timer_fixture(**overrides):
    transition = SimpleNamespace(triggers=[SimpleNamespace(fact_id="exit")], id="transition")
    beat = SimpleNamespace(
        id="beat",
        scene_id="1A",
        at_turn=1,
        effects=[SimpleNamespace(fact_id="ready")],
    )
    bridge = SimpleNamespace(
        id="bridge",
        scene_id="1A",
        operations=[SimpleNamespace(fact_id="exit")],
        activation=SimpleNamespace(
            all_facts_true={"ready", "other"},
            any_of=set(),
            is_satisfied=lambda true_facts: "other" in true_facts,
        ),
    )
    data = {
        "before": SimpleNamespace(current_scene_id="1A", scene_entered_at_turn=0),
        "state": SimpleNamespace(
            turn_index=1,
            turn_records=[SimpleNamespace(transition_id="transition")],
            package=SimpleNamespace(
                pacing=SimpleNamespace(transitions=[transition], events=[beat]),
                storylet_routes=SimpleNamespace(bridge_events=[bridge], resolution_events=[]),
            ),
            fired_event_ids={"beat", "bridge"},
            facts=SimpleNamespace(asserted=[SimpleNamespace(predicate="ready", value=True)]),
        ),
        "last_turn": SimpleNamespace(transition_id="transition"),
    }
    for name, value in overrides.items():
        if name == "beat":
            data["state"].package.pacing.events = [value]
        elif name == "bridge":
            data["state"].package.storylet_routes.bridge_events = [value]
        elif name == "last_turn":
            data["last_turn"] = value
        else:
            setattr(data["state"], name, value)
    return data


@pytest.mark.parametrize(
    "overrides",
    (
        {
            "turn_index": 0,
            "beat": SimpleNamespace(id="beat", scene_id="1A", at_turn=0, effects=[SimpleNamespace(fact_id="ready")]),
        },
        {"turn_records": []},
        {"last_turn": SimpleNamespace(transition_id=None)},
        {"beat": SimpleNamespace(id="beat", scene_id="1A", at_turn=1, effects=[])},
        {"beat": SimpleNamespace(id="beat", scene_id="2A", at_turn=1, effects=[SimpleNamespace(fact_id="ready")])},
        {"beat": SimpleNamespace(id="beat", scene_id="1A", at_turn=2, effects=[SimpleNamespace(fact_id="ready")])},
        {"fired_event_ids": {"beat"}},
        {"fired_event_ids": {"bridge"}},
    ),
)
def test_timer_transition_rejects_inapplicable_pacing_data(overrides: dict) -> None:
    fixture = _timer_fixture(**overrides)

    assert _timer_transition(fixture["before"], fixture["state"], fixture["last_turn"]) is False


@pytest.mark.parametrize(
    "bridge",
    (
        SimpleNamespace(
            id="bridge",
            scene_id="2A",
            operations=[SimpleNamespace(fact_id="exit")],
            activation=SimpleNamespace(all_facts_true={"ready"}, any_of=set(), is_satisfied=lambda _: False),
        ),
        SimpleNamespace(
            id="bridge",
            scene_id="1A",
            operations=[],
            activation=SimpleNamespace(all_facts_true={"ready"}, any_of=set(), is_satisfied=lambda _: False),
        ),
        SimpleNamespace(
            id="bridge",
            scene_id="1A",
            operations=[SimpleNamespace(fact_id="other")],
            activation=SimpleNamespace(all_facts_true={"ready"}, any_of=set(), is_satisfied=lambda _: False),
        ),
        SimpleNamespace(
            id="bridge",
            scene_id="1A",
            operations=[SimpleNamespace(fact_id="exit")],
            activation=SimpleNamespace(all_facts_true={"other"}, any_of=set(), is_satisfied=lambda _: False),
        ),
    ),
)
def test_timer_transition_rejects_inapplicable_bridge_data(bridge) -> None:
    fixture = _timer_fixture(bridge=bridge)

    assert _timer_transition(fixture["before"], fixture["state"], fixture["last_turn"]) is False


def test_timer_transition_accepts_a_bridge_completed_by_the_beat() -> None:
    fixture = _timer_fixture()

    assert _timer_transition(fixture["before"], fixture["state"], fixture["last_turn"]) is True


def test_timer_transition_rejects_a_bridge_already_satisfied() -> None:
    bridge = SimpleNamespace(
        id="bridge",
        scene_id="1A",
        operations=[SimpleNamespace(fact_id="exit")],
        activation=SimpleNamespace(all_facts_true={"ready"}, any_of=set(), is_satisfied=lambda _: True),
    )
    fixture = _timer_fixture(bridge=bridge)

    assert _timer_transition(fixture["before"], fixture["state"], fixture["last_turn"]) is False


@pytest.mark.parametrize("scene_id", ("2A", "2B", "2C"))
def test_a_scene_move_caused_by_a_timed_beat_is_labelled_timer(scene_id: str) -> None:
    state = _state(scene_id)
    model = _idle_model()
    records = []

    for _ in range(20):
        result = run_draft_line(state, "Wait.", model)
        record = result.records[-1]
        records.append(record)
        if state.current_scene_id != scene_id:
            break

    assert state.current_scene_id != scene_id
    assert records[-1].transition_cause == "timer"
    assert all(record.transition_cause == "none" for record in records[:-1])


def test_a_scene_move_ended_by_a_deadline_event_is_labelled_timer() -> None:
    state = _state("1A")
    before = state.snapshot()
    state = state.model_copy(
        update={
            "current_scene_id": "1B",
            "turn_records": [TurnRecord(id="turn_1", deadline_event_ids=("resolution_1a_exit_fact",))],
        }
    )

    fields = committed_state_fields(before, state, SimpleNamespace(narration=""))

    assert fields["transition_cause"] == "timer"


def test_a_scene_move_the_player_earned_is_labelled_earned(tmp_path: Path) -> None:
    state = _due_state(tmp_path)
    result = run_draft_line(
        state,
        "Find the brass key.",
        FakeModel([{"kind": "draft", "piece": 1, "reply": _reply("Ada finds the brass key.")}]),
    )

    assert state.current_scene_id == "1B"
    assert result.records[-1].transition_cause == "earned"


def test_a_turn_that_does_not_move_the_scene_is_labelled_none() -> None:
    state = _state("1A")
    result = run_draft_line(state, "Wait.", FakeModel([{"kind": "draft", "piece": 1, "raw": json.dumps(IDLE_REPLY)}]))

    assert state.current_scene_id == "1A"
    assert result.records[-1].transition_cause == "none"


@pytest.mark.parametrize("scene_id", ("1A", "1B", "1C", "2A", "2B", "2C", "3A", "3B", "3C"))
def test_the_new_turn_never_labels_a_move_forced(scene_id: str) -> None:
    state = _state(scene_id)
    model = _idle_model()

    for _ in range(20):
        result = run_draft_line(state, "Wait.", model)
        assert all(record.transition_cause != "forced" for record in result.records)
        if state.current_scene_id != scene_id or state.story_complete:
            break
