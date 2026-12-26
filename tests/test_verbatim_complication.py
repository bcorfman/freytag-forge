"""Verbatim pacing realizations are delivered as authored narration."""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from storygame.story_package.models import FactPredicate, PacingEvent, PacingRealization
from storygame.story_source.diagnostics import SourceError
from tests.story_source.helpers import compiled_story_copy, load_compiled_copy, patch_source

PACKAGE_ROOT = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(PACKAGE_ROOT)


def _state(scene_id: str = "3C", turn_index: int = 3, package=PACKAGE) -> RuntimeState:
    scene = next(item for item in package.scenes if item.metadata.scene_id == scene_id)
    return RuntimeState(
        package=package, current_scene_id=scene_id, phase=scene.metadata.freytag_phase, turn_index=turn_index
    )


def _quiet(state: RuntimeState) -> RuntimeState:
    """Spend the earlier 3C story beats so the water line is the only timed line due on turn 4."""
    for fact_id in ("truth_no_longer_containable", "executive_captured"):
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    state.fired_event_ids.add("evacuation_window_3c")
    return state


def test_verbatim_text_is_appended_and_committed_when_provider_ignores_it() -> None:
    state = _quiet(_state())
    state.facts.assert_fact(Fact(predicate="evidence_gap_development_record", subject="story", value="true"))
    engine = RuntimeEngine(state, lambda _input: {"segments": [{"kind": "narration", "text": "Keep moving."}]})
    realization = next(
        realization
        for event in PACKAGE.pacing.events
        if event.id == "collapse_3c"
        for realization in event.realizations
        if realization.verbatim
    )

    proposal = engine.turn("Keep moving toward the stairs.")

    assert proposal.segments[-1].text == realization.text
    assert proposal.segments[-1].kind == "narration"
    assert state.last_turn_delivery.complication_verbatim is True
    assert sum(segment.text == realization.text for segment in proposal.segments) == 1


def test_verbatim_complication_is_not_prompted_but_non_verbatim_is() -> None:
    state = _state()
    provider = CloudflareTurnProvider(worker_url="", token="", state=state)
    state.last_turn_delivery = state.last_turn_delivery.model_copy(
        update={"complication_text": "Authored pressure.", "complication_verbatim": True}
    )
    assert not any("This happens now" in rule for rule in provider._turn_rules())

    state.last_turn_delivery = state.last_turn_delivery.model_copy(update={"complication_verbatim": False})
    assert any("This happens now" in rule for rule in provider._turn_rules())


def test_verbatim_defaults_false_and_loader_rejects_non_boolean(tmp_path: Path) -> None:
    assert PacingRealization(text="A pressure.").verbatim is False
    with pytest.raises(ValueError):
        PacingRealization(text="A pressure.", verbatim="true")  # type: ignore[arg-type]

    package_copy = compiled_story_copy(tmp_path)
    patch_source(package_copy / "source", "scenes/3C.yaml", "beats[collapse_3c].say[0].verbatim", "true")
    with pytest.raises(SourceError, match=r"key 'verbatim' must be a boolean"):
        load_compiled_copy(package_copy)


def test_continuity_gap_realizations_and_defaults_are_all_verbatim() -> None:
    expected = {
        "collapse_3c": {"evidence_gap_development_record"},
        "routes_collapse_3c": {"evidence_gap_marked_site_list"},
    }
    for event_id, gap_ids in expected.items():
        event = next(event for event in PACKAGE.pacing.events if event.id == event_id)
        assert [realization.verbatim for realization in event.realizations] == [True] * (len(gap_ids) + 1)
        assert {realization.when[0].fact_id for realization in event.realizations if realization.when} == gap_ids


def test_collision_preserves_both_lines_in_schedule_order() -> None:
    competing = PacingEvent(
        id="competing_3c_complication",
        scene_id="3C",
        at_turn=4,
        effects=(FactPredicate(fact_id="competing_3c_pressure", equals=True),),
        realizations=(PacingRealization(text="The competing complication takes the foreground."),),
    )
    package = PACKAGE.model_copy(
        update={"pacing": PACKAGE.pacing.model_copy(update={"events": (competing, *PACKAGE.pacing.events)})}
    )
    state = _quiet(_state(package=package))
    state.facts.assert_fact(Fact(predicate="evidence_gap_development_record", subject="story", value="true"))
    engine = RuntimeEngine(state, lambda _input: {"segments": [{"kind": "narration", "text": "Keep moving."}]})

    competing_proposal = engine.turn("Keep moving toward the stairs.")

    collapse = next(event for event in package.pacing.events if event.id == "collapse_3c")
    assert state.last_turn_delivery.complication_text == competing.realizations[0].text
    assert state.last_turn_delivery.complication_verbatim is False
    assert competing.realizations[0].text not in " ".join(segment.text for segment in competing_proposal.segments)
    assert collapse.realizations[0].text not in " ".join(segment.text for segment in competing_proposal.segments)
    collapse_proposal = engine.turn("Keep moving toward the stairs.")
    assert collapse.realizations[0].text in " ".join(segment.text for segment in collapse_proposal.segments)
    assert "collapse_3c" in state.fired_event_ids
