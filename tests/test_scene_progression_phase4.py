"""Regression tests retained while the provider contract is narrowed in Phase 3."""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import ProposalValidationError
from storygame.story_package.loader import load_story_package

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _turn(text: str, selected: list[str] | None = None) -> dict[str, object]:
    # The runtime requires a selection to ground the segment that reveals it.
    segment: dict[str, object] = {"kind": "narration", "text": text}
    if selected:
        segment["grounding_ids"] = list(selected)
    return {"segments": [segment], "selected_knowledge_ids": selected or []}


def test_selected_reveal_derives_its_exact_package_route_and_effects() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.active_event_ids.add("SL-1A-B")
    engine = RuntimeEngine(
        state, lambda _: _turn("The damaged recording carries Josephine's warning.", ["k_sl_1a_b_r2"])
    )

    proposal = engine.turn("Search the desk drawer and play the damaged recording.")

    assert proposal.selected_knowledge_ids == ("k_sl_1a_b_r2",)
    assert [(event.event_id, event.realization_id) for event in proposal.events] == [("SL-1A-B", "SL-1A-B-R2")]
    assert state.facts.has("josephine_warning_known", "story", value="true")
    assert "SL-1A-B" in state.fired_event_ids
    assert engine.last_post_selection_projection is not None
    assert "k_sl_1a_b_r2" in {item.id for item in engine.last_post_selection_projection.committed_knowledge}


@pytest.mark.parametrize(
    "selected", [["k_sl_1c_b_r1"], ["k_sl_1a_b_r2", "k_sl_1a_b_r2"], ["k_sl_1a_b_r1", "k_sl_1a_b_r2"]]
)
def test_invalid_or_duplicate_selection_is_atomic(selected: list[str]) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    before = (state.facts.as_json(), set(state.fired_event_ids), tuple(state.turn_records))
    engine = RuntimeEngine(state, lambda _: _turn("The room yields no unearned revelation.", selected))

    with pytest.raises((ProposalValidationError, ValueError)):
        engine.turn("Inspect Josephine's phone.")

    assert (state.facts.as_json(), set(state.fired_event_ids), tuple(state.turn_records)) == before


def test_grounding_cannot_name_an_unselected_or_invented_source() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.active_event_ids.add("SL-1A-B")
    engine = RuntimeEngine(
        state,
        lambda _: {
            "segments": [{"kind": "narration", "text": "A recording clicks on.", "grounding_ids": ["SL-1A-B"]}],
            "selected_knowledge_ids": ["k_sl_1a_b_r2"],
        },
    )

    with pytest.raises(ProposalValidationError, match="grounding"):
        engine.turn("Recover the damaged recording.")
    assert not state.facts.has("josephine_warning_known", "story", value="true")


def test_a_reveal_the_narration_never_delivers_cannot_commit_or_move_the_scene() -> None:
    """A silent commit strands the player in the next scene with no reason to be there.

    Selecting Scene 1A's memory-card reveal while narrating only a scratch and a
    few loose screws used to commit `continuity_initiative_known`, fire the
    canonical bridge, and carry Claire to the park bench the player had never
    been told about. Nothing the player read explained the move.
    """

    state = RuntimeState.bootstrap(PACKAGE)
    state.active_event_ids.add("SL-1A-B")
    engine = RuntimeEngine(
        state,
        lambda _: {
            "segments": [
                {
                    "kind": "narration",
                    "text": "Josephine fears the emergency broadcasts.",
                    "grounding_ids": ["k_sl_1a_b_r1"],
                }
            ],
            "selected_knowledge_ids": ["k_sl_1a_b_r1"],
        },
    )

    with pytest.raises(ProposalValidationError, match="memory card"):
        engine.turn("Look under the workstation.", clock_seconds=120)

    assert not state.facts.has("continuity_initiative_known", "story", value="true")
    assert not state.facts.has("josephine_lead_actionable", "story", value="true")
    assert "SL-1A-B" not in state.fired_event_ids
    assert state.current_scene_id == "1A", "the story may not leave the house on a reveal the player never read"


