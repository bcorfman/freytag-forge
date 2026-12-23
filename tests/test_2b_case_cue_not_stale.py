"""The 2B stock-taking cue is not read out after the case is already taken.

Full-run review (2B command 2): the cue said a call on the clerk's radio "would pull her away from the case" in the
same turn the player had already drawn the clerk away and lifted the case.
"""

from __future__ import annotations

from pathlib import Path

from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _cue_text(true_facts: tuple[str, ...]) -> str:
    state, engine = scene_engine(PACKAGE, "2B", true_facts=true_facts, turn_index=1)
    engine._activate_pacing()  # noqa: SLF001 - stage the real cue.
    texts = [segment.text for segment in engine.turn("Wait.").segments]
    return " ".join(texts)


def test_the_stock_taking_cue_is_read_while_the_case_is_still_chained() -> None:
    assert "would pull her away from the case" in _cue_text(())


def test_the_stock_taking_cue_is_skipped_once_the_case_is_taken() -> None:
    assert "would pull her away from the case" not in _cue_text(("case_taken",))
