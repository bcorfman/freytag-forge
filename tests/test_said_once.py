from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact, FactStore
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import beat_passage
from storygame.story_package.loader import load_story_package
from storygame.story_package.models import FactPredicate, PacingEvent, PacingRealization
from storygame.story_source.diagnostics import SourceError
from tests.story_source.helpers import compiled_story_copy, load_compiled_copy, patch_source

ROOT = Path(__file__).parents[1]
PACKAGE = load_story_package(ROOT / "data/stories/continuity-initiative")


def _facts_for(when: tuple[FactPredicate, ...]) -> FactStore:
    facts = FactStore()
    for predicate in when:
        facts.assert_fact(
            Fact(
                predicate=predicate.fact_id,
                subject="story",
                value=str(predicate.equals).lower() if predicate.equals is not None else "true",
            )
        )
    return facts


def test_each_told_by_passage_is_silent_after_its_fact_is_true() -> None:
    passages = [
        (event, passage) for event in PACKAGE.pacing.events for passage in event.realizations if passage.told_by
    ]

    assert passages
    for event, passage in passages:
        facts = _facts_for(passage.when)
        assert beat_passage(event, facts) is passage
        for fact_id in passage.told_by:
            facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
        assert beat_passage(event, facts) is None


@pytest.mark.parametrize("already_told", [False, True])
def test_told_by_suppresses_text_but_event_effects_always_apply(already_told: bool) -> None:
    event = PacingEvent(
        id="said_once_effect",
        scene_id="1A",
        at_turn=1,
        effects=(FactPredicate(fact_id="said_once_effect_applied", equals=True),),
        realizations=(PacingRealization(text="A new pressure arrives.", told_by=("prior_pressure",)),),
    )
    package = PACKAGE.model_copy(update={"pacing": PACKAGE.pacing.model_copy(update={"events": (event,)})})
    state = RuntimeState.bootstrap(package)
    if already_told:
        state.facts.assert_fact(Fact(predicate="prior_pressure", subject="story", value="true"))

    RuntimeEngine(state, lambda _input: {"segments": [{"kind": "narration", "text": "Keep moving."}]}).turn(
        "Keep moving."
    )

    assert Fact(predicate="said_once_effect_applied", subject="story", value="true") in state.facts.asserted
    assert (state.last_turn_delivery.complication_text is None) is already_told


def test_a_passage_when_can_read_its_own_beat_effect() -> None:
    event = PacingEvent(
        id="own_effect_when",
        scene_id="1A",
        at_turn=1,
        effects=(FactPredicate(fact_id="own_effect", equals=True),),
        realizations=(
            PacingRealization(
                when=(FactPredicate(fact_id="own_effect", equals=True),),
                text="The effect is visible.",
            ),
        ),
    )
    package = PACKAGE.model_copy(update={"pacing": PACKAGE.pacing.model_copy(update={"events": (event,)})})
    state = RuntimeState.bootstrap(package)

    RuntimeEngine(state, lambda _input: {"segments": [{"kind": "narration", "text": "Keep moving."}]}).turn(
        "Keep moving."
    )

    assert state.last_turn_delivery.complication_text == "The effect is visible."


def test_loader_rejects_unknown_told_by_fact(tmp_path: Path) -> None:
    package_root = compiled_story_copy(tmp_path)
    patch_source(
        package_root / "source",
        "scenes/1A.yaml",
        "beats[friend_tea_noticed_1a].say[0].told_by",
        ["not_a_story_fact"],
    )

    with pytest.raises(SourceError, match="unknown told_by fact"):
        load_compiled_copy(package_root)
