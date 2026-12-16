from pathlib import Path

from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import apply_scene_placements, world_for
from storygame.story_package.loader import load_story_package

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def test_the_pressure_gauge_is_in_scene_2a() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    assert apply_scene_placements(PACKAGE, state.facts, "2A") == ()
    gauge = next(item for item in PACKAGE.world.items if item.id == "pressure_gauge")
    world = world_for(PACKAGE, state.facts)

    assert gauge.name == "pressure gauge"
    assert gauge.description == "A dial on the return line of the cooling manifold."
    assert gauge.fixed is True
    assert world.parent("pressure_gauge") == "facility_perimeter"
