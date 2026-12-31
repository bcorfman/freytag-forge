from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from storygame.runtime.draft_cues import cue_sent
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_pending import resolve_draft_warning
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_scorer import score_line
from storygame.runtime.draft_threads import sent_closing_thread_ids
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.persistence import RuntimeStateSqliteStore
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw, sw_data
from tests.test_draft_saved_log import _warning_state_and_result
from tests.test_draft_warning_cases import _state as warning_state

ROOT = Path(__file__).parents[1]
CASES = {case["id"]: case for case in sw_data(json.loads((ROOT / "tests/fixtures/draft_turn/cases.json").read_text()))}


def _state() -> RuntimeState:
    return RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))


def _reply(prose: str = sw("$player.first studies the back door."), **overrides) -> dict:
    value = {
        "prose": prose,
        "attempt": {"about": ["back door"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
    value.update(overrides)
    return value


@pytest.mark.skip(reason="warning/go-back flow was removed")
def test_a_go_back_record_carries_nothing_counted() -> None:
    state = _state()
    world = world_for(state.package, state.facts)
    world.set_status("friend_phone", "destroyed")
    world.reveal("key_evidence")
    world.move("key_evidence", "player", by="player")
    model = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": {
                    **_reply(),
                    "changes": [
                        {
                            "op": "damage",
                            "thing": sw("$friend.first's $key_evidence.noun"),
                            "value": "destroyed",
                            "by": sw("$player.first"),
                        }
                    ],
                },
            },
            {
                "kind": "review",
                "piece": 1,
                "reply": {"answers_command": "yes", "changes_match": "yes", "discovery_met": None, "conflicts": []},
            },
        ]
    )
    run_draft_line(state, sw("Destroy $friend.first's $key_evidence.noun."), model, repair_used=True)
    result = resolve_draft_warning(state, "go_back")
    record = result.records[0]
    assert record.progress is False
    assert record.progress_kind is None
    assert record.npc_move is False
    assert record.npc_move_actor is None
    assert record.pressure_event is False
    assert record.tentpole_fired is None
    assert record.deliveries == []
    assert record.discovery is None or record.discovery.granted is False


@pytest.mark.parametrize("reload", (False, True))
@pytest.mark.skip(reason="warning/go-back flow was removed")
def test_go_back_returns_the_fun_state(tmp_path, monkeypatch, reload: bool) -> None:
    from storygame.runtime import draft_cue_wiring

    choose_cue = draft_cue_wiring.choose_cue

    def hold_back_story_beats(records, **kwargs):
        kwargs.update(beat_now=False, beat_next=False, nudge_now=False)
        return choose_cue(records, **kwargs)

    monkeypatch.setattr(draft_cue_wiring, "choose_cue", hold_back_story_beats)

    state = warning_state("T20")
    lead = {
        "ref": "new_lead",
        "name": "a brass key",
        "kind": "thing",
        "parent": sw("$player.first"),
        "description": "A small brass key.",
        "role": "lead",
        "points_to": "back door",
        "under": False,
        "fixed": False,
    }
    turns = (
        ("Notice a brass key.", _reply(sw("$player.first notices a brass key."), additions=[lead])),
        (
            "Examine the brass key.",
            _reply(sw("$player.first examines the brass key."), attempt={"about": ["brass key"], "relocates": []}),
        ),
        (
            "Turn the brass key over.",
            _reply(sw("$player.first turns the brass key over."), attempt={"about": ["brass key"], "relocates": []}),
        ),
        ("Wait.", _reply(sw("$player.first waits."), attempt={"about": [], "relocates": []})),
        ("Wait again.", _reply(sw("$player.first waits again."), attempt={"about": [], "relocates": []})),
        ("Wait once more.", _reply(sw("$player.first waits once more."), attempt={"about": [], "relocates": []})),
    )
    for line, reply in turns:
        run_draft_line(state, line, FakeModel([{"kind": "draft", "piece": 1, "reply": reply}]), repair_used=True)

    checkpoint = deepcopy(state)
    warning_model = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": _reply(
                    sw("$player.first snaps the $key_evidence.noun in half."),
                    attempt={"about": [], "relocates": []},
                    changes=[
                        {
                            "op": "damage",
                            "thing": sw("$friend.first's $key_evidence.noun"),
                            "value": "destroyed",
                            "by": sw("$player.first"),
                        }
                    ],
                ),
            },
            {
                "kind": "review",
                "piece": 1,
                "reply": {"answers_command": "yes", "changes_match": "yes", "discovery_met": None, "conflicts": []},
            },
        ]
    )
    warning_result = run_draft_line(state, sw("Snap the $key_evidence.noun in half."), warning_model, repair_used=True)
    assert warning_result.records[-1].stop == "warning"

    store = RuntimeStateSqliteStore(tmp_path / f"restore-{reload}.sqlite")
    if reload:
        store.save("session", state)
        state = store.load("session", state.package)
    resolve_draft_warning(state, "go_back")
    if reload:
        store.save("session", state)
        state = store.load("session", state.package)

    def comparable_payload(value: RuntimeState) -> dict:
        payload = sw_data(json.loads(RuntimeStateSqliteStore._payload(value)))
        payload.pop("draft_log", None)
        for key in ("facts", "active_event_ids", "fired_event_ids"):
            if key == "facts":
                payload[key]["asserted"] = sorted(payload[key]["asserted"], key=json.dumps)
            else:
                payload[key] = sorted(payload[key])
        return payload

    assert comparable_payload(state) == comparable_payload(checkpoint)

    next_line = "Examine the back door."
    restored_model = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply()}])
    checkpoint_model = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply()}])
    restored_record = run_draft_line(state, next_line, restored_model).records[-1]
    checkpoint_record = run_draft_line(deepcopy(checkpoint), next_line, checkpoint_model).records[-1]

    assert [entry["payload"] for entry in restored_model.log] == [entry["payload"] for entry in checkpoint_model.log]
    assert (
        restored_record.quiet_count,
        restored_record.stall_count,
        restored_record.progress,
        restored_record.turn_before,
        restored_record.cues,
        restored_record.thread_events,
    ) == (
        checkpoint_record.quiet_count,
        checkpoint_record.stall_count,
        checkpoint_record.progress,
        checkpoint_record.turn_before,
        checkpoint_record.cues,
        checkpoint_record.thread_events,
    )


