from __future__ import annotations

import copy
from pathlib import Path

from storygame.runtime.draft_repair import repair_payload
from storygame.runtime.draft_request import build_draft_payload, instruction_lines
from storygame.runtime.draft_wire import render_draft
from storygame.runtime.facts import Fact
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.world_model import world_for
from tests.story_words import sw
from tests.test_draft_request import _state

ROOT = Path(__file__).parents[1]
OWNED_LINE = "Say who owns a thing the first time you name it."
PLACED_LINE = "Keep each object where the scene puts it."
STORY = ROOT / "data" / "stories" / "continuity-initiative"


def _payload(root: Path, scene_id: str = "1A", command: str = "Inspect the room.") -> dict:
    state = _state(root, scene_id)
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    return build_draft_payload(state, command=command, projection=projection)


def test_owned_line_is_sent_once_after_placed_line():
    payload = _payload(STORY)
    lines = payload["instructions"]

    assert lines.count(OWNED_LINE) == 1
    assert lines.index(OWNED_LINE) == lines.index(PLACED_LINE) + 1


def test_owned_line_is_not_sent_for_unowned_or_protagonist_owned_things():
    lighthouse = ROOT / "tests" / "fixtures" / "stories" / "lighthouse-keeper"
    state = _state(lighthouse)
    world = world_for(state.package, state.facts)
    created = world.create(
        "Ada owned thing",
        parent=world.area(state.package.world.protagonist_id),
        kind="thing",
        owner=state.package.world.protagonist_id,
    )
    assert created.ok
    state.facts.assert_fact(Fact(predicate="invention_scene", subject=created.id, value=state.current_scene_id))
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    protagonist_payload = build_draft_payload(state, command="Inspect the room.", projection=projection)

    assert OWNED_LINE not in _payload(lighthouse)["instructions"]
    assert OWNED_LINE not in protagonist_payload["instructions"]


def test_owned_line_is_not_sent_when_owned_thing_is_left_out_of_narrowed_pool():
    import storygame.runtime.draft_request as draft_request

    state = _state(STORY)
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    payload = draft_request._build_draft_payload(
        state,
        command="Inspect the wooden chair.",
        projection=projection,
        excluded_ids={"friend_workstation", "friend_phone"},
    )

    assert all(row["name"] != "workstation" for row in payload["scene"]["things"])
    assert OWNED_LINE not in payload["instructions"]


def test_owned_line_survives_repair_request_when_owned_flag_is_set():
    instructions = instruction_lines(sw("$friend.first"), {"owned": True, "repair": True})
    repaired = repair_payload(
        {"instructions": instructions},
        previous_reply="{}",
        refusals=[{"step": 1, "code": "bad_json", "fields": [""]}],
    )

    assert repaired["instructions"].count(OWNED_LINE) == 1


def test_owned_line_continuity_initiative_first_scene_sets_flag(monkeypatch):
    import storygame.runtime.draft_request as draft_request

    captured_flags = {}
    original = draft_request.instruction_lines

    def capture_flags(protagonist, flags, answer=""):
        captured_flags.update(flags)
        return original(protagonist, flags, answer)

    monkeypatch.setattr(draft_request, "instruction_lines", capture_flags)
    payload = _payload(STORY)

    assert captured_flags["owned"] is True
    assert payload["instructions"].count(OWNED_LINE) == 1
    assert any(row["name"] == sw("$friend.first's phone") for row in payload["scene"]["things"])


def test_owned_line_does_not_change_rendered_things_rows():
    payload = _payload(STORY)
    without_owned = copy.deepcopy(payload)
    without_owned["instructions"].remove(OWNED_LINE)

    assert render_draft(payload)[1] == render_draft(without_owned)[1]
