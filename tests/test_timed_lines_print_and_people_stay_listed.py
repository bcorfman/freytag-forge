"""Authored timed lines are verbatim, and nobody is hidden from the model by their \
own name.\n\nRun 3: the model's request never carries a timed line's text, and t\
he draft path publishes a timed line only when it is\nverbatim, so ten non-verba\
tim lines (the 3C surge warnings, the 3A deadline, 1B pursuit and others) never \
printed in the\nlive game. Separately, a person whose own name was a leak term (\
the officer, $theorist.first) was left out of the model's list\nof people, so it\
 invented one.\n\
"""

from __future__ import annotations

from pathlib import Path

from storygame.runtime.knowledge import entity_is_protected
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from storygame.story_source.yamlio import load_document
from tests.scene_harness import scene_engine

ROOT = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(ROOT)
SCENE_IDS = ("1A", "1B", "1C", "2A", "2B", "2C", "3A", "3B", "3C")


def test_every_authored_timed_line_with_text_is_verbatim() -> None:
    loose = []
    for scene_id in SCENE_IDS:
        document = load_document(ROOT / "source" / "scenes" / f"{scene_id}.yaml")
        for beat in document.get("beats") or []:
            for index, entry in enumerate(beat.get("say") or []):
                if entry.get("text") and entry.get("verbatim") is not True:
                    loose.append(f"{scene_id}:{beat['id']}[{index}]")
    assert loose == []


def test_nobody_who_exists_in_a_scene_is_hidden_by_their_own_name() -> None:
    hidden = []
    for position, scene_id in enumerate(SCENE_IDS):
        state, _engine = scene_engine(PACKAGE, scene_id, turn_index=1)
        for earlier in SCENE_IDS[:position]:
            state._assert_scene_entry_fact(earlier)
        world = world_for(PACKAGE, state.facts)
        for entity in (*PACKAGE.world.npcs, *getattr(PACKAGE.world, "groups", ())):
            if not world.exists(entity.id) or world.area(entity.id) is None or world.is_hidden(entity.id):
                continue
            if entity_is_protected(state, entity.id):
                hidden.append(f"{scene_id}:{entity.id}")
    assert hidden == []
