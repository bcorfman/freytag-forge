from __future__ import annotations

from pathlib import Path

from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.story_package import load_story_package

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def test_the_flood_waits_until_the_fifteenth_turn() -> None:
    state = RuntimeState(package=PACKAGE, current_scene_id="3C", phase="resolution")
    state._assert_scene_entry_fact("3C")
    for fact_id in ("broadcast_started", "theorist_confession_available", "detention_locations_secured"):
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    engine = RuntimeEngine(
        state,
        lambda _player_input: {"segments": [{"kind": "narration", "text": "The broadcast continues."}]},
    )

    for _ in range(14):
        engine.turn("Inspect the broadcast chamber.")

    assert Fact(predicate="evacuation_complete", subject="story", value="true") not in state.facts.asserted

    engine.turn("Inspect the broadcast chamber.")

    assert Fact(predicate="evacuation_complete", subject="story", value="true") in state.facts.asserted
