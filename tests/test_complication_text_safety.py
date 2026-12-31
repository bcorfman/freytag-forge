"""Every pacing realization survives narration safety on its firing turn."""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
REALIZATIONS = tuple((event, realization) for event in PACKAGE.pacing.events for realization in event.realizations)
REALIZATION_IDS = tuple(
    f"{event.id}-{index}" for event in PACKAGE.pacing.events for index, _realization in enumerate(event.realizations)
)


@pytest.mark.parametrize(
    ("event", "realization"),
    REALIZATIONS,
    ids=REALIZATION_IDS,
)
def test_complication_text_is_accepted_on_event_firing_turn(event, realization) -> None:
    scene = next(item for item in PACKAGE.scenes if item.metadata.scene_id == event.scene_id)
    first_scene_id = PACKAGE.scenes[0].metadata.scene_id
    if event.scene_id == first_scene_id:
        state = RuntimeState.bootstrap(PACKAGE)
    else:
        state = RuntimeState(
            package=PACKAGE,
            current_scene_id=event.scene_id,
            phase=scene.metadata.freytag_phase,
        )

    for guard in (*event.when, *realization.when):
        state.facts.assert_fact(Fact(predicate=guard.fact_id, subject="story", value=str(guard.equals).lower()))
    if event.trailing:
        # A trailing event picks its text after the turn, so earlier entries must not also match.
        earlier_entries = event.realizations[: event.realizations.index(realization)]
        for earlier in earlier_entries:
            true_now = {fact.predicate for fact in state.facts.asserted if fact.value == "true"}
            if all((guard.fact_id in true_now) == guard.equals for guard in earlier.when):
                flipped = earlier.when[-1]
                state.facts.assert_fact(
                    Fact(predicate=flipped.fact_id, subject="story", value=str(not flipped.equals).lower())
                )
    if event.where is not None:
        assert world_for(PACKAGE, state.facts).move(PACKAGE.world.protagonist_id, event.where).ok
    event_index = PACKAGE.pacing.events.index(event)
    state.fired_event_ids.update(
        prior.id
        for prior_index, prior in enumerate(PACKAGE.pacing.events)
        if prior.scene_id == event.scene_id
        and (
            prior.at_turn < event.at_turn
            or (event.trailing and prior.at_turn == event.at_turn and prior_index < event_index)
        )
    )
    state.turn_index = state.scene_entered_at_turn + event.at_turn - 1

    if event.trailing:

        def provider(_input):
            return {"segments": [{"kind": "narration", "text": "The narrator describes the immediate action."}]}
    else:

        def provider(_input):
            return {"segments": [{"kind": "narration", "text": realization.text}]}

    engine = RuntimeEngine(state, provider)

    proposal = engine.turn("Wait and watch the room.")

    if event.trailing:
        assert state.last_turn_delivery.complication_text == realization.text
        if state.current_scene_id == event.scene_id:
            assert proposal.segments[0].text != realization.text
            assert sum(segment.text == realization.text for segment in proposal.segments) == 1
            assert proposal.segments[-1].text == realization.text
    else:
        assert proposal.segments[0].text == realization.text


@pytest.mark.parametrize(
    ("event", "realization"),
    tuple((event, realization) for event, realization in REALIZATIONS if realization.elsewhere is not None),
    ids=tuple(
        f"{event.id}-{index}-elsewhere"
        for event in PACKAGE.pacing.events
        for index, realization in enumerate(event.realizations)
        if realization.elsewhere is not None
    ),
)
def test_elsewhere_complication_text_is_accepted_on_event_firing_turn(event, realization) -> None:
    scene = next(item for item in PACKAGE.scenes if item.metadata.scene_id == event.scene_id)
    first_scene_id = PACKAGE.scenes[0].metadata.scene_id
    if event.scene_id == first_scene_id:
        state = RuntimeState.bootstrap(PACKAGE)
    else:
        state = RuntimeState(
            package=PACKAGE,
            current_scene_id=event.scene_id,
            phase=scene.metadata.freytag_phase,
        )

    assert event.where is not None
    assert world_for(PACKAGE, state.facts).move("player", "outside_house").ok
    for guard in (*event.when, *realization.when):
        state.facts.assert_fact(Fact(predicate=guard.fact_id, subject="story", value=str(guard.equals).lower()))
    state.fired_event_ids.update(
        prior.id
        for prior in PACKAGE.pacing.events
        if prior.scene_id == event.scene_id and prior.at_turn < event.at_turn
    )
    state.turn_index = state.scene_entered_at_turn + event.at_turn - 1

    engine = RuntimeEngine(
        state,
        lambda _input: {"segments": [{"kind": "narration", "text": "The narrator describes the immediate action."}]},
    )

    proposal = engine.turn("Wait and watch the room.")

    assert proposal.segments[0].text != realization.elsewhere
    assert sum(segment.text == realization.elsewhere for segment in proposal.segments) == 1
    assert proposal.segments[-1].text == realization.elsewhere