def test_a_fully_conveyed_reveal_commits_and_opens_the_scene_exit() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.active_event_ids.add("SL-1A-B")
    engine = RuntimeEngine(
        state,
        lambda _: (
            {
                "segments": [
                    {
                        "kind": "narration",
                        "text": (
                            "Claire finds Josephine's hidden memory card and damaged recording; the card points to a "
                            "dead drop at a bench in the park."
                        ),
                        "grounding_ids": ["k_sl_1a_b_r1"],
                    }
                ],
                "selected_knowledge_ids": ["k_sl_1a_b_r1"],
            }
            if not state.fired_event_ids
            else _turn("The house holds its breath while Claire decides what to do next.")
        ),
    )

    engine.turn("Look under the workstation.", clock_seconds=120)

    assert state.facts.has("continuity_initiative_known", "story", value="true")
    assert state.facts.has("josephine_lead_actionable", "story", value="true")
    assert "SL-1A-B" in state.fired_event_ids
    assert state.current_scene_id == "1A"

    engine.turn("Take the lead and leave the house.")

    assert state.current_scene_id == "1B"


def test_an_ungrounded_fully_conveyed_reveal_derives_its_grounding_and_commits() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.active_event_ids.add("SL-1A-B")
    engine = RuntimeEngine(
        state,
        lambda _: {
            "segments": [
                {
                    "kind": "narration",
                    "text": (
                        "Claire finds Josephine's memory card and damaged recording; the card points to a dead drop "
                        "at a bench in the park."
                    ),
                }
            ],
            "selected_knowledge_ids": ["k_sl_1a_b_r1"],
        },
    )

    proposal = engine.turn("Look under the workstation.", clock_seconds=120)

    assert proposal.selected_knowledge_ids == ("k_sl_1a_b_r1",)
    assert proposal.segments[0].grounding_ids == ("k_sl_1a_b_r1",)
    assert state.facts.has("continuity_initiative_known", "story", value="true")


def test_an_ungrounded_partially_told_reveal_is_still_rejected() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.active_event_ids.add("SL-1A-B")
    engine = RuntimeEngine(
        state,
        lambda _: {
            "segments": [{"kind": "narration", "text": "Claire finds Josephine's memory card."}],
            "selected_knowledge_ids": ["k_sl_1a_b_r1"],
        },
    )

    with pytest.raises(ProposalValidationError, match="grounded"):
        engine.turn("Look under the workstation.", clock_seconds=120)

    assert not state.facts.has("continuity_initiative_known", "story", value="true")


def test_declared_pressure_event_advances_without_provider_timing_or_prose_parsing() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    engine = RuntimeEngine(state, lambda _: _turn("Dust shifts beneath the door."))

    engine.turn("Wait.")  # deliberate non-event: advance the declared pressure clock
    engine.turn("Continue waiting.")  # deliberate non-event: provide the second timed turn

    assert state.facts.has("patrol_return_pressure", "story", value="true")
    assert "pressure_1a" in state.fired_event_ids
    assert state.facts.has("story_elapsed_seconds", "story", value="120")


def test_untrusted_provider_operations_and_transitions_fail_closed() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    before = (state.facts.as_json(), set(state.fired_event_ids), tuple(state.turn_records))
    engine = RuntimeEngine(
        state,
        lambda _: {
            "segments": [{"kind": "narration", "text": "An invented shortcut appears."}],
            "operations": [{"operation": "assert", "fact": {"predicate": "facility_proof", "subject": "story"}}],
        },
    )

    with pytest.raises(ValueError):
        engine.turn("Inspect the facility.")
    assert (state.facts.as_json(), set(state.fired_event_ids), tuple(state.turn_records)) == before


def test_internal_game_break_path_keeps_the_resolved_candidate_pending_until_proceed(monkeypatch) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    engine = RuntimeEngine(state, lambda _: _turn("The choice would strand a future dependency."))
    monkeypatch.setattr(engine.validator, "validate", lambda *_: ("daniel",))

    proposal = engine.turn("Make the risky attempt.")

    assert proposal.game_break is not None
    assert state.has_pending_break
    engine.resolve_break("proceed")
    assert not state.has_pending_break
