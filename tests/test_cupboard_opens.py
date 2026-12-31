from __future__ import annotations

from pathlib import Path

from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]
PACKAGE = load_story_package(ROOT / "data/stories/continuity-initiative")


def test_the_kitchen_cupboard_starts_closed_and_opens() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    world = world_for(state.package, state.facts)
    cupboard = next(e for e in world.entity_ids() if world.name(e) == "kitchen cupboard")
    assert world.open_state(cupboard) == "closed"