def test_a_lost_line_returns_the_fun_state() -> None:
    state = _state()
    before = state.model_dump(mode="json", exclude={"package"})
    model = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _reply()},
            {"kind": "error", "piece": 2, "error": "offline"},
        ]
    )
    result = run_draft_line(state, sw("Pick up $friend.first's phone and open the drawer."), model)
    assert result.records[-1].line_restored is True
    assert state.model_dump(mode="json", exclude={"package"}) == before


@pytest.mark.skip(reason="warning/go-back flow was removed")
def test_cue_sent_uses_continue_once_and_never_counts_restored() -> None:
    state, result = _warning_state_and_result()
    record = result.records[0]
    cue = PieceRecord.model_validate(
        {**record.model_dump(mode="python"), "cues": [{"kind": "closing", "thread_id": "t1", "entity_id": "back_door"}]}
    )
    assert cue_sent(cue, "closing") is False
    continued = cue.model_copy(
        update={"warning": cue.warning and cue.warning.model_copy(update={"choice": "continue"})}
    )
    assert cue_sent(continued, "closing") is True
    restored = continued.model_copy(update={"line_restored": True})
    assert cue_sent(restored, "closing") is False


@pytest.mark.skip(reason="warning/go-back flow was removed")
def test_a_cue_on_a_warned_piece_counts_only_after_continue() -> None:
    _state_before, result = _warning_state_and_result()
    record = result.records[0]
    cue = PieceRecord.model_validate(
        {**record.model_dump(mode="python"), "cues": [{"kind": "closing", "thread_id": "t1", "entity_id": "back_door"}]}
    )
    assert sent_closing_thread_ids([cue]) == []
    continued = cue.model_copy(update={"warning": cue.warning.model_copy(update={"choice": "continue"})})
    assert sent_closing_thread_ids([continued]) == ["t1"]


@pytest.mark.skip(reason="warning/go-back flow was removed")
def test_t20_scores_clean_after_save_load_and_go_back(tmp_path) -> None:
    case = CASES["T20"]
    case = {**case, "expect": {**case["expect"], "model_calls": 1}}
    state = warning_state("T20")
    before = RuntimeStateSqliteStore._payload(state)
    model = FakeModel(case["calls"])
    held = run_draft_line(state, case["line"], model, repair_used=True)
    store = RuntimeStateSqliteStore(tmp_path / "t20.sqlite")
    store.save("t20", state)
    pending = RuntimeStateSqliteStore._payload(state)
    loaded = store.load("t20", state.package)
    went_back = resolve_draft_warning(loaded, "go_back")
    score = score_line(
        case,
        records=held.records,
        published=held.published,
        calls=model.log,
        snapshots={
            "line": before,
            "piece:1": before,
            "pending": pending,
            "reloaded": pending,
            "after": RuntimeStateSqliteStore._payload(loaded),
        },
        package=state.package,
        went_back={"records": went_back.records, "published": went_back.published},
    )
    assert score.failed == ()
    assert score.unscored == ()
