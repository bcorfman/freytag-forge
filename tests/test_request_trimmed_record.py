from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime import draft_request
from storygame.runtime.draft_history import record_to_log, records_from_log
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.world_model import world_for
from tests.story_words import sw
from tests.test_draft_record import base
from tests.test_draft_request import _state
from tests.test_draft_request_limit import _invented_things

ROOT = Path(__file__).parents[1]
STORY_ROOT = ROOT / "data" / "stories" / "continuity-initiative"


def _reply() -> dict:
    return {
        "prose": sw("$friend.first inspects the room."),
        "attempt": {"about": [], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }


def _contains_key(value: object, key: str) -> bool:
    if isinstance(value, dict):
        return key in value or any(_contains_key(item, key) for item in value.values())
    if isinstance(value, list):
        return any(_contains_key(item, key) for item in value)
    return False


def test_plain_1a_line_records_no_request_trim() -> None:
    state = _state(STORY_ROOT, "1A")

    result = run_draft_line(state, "Inspect the room.", lambda _request: json.dumps(_reply()), repair_used=True)

    assert result.records[-1].request_trimmed == 0


def test_crowded_request_records_exact_trim_and_keeps_count_out_of_payload() -> None:
    state = _state(STORY_ROOT, "1A")
    created = _invented_things(state, 40)
    calls = []

    def model(request):
        calls.append(request)
        return json.dumps(_reply())

    result = run_draft_line(state, "Inspect the room.", model, repair_used=True)
    world = world_for(state.package, state.facts)
    invented_names = {world.name(entity_id) for entity_id, _serial in created}
    visible_names = {row["name"] for row in calls[0].payload["scene"]["things"]}

    assert result.records[-1].request_trimmed == len(invented_names - visible_names)
    assert result.records[-1].request_trimmed > 0
    assert not _contains_key(calls[0].payload, "request_trimmed")


def test_old_saved_record_without_request_trim_loads_as_zero() -> None:
    saved = record_to_log(PieceRecord(**base()))
    saved.pop("request_trimmed")

    restored = records_from_log([saved])[0]

    assert restored.request_trimmed == 0


def test_request_trimmed_round_trips_in_saved_record() -> None:
    record = PieceRecord(**base(request_trimmed=7))

    saved = record_to_log(record)
    restored = records_from_log([saved])[0]

    assert saved["request_trimmed"] == 7
    assert restored == record


def test_too_large_request_records_trim_count_without_changing_state(monkeypatch) -> None:
    state = _state(STORY_ROOT, "1A")
    before = state.model_dump(mode="json", exclude={"package", "draft_log"})
    monkeypatch.setattr(draft_request, "REQUEST_LIMIT_BYTES", 1)
    calls = []

    def model(_request):
        calls.append(True)
        raise AssertionError("the model must not be called")

    result = run_draft_line(state, "Inspect the room.", model)

    assert calls == []
    assert result.records[-1].request_trimmed >= 0
    assert state.model_dump(mode="json", exclude={"package", "draft_log"}) == before
