from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.draft_names import bind_name
from storygame.runtime.draft_request import build_draft_payload
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]


def _state(root: Path, scene_id: str = "1A"):
    package = load_story_package(root)
    snapshot_path = root / "entry" / f"{scene_id}.json"
    if snapshot_path.exists():
        return state_from_snapshot(package, load_entry_snapshot(root, scene_id), root)
    return RuntimeState.bootstrap(package)


def _payload(root: Path, scene_id: str = "1A", command: str = "Inspect the room."):
    state = _state(root, scene_id)
    projection = KnowledgeProjector().project(state, "player", "")
    return state, build_draft_payload(state, command=command, projection=projection)


def test_request_has_the_approved_sections():
    state, payload = _payload(ROOT / "data" / "stories" / "continuity-initiative")

    assert list(payload)[:6] == ["instructions", "reply_format", "command", "scene", "outline", "PLACES"]
    assert len(payload["instructions"]) == 29
    assert payload["command"] == "Inspect the room."
    assert payload["scene"].keys() == {"protagonist", "place", "things", "people", "custody"}
    assert payload["outline"].keys() == {"goal"}
    assert payload["reply_format"]["fields"] == [
        "prose",
        "attempt",
        "clarify",
        "additions",
        "changes",
        "commitments",
        "discovery",
    ]
    assert payload["reply_format"]["prose"] == "The story text for this command."
    assert set(payload["reply_format"]["attempt"]) == {"about", "relocates"}
    assert json.loads(json.dumps(payload)) == payload
    assert state.current_scene_id == "1A"


def test_request_does_not_depend_on_the_command():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    first = _payload(root, command="Search the kitchen.")[1]
    second = _payload(root, command="Walk outside and sing.")[1]

    first["command"] = second["command"]
    assert first == second


def test_request_leaves_out_hidden_things_and_unshown_text():
    state, payload = _payload(ROOT / "data" / "stories" / "continuity-initiative")
    text = json.dumps(payload)
    world = world_for(state.package, state.facts)

    assert not any(item.id in text for item in state.package.world.items if world.is_hidden(item.id))
    assert all(delivery.fallback_text not in text for delivery in state.package.deliveries)
    assert all(delivery.cue_text not in text for delivery in state.package.deliveries if delivery.cue_text)
    assert all(
        candidate.earn_when not in text for candidate in state.package.knowledge.knowledge if candidate.earn_when
    )
    assert "knowledge" not in payload


def test_request_names_bind_back():
    for root in (
        ROOT / "data" / "stories" / "continuity-initiative",
        ROOT / "tests" / "fixtures" / "stories" / "lighthouse-keeper",
    ):
        package = load_story_package(root)
        for scene in package.scenes:
            state = _state(root, scene.metadata.scene_id)
            projection = KnowledgeProjector().project(state, "player", "")
            payload = build_draft_payload(state, command="Inspect the room.", projection=projection)
            names = [row["name"] for group in (payload["scene"]["things"], payload["scene"]["people"]) for row in group]
            places = payload["PLACES"]
            names.extend([places["here"]["name"], *(row["name"] for row in places["reachable"])])
            assert all(bind_name(state, name).status == "bound" for name in names)


def test_request_lists_seats_and_places():
    state, payload = _payload(ROOT / "data" / "stories" / "continuity-initiative")
    workstation_chair = next(row for row in payload["scene"]["things"] if row["name"] == "workstation chair")

    assert workstation_chair["seats"] == [{"taken_by": None}]
    assert payload["PLACES"]["here"]["name"] == world_for(state.package, state.facts).name(
        world_for(state.package, state.facts).area(state.package.world.protagonist_id)
    )
    assert isinstance(payload["PLACES"]["reachable"], list)
    assert isinstance(payload["PLACES"]["shut"], list)
    assert isinstance(payload["PLACES"]["WITH"], list)

    for row in payload["scene"]["things"] + payload["scene"]["people"]:
        assert "relation" not in row
        assert all(set(condition) == {"now", "can_be"} for condition in row.get("conditions", []))


def test_request_describes_carrying_and_nested_things_without_relations():
    _, payload = _payload(ROOT / "data" / "stories" / "continuity-initiative", "1B")

    memory_card = next(row for row in payload["scene"]["things"] if row["name"] == "Michelle's memory card")
    laptop = next(row for row in payload["scene"]["things"] if row["name"] == "Kristin's laptop")

    assert memory_card == {"name": "Michelle's memory card", "held_by": "Kristin Schweitzer"}
    assert laptop["place"] == "center console"
    assert "held_by" not in laptop
    assert all("relation" not in row for group in payload["scene"].values() if isinstance(group, list) for row in group)


def test_request_omits_pressure_when_only_punctuation_and_spacing_differ():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    state, payload = _payload(root)
    projection = KnowledgeProjector().project(state, "player", "")
    projection = projection.model_copy(update={"pressure": "  FIND evidence of Michelle's disappearance!!!  "})

    rebuilt = build_draft_payload(state, command="Inspect the room.", projection=projection)

    assert rebuilt["outline"] == payload["outline"]
