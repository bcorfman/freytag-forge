from pathlib import Path

import storygame.runtime.draft_request as draft_request
from storygame.runtime.draft_repair import repair_payload
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]
PLACED_LINE = "Keep each object where the scene puts it."


def _state(root: Path, scene_id: str = "1A") -> RuntimeState:
    package = load_story_package(root)
    snapshot_path = root / "entry" / f"{scene_id}.json"
    if snapshot_path.exists():
        return state_from_snapshot(package, load_entry_snapshot(root, scene_id), root)
    return RuntimeState.bootstrap(package)


def _payload(root: Path, scene_id: str = "1A", command: str = "Inspect the room.") -> dict:
    state = _state(root, scene_id)
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    return draft_request.build_draft_payload(state, command=command, projection=projection)


def test_placed_line_is_sent_once_after_hold_and_seat_lines():
    payload = _payload(ROOT / "data" / "stories" / "continuity-initiative")
    lines = payload["instructions"]

    assert lines.count(PLACED_LINE) == 1
    placed_index = lines.index(PLACED_LINE)
    assert placed_index < lines.index("Write in the present tense.")
    for preceding in (
        "When a person ends up holding a thing, report a place change of the thing to that person.",
        "When a person ends up on a seat or in a vehicle, report a place change to it.",
    ):
        if preceding in lines:
            assert placed_index > lines.index(preceding)


def test_placed_line_is_not_sent_without_placed_scene_rows():
    payload = _payload(ROOT / "tests" / "fixtures" / "stories" / "lighthouse-keeper")

    assert all("placed" not in row for row in payload["scene"]["things"])
    assert PLACED_LINE not in payload["instructions"]


def test_placed_line_is_not_sent_when_narrowed_request_excludes_placed_things():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    state = _state(root)
    assert world_for(state.package, state.facts).move("player", "back_hall", by="player").ok
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    world = world_for(state.package, state.facts)
    placed_ids = {
        entry.entity_id
        for entry in world.scene_view(state.package.world.protagonist_id)
        if world.place_text(entry.entity_id)
    }

    payload = draft_request._build_draft_payload(
        state,
        command="Inspect the back door.",
        projection=projection,
        excluded_ids=placed_ids,
    )

    assert payload["scene"]["things"]
    assert all("placed" not in row for row in payload["scene"]["things"])
    assert PLACED_LINE not in payload["instructions"]


def test_placed_line_survives_repair_request_when_repair_flag_is_set():
    instructions = draft_request.instruction_lines(
        "Josephine",
        {"placed": True, "repair": True},
    )
    repaired = repair_payload(
        {"instructions": instructions},
        previous_reply="{}",
        refusals=[{"step": 1, "code": "bad_json", "fields": [""]}],
    )

    assert repaired["repair"]
    assert repaired["instructions"].count(PLACED_LINE) == 1


def test_placed_line_continuity_initiative_first_scene_sets_flag(monkeypatch):
    captured_flags = {}
    original = draft_request.instruction_lines

    def capture_flags(protagonist, flags, answer=""):
        captured_flags.update(flags)
        return original(protagonist, flags, answer)

    monkeypatch.setattr(draft_request, "instruction_lines", capture_flags)
    payload = _payload(ROOT / "data" / "stories" / "continuity-initiative")

    assert captured_flags["placed"] is True
    assert payload["instructions"].count(PLACED_LINE) == 1
