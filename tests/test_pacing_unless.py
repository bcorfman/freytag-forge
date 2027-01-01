from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from storygame.story_source.diagnostics import SourceError
from tests.story_source.helpers import compiled_story_copy, load_compiled_copy, patch_source

ROOT = Path(__file__).parents[1]
PACKAGE = load_story_package(ROOT / "data/stories/continuity-initiative")


def _run_event(*, unless: tuple[str, ...], handed_over: bool) -> RuntimeState:
    source_event = next(event for event in PACKAGE.pacing.events if event.id == "patrol_returns_1a")
    event = source_event.model_copy(update={"at_turn": 1, "unless": unless})
    pacing = PACKAGE.pacing.model_copy(update={"events": (event,)})
    package = PACKAGE.model_copy(update={"pacing": pacing})
    state = RuntimeState.bootstrap(package)
    if handed_over:
        state.facts.assert_fact(Fact(predicate="card_handed_over", subject="story", value="true"))
    state.turn_index = 1
    RuntimeEngine(
        state, lambda _input: {"segments": [{"kind": "narration", "text": "Search the kitchen."}]}
    )._activate_pacing(realize_complications=True)
    return state


def test_unless_skips_event_text_and_effects_when_fact_is_true() -> None:
    state = _run_event(unless=("card_handed_over",), handed_over=True)

    assert not any(fact.predicate == "patrol_return_pressure" for fact in state.facts.asserted)
    assert state.last_turn_delivery.complication_text is None
    assert "patrol_returns_1a" not in state.fired_event_ids


def test_unless_false_fires_at_the_same_turn_as_the_unconditional_event() -> None:
    skipped_guard = _run_event(unless=("card_handed_over",), handed_over=False)
    unconditional = _run_event(unless=(), handed_over=False)

    assert skipped_guard.turn_index == unconditional.turn_index
    assert skipped_guard.fired_event_ids == unconditional.fired_event_ids
    assert skipped_guard.last_turn_delivery.complication_text == unconditional.last_turn_delivery.complication_text
    assert any(fact.predicate == "patrol_return_pressure" for fact in skipped_guard.facts.asserted)


def test_loader_rejects_unknown_pacing_unless_fact(tmp_path: Path) -> None:
    package_root = compiled_story_copy(tmp_path)
    patch_source(
        package_root / "source",
        "scenes/1A.yaml",
        "beats[patrol_returns_1a].unless",
        ["not_a_story_fact"],
    )

    with pytest.raises(SourceError, match="not_a_story_fact.*not declared"):
        load_compiled_copy(package_root)
