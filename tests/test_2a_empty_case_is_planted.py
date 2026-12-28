"""$theorist.first's empty case is shown in 2A, so the 2C swap is not a surprise.

Full-run review: in 2C the "matching case on his shoulder strap" appeared from nowhere. 2A now says he carries an empty
steel case he swears is the right model, and the case is a real placed thing there.
"""

from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_names import bind_name
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def test_the_2a_entry_mentions_the_empty_case_he_carries() -> None:
    source = Path("data/stories/continuity-initiative/source/scenes/2A.yaml").read_text()
    assert "an empty steel case on his shoulder strap that he swears is the right model" in source


def test_the_empty_case_is_a_placed_thing_in_2a() -> None:
    state, _engine = scene_engine(PACKAGE, "2A", true_facts=(), turn_index=0)
    assert world_for(state.package, state.facts).parent("decoy_case") == "theorist"
    binding = bind_name(state, "empty case")
    assert binding.status == "bound"
    assert binding.entity_id == "decoy_case"
