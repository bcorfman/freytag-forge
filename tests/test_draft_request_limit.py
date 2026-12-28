from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime import draft_request, draft_types
from storygame.runtime.draft_request import _trim_candidates, build_draft_payload
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.world_model import world_for
from tests.story_words import sw
from tests.test_draft_request import _state

ROOT = Path(__file__).parents[1]
STORY_ROOT = ROOT / "data" / "stories" / "continuity-initiative"


def _payload(state, command: str = "Inspect the room.") -> dict:
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    return build_draft_payload(state, command=command, projection=projection)


def _invented_things(state, count: int, *, with_serial: bool = True) -> list[tuple[str, int]]:
    world = world_for(state.package, state.facts)
    parent = world.area(state.package.world.protagonist_id)
    created: list[tuple[str, int]] = []
    for index in range(count):
        name = f"invented thing {index:02d}"
        result = world.create(name, parent=parent, kind="thing")
        assert result.ok
        assert world.set_description(
            result.id,
            f"An invented object number {index:02d} with a long harmless description " + "x" * 120,
        ).ok
        state.facts.assert_fact(Fact(predicate="invention_scene", subject=result.id, value=state.current_scene_id))
        if with_serial:
            state.facts.assert_fact(Fact(predicate="invention_serial", subject=result.id, value=str(index + 1)))
        created.append((result.id, index + 1))
    return created


def test_forty_invented_things_are_trimmed_oldest_first_and_stay_in_world():
    assert draft_request.REQUEST_LIMIT_BYTES == 12 * 1024
    state = _state(STORY_ROOT, "1A")
    created = _invented_things(state, 40)
    baseline_payload = _payload(_state(STORY_ROOT, "1A"))
    authored = {row["name"] for row in baseline_payload["scene"]["things"]}

    payload = _payload(state)
    assert len(json.dumps(payload)) <= 12 * 1024
    visible_names = {row["name"] for row in payload["scene"]["things"]}
    assert authored <= visible_names

    world = world_for(state.package, state.facts)
    serial_by_id = dict(created)
    kept_serials = {serial_by_id[entity_id] for entity_id, _serial in created if world.name(entity_id) in visible_names}
    assert kept_serials == set(range(min(kept_serials), 41))
    assert len(kept_serials) < len(created)

    assert all(world.exists(entity_id) for entity_id, _serial in created)


def test_small_crowd_is_untouched_and_build_is_deterministic():
    state = _state(STORY_ROOT, "1A")
    created = _invented_things(state, 2)

    first = _payload(state)
    second = _payload(state)

    assert first == second
    visible_names = {row["name"] for row in first["scene"]["things"]}
    assert {world_for(state.package, state.facts).name(entity_id) for entity_id, _ in created} <= visible_names
    assert len(json.dumps(first)) <= 12 * 1024


def test_command_named_and_held_invented_things_are_never_trimmed():
    state = _state(STORY_ROOT, "1A")
    created = _invented_things(state, 40)
    world = world_for(state.package, state.facts)
    protagonist = state.package.world.protagonist_id
    held = world.create("held invented thing", parent=protagonist, kind="thing")
    assert held.ok
    assert world.set_description(held.id, "A held invented object.").ok
    state.facts.assert_fact(Fact(predicate="invention_scene", subject=held.id, value=state.current_scene_id))
    state.facts.assert_fact(Fact(predicate="invention_serial", subject=held.id, value="0"))

    oldest_name = world.name(created[0][0])
    payload = _payload(state, f"Inspect {oldest_name}.")
    visible_names = {row["name"] for row in payload["scene"]["things"]}

    assert oldest_name in visible_names
    assert "held invented thing" in visible_names


def test_narrow_on_does_not_protect_a_thing_named_only_in_the_full_command():
    state = _state(STORY_ROOT, "1A")
    created = _invented_things(state, 2)
    world = world_for(state.package, state.facts)
    named_only_in_command = world.name(created[0][0])
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")

    candidates = _trim_candidates(
        state,
        f"{named_only_in_command}. Inspect the room.",
        projection,
        narrow_on="Inspect the room.",
    )

    assert created[0][0] in candidates


def test_old_save_without_invention_serial_still_builds():
    state = _state(STORY_ROOT, "1A")
    _invented_things(state, 40, with_serial=False)

    payload = _payload(state)

    assert len(json.dumps(payload)) <= 12 * 1024


def test_too_large_payload_is_a_piece_failure_without_model_or_state_change(monkeypatch):
    state = _state(STORY_ROOT, "1A")
    before = _payload(state)
    monkeypatch.setattr(draft_request, "REQUEST_LIMIT_BYTES", 1, raising=False)
    calls = []

    def model(_request):
        calls.append(True)
        raise AssertionError("the model must not be called")

    result = run_draft_line(state, "Inspect the room.", model)
    record = result.records[0]

    assert calls == []
    assert record.stop == "piece_failure"
    assert record.turn_before == record.turn_after == 0
    assert record.refusals[0].code == "request_too_large"
    monkeypatch.setattr(draft_request, "REQUEST_LIMIT_BYTES", 12 * 1024)
    assert _payload(state) == before


def test_request_too_large_is_raised_after_all_invented_things_are_dropped(monkeypatch):
    state = _state(STORY_ROOT, "1A")
    _invented_things(state, 40)
    monkeypatch.setattr(draft_request, "REQUEST_LIMIT_BYTES", 1, raising=False)
    error_type = getattr(draft_types, "DraftRequestTooLarge", AssertionError)

    with pytest.raises(error_type):
        _payload(state)


def test_piece_request_is_trimmed_before_model_call():
    state = _state(STORY_ROOT, "1A")
    _invented_things(state, 40)
    replies = {
        "prose": sw("$friend.first inspects the room."),
        "attempt": {"about": [], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
    calls = []

    def model(request):
        calls.append(request)
        return json.dumps(replies)

    result = run_draft_line(state, "Inspect the room.", model, repair_used=True)

    assert len(calls) == 1
    assert result.records
    assert len(json.dumps(calls[0].payload)) <= draft_request.REQUEST_LIMIT_BYTES
