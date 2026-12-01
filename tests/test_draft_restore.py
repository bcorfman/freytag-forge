from __future__ import annotations

import json
from pathlib import Path

from factory.draft_fake_model import FakeModel
from factory.draft_scorer import score_line
from storygame.runtime.draft_cues import cue_sent
from storygame.runtime.draft_pending import resolve_draft_warning
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_threads import sent_closing_thread_ids
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.persistence import RuntimeStateSqliteStore
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.test_draft_saved_log import _warning_state_and_result
from tests.test_draft_warning_cases import _state as warning_state

ROOT = Path(__file__).parents[1]
CASES = {case["id"]: case for case in json.loads((ROOT / "tests/fixtures/draft_turn/cases.json").read_text())}


def _state() -> RuntimeState:
    return RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))


def _reply(prose: str = "Kristin studies the back door.") -> dict:
    return {
        "prose": prose,
        "attempt": {"about": ["back door"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }


def test_a_go_back_record_carries_nothing_counted() -> None:
    state = _state()
    world = world_for(state.package, state.facts)
    world.set_status("michelle_phone", "destroyed")
    world.reveal("memory_card")
    world.move("memory_card", "kristin", by="kristin")
    model = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": {
                    **_reply(),
                    "changes": [
                        {"op": "status", "thing": "Michelle's memory card", "value": "destroyed", "by": "Kristin"}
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
    run_draft_line(state, "Destroy Michelle's memory card.", model, repair_used=True)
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


def test_go_back_returns_the_fun_state() -> None:
    state, _held = _warning_state_and_result()
    assert state.pending_draft is not None
    checkpoint = state.pending_draft["before"]
    resolve_draft_warning(state, "go_back")
    restored = state.model_dump(mode="json", exclude={"package", "pending_draft", "draft_log"})
    assert restored["facts"]["asserted"] == checkpoint["facts"]["asserted"]
    assert restored["active_event_ids"] == checkpoint["active_event_ids"]
    assert restored["fired_event_ids"] == checkpoint["fired_event_ids"]


def test_a_lost_line_returns_the_fun_state() -> None:
    state = _state()
    before = state.model_dump(mode="json", exclude={"package"})
    model = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _reply()},
            {"kind": "error", "piece": 2, "error": "offline"},
        ]
    )
    result = run_draft_line(state, "Pick up Michelle's phone and open the drawer.", model)
    assert result.records[-1].line_restored is True
    assert state.model_dump(mode="json", exclude={"package"}) == before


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


def test_a_cue_on_a_warned_piece_counts_only_after_continue() -> None:
    _state_before, result = _warning_state_and_result()
    record = result.records[0]
    cue = PieceRecord.model_validate(
        {**record.model_dump(mode="python"), "cues": [{"kind": "closing", "thread_id": "t1", "entity_id": "back_door"}]}
    )
    assert sent_closing_thread_ids([cue]) == []
    continued = cue.model_copy(update={"warning": cue.warning.model_copy(update={"choice": "continue"})})
    assert sent_closing_thread_ids([continued]) == ["t1"]


def test_t20_scores_clean_after_save_load_and_go_back(tmp_path) -> None:
    case = CASES["T20"]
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
