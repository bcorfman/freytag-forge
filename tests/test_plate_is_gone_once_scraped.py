"""Once $theorist.first scrapes his name off the brass plate, the plate no longer sits glinting on the case.

Full-run review: after the scrape, 2B, 3A and 3C narration kept describing "the brass plate on the lid", because the
plate stayed placed on the case for the rest of the story.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.world_model import apply_world_effects, world_for
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


@pytest.mark.parametrize("scene", ["2B"])
def test_a_scraped_plate_is_not_on_the_case(scene: str) -> None:
    state, _engine = scene_engine(PACKAGE, scene, true_facts=("theorist_name_erased",), turn_index=2)
    assert apply_world_effects(state.package, state.facts) == ()
    world = world_for(state.package, state.facts)
    assert world.parent("case_plate") != "evidence_case"


@pytest.mark.parametrize("scene", ["2B"])
def test_a_plate_left_alone_stays_on_the_case(scene: str) -> None:
    state, _engine = scene_engine(PACKAGE, scene, true_facts=("theorist_name_kept",), turn_index=2)
    assert apply_world_effects(state.package, state.facts) == ()
    world = world_for(state.package, state.facts)
    assert world.parent("case_plate") == "evidence_case"
