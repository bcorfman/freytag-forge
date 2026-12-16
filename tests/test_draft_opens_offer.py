from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_request import additions_format, build_draft_payload
from storygame.runtime.draft_wire import render_draft
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from tests.test_draft_opens import _state as state_with_lockable_drawer

ROOT = Path(__file__).parents[1]
STORY_ROOT = ROOT / "data" / "stories" / "continuity-initiative"


def _payload(state: RuntimeState, command: str) -> dict:
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    return build_draft_payload(state, command=command, projection=projection)


def _real_first_scene_state() -> RuntimeState:
    package = load_story_package(STORY_ROOT)
    snapshot = load_entry_snapshot(STORY_ROOT, "1A")
    return state_from_snapshot(package, snapshot, STORY_ROOT)


def test_opens_offer_additions_format_describes_the_optional_field():
    additions = additions_format(people=True, opportunities=False, locks=True)

    assert additions["optional"][-1] == "opens"
    assert additions["opens"] == "For a key or similar thing: the name of the locked thing here that it opens."


def test_opens_offer_is_listed_for_a_lockable_thing_in_scope(tmp_path):
    payload = _payload(state_with_lockable_drawer(tmp_path), "Inspect the drawer.")

    assert "opens" in payload["reply_format"]["additions"]["optional"]
    assert payload["reply_format"]["additions"]["opens"].startswith("For a key or similar thing:")


def test_opens_offer_rendered_request_accepts_and_shows_the_field(tmp_path):
    payload = _payload(state_with_lockable_drawer(tmp_path), "Inspect the drawer.")

    system, _user = render_draft(payload)

    assert "- opens: For a key or similar thing: the name of the locked thing here that it opens." in system


def test_opens_offer_keeps_the_additions_format_unchanged_without_locks():
    additions = additions_format(people=True, opportunities=False)
    expected = {
        "max": 4,
        "required": ["ref", "name", "kind", "parent", "description"],
        "optional": ["under", "fixed", "role", "points_to", "made_from"],
        "ref": "new1, new2 and so on.",
        "name": "A name nothing here has yet.",
        "kind": ["thing", "container", "supporter", "character", "group"],
        "parent": "The name or ref of the place it is in, or of who or what holds it.",
        "description": "What a person would notice about it. At most 300 characters.",
        "under": "true only when it goes under its parent.",
        "fixed": "true only when it is too heavy or awkward to move or carry.",
        "role": "scenery, unless it leads somewhere (lead) or blocks the way (obstacle).",
        "points_to": (
            "For a lead: goal, or the name or ref of what it leads to. For an obstacle: "
            "the name or ref of what gets past it."
        ),
        "made_from": (
            "Only for a thing the player's action makes from things already here, such as a paper boat folded "
            "from a page; list the names of those things, which the command must name."
        ),
        "person": (
            'Required for a character only: an object with two fields, "part" (who they are here) and '
            '"motivation" (what they want). '
            "At most 200 characters each."
        ),
    }

    assert additions == expected


def test_opens_offer_omits_a_lockable_thing_outside_the_narrowed_pool(tmp_path):
    payload = _payload(state_with_lockable_drawer(tmp_path), "Inspect the back door.")

    assert "opens" not in payload["reply_format"]["additions"]


def test_opens_offer_is_absent_from_the_real_continuity_first_scene_request():
    payload = _payload(_real_first_scene_state(), "Inspect the room.")

    assert "opens" not in payload["reply_format"]["additions"]
