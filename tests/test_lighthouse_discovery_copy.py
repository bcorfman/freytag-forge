from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_request import build_draft_payload, offered_opportunities
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]
ORIGINAL = ROOT / "tests/fixtures/stories/lighthouse-keeper"
COPY = ROOT / "tests/fixtures/stories/lighthouse-keeper-discovery"


def _state(story_path: Path) -> RuntimeState:
    package = load_story_package(story_path)
    state = RuntimeState.bootstrap(package)
    state.active_event_ids.add("SL-1A-A")
    return state


def _projection(state: RuntimeState):
    return KnowledgeProjector().project(state, PLAYER_AUDIENCE, "Search the bench.")


def test_copy_offers_find_key_and_draft_opportunity():
    state = _state(COPY)
    projection = _projection(state)

    assert offered_opportunities(projection) == {"o1": "k_find_key"}
    payload = build_draft_payload(state, command="Search the bench.", projection=projection)
    assert len(payload["opportunities"]) == 1
    assert "bench" in payload["opportunities"][0]["earn_when"].casefold()


def test_original_without_earn_when_offers_nothing():
    state = _state(ORIGINAL)
    projection = _projection(state)

    assert offered_opportunities(projection) == {}
    payload = build_draft_payload(state, command="Search the bench.", projection=projection)
    assert "opportunities" not in payload


def test_copy_bootstrap_has_the_l0_lighthouse_layout():
    state = _state(COPY)
    world = world_for(state.package, state.facts)
    visible_ids = set(world.visible_area_contents("parlour"))

    assert world.area("ada") == "cottage"
    assert {"sea_chest", "keeper_bench"} <= visible_ids
    assert world.area("sea_chest") == "parlour"
    assert world.area("keeper_bench") == "parlour"
    assert world.chain("parlour") == ("cottage",)
    assert world.parent("sea_chest") == "parlour"
    assert world.parent("keeper_bench") == "parlour"
    assert world.is_hidden("brass_key")
    assert world.name("logbook") == "Tom's logbook"
    assert world.parent("logbook") == "keeper_bench"
    assert world.place_text("logbook") == "on the bench"


def test_copy_differs_from_original_only_by_earn_when_and_nudge_lines():
    original_files = sorted(path.relative_to(ORIGINAL) for path in ORIGINAL.rglob("*") if path.is_file())
    copy_files = sorted(path.relative_to(COPY) for path in COPY.rglob("*") if path.is_file())
    assert copy_files == original_files

    for relative_path in original_files:
        original_bytes = (ORIGINAL / relative_path).read_bytes()
        copy_bytes = (COPY / relative_path).read_bytes()
        if relative_path not in {Path("knowledge.yaml"), Path("handoffs.yaml")}:
            assert copy_bytes == original_bytes

    original_lines = (ORIGINAL / "knowledge.yaml").read_text().splitlines(keepends=True)
    copy_lines = (COPY / "knowledge.yaml").read_text().splitlines(keepends=True)
    added_line = "  earn_when: searches Tom's bench or the space under it\n"
    assert added_line not in original_lines
    assert copy_lines.count(added_line) == 1
    delivery_index = original_lines.index("  delivery_text: Ada finds the brass key.\n")
    assert copy_lines == original_lines[: delivery_index + 1] + [added_line] + original_lines[delivery_index + 1 :]

    original_handoff_lines = (ORIGINAL / "handoffs.yaml").read_text().splitlines(keepends=True)
    copy_handoff_lines = (COPY / "handoffs.yaml").read_text().splitlines(keepends=True)
    nudge_line = "  nudge_text: Tom's bench looks like it deserves a closer search.\n"
    assert nudge_line not in original_handoff_lines
    assert copy_handoff_lines.count(nudge_line) == 1
    fallback_index = original_handoff_lines.index("  fallback_text: Ada finds the brass key and keeps it safe.\n")
    assert copy_handoff_lines == (
        original_handoff_lines[: fallback_index + 1] + [nudge_line] + original_handoff_lines[fallback_index + 1 :]
    )
