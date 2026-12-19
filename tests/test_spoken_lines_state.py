from __future__ import annotations

from pathlib import Path

from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.contracts import GameBreakWarning, NarrationSegment, ResolvedTurnProposal
from storygame.runtime.facts import Fact
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.narration_safety import NarrationSafetyValidator
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
KNOWLEDGE_ID = "k_sl_3a_a_r1"
BRANDON_LINE = "Dr. McGehee's been organizing everyone with secret announcements over the stolen radios."
MICHELLE_LINE = "I've been organizing everyone with secret announcements over our stolen radios."
QUIET_3A = (
    "Kristin walks over to the gate-status panel on the detention level. She examines the panel to see the current "
    "status of the gates. The panel displays the security lockdown status, showing which gates are currently sealed "
    "and which ones are still accessible."
)


def _state_3a_with_sayable_line() -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = "3A"
    state.phase = next(scene.metadata.freytag_phase for scene in PACKAGE.scenes if scene.metadata.scene_id == "3A")
    state._assert_scene_entry_fact("3A")
    for predicate in ("friend_reached", "uprising_prepared"):
        state.facts.assert_fact(Fact(predicate=predicate, subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject=KNOWLEDGE_ID, value="true"))
    assert world_for(PACKAGE, state.facts).move("senior_official", "kitchen").ok
    return state


def _proposal(text: str, *, game_break: GameBreakWarning | None = None) -> ResolvedTurnProposal:
    return ResolvedTurnProposal(
        segments=(NarrationSegment(kind="narration", text=text),),
        game_break=game_break,
    )


def _offered_lines(state: RuntimeState) -> dict[str, str]:
    provider = CloudflareTurnProvider(worker_url="", token="", state=state)
    contexts = provider._speaker_contexts("Look at the captives.")
    return {
        speaker_id: item.get("spoken", item["statement"])
        for speaker_id, context in contexts.items()
        for item in context["sayable_knowledge"]
        if item["id"] == KNOWLEDGE_ID
    }


def test_committed_narration_hides_one_information_item_from_every_speaker_variant() -> None:
    state = _state_3a_with_sayable_line()

    assert _offered_lines(state) == {
        "friend": MICHELLE_LINE,
        "theorist": BRANDON_LINE,
        "senior_official": BRANDON_LINE,
    }

    state.apply_proposal(_proposal(BRANDON_LINE))

    assert _offered_lines(state) == {}
    assert state.facts.matching("line_spoken", KNOWLEDGE_ID) == (
        Fact(predicate="line_spoken", subject=KNOWLEDGE_ID, value="true"),
    )


def test_unrelated_narration_leaves_every_speaker_line_offered() -> None:
    state = _state_3a_with_sayable_line()
    before = _offered_lines(state)

    state.apply_proposal(_proposal(QUIET_3A))

    assert _offered_lines(state) == before
    assert state.facts.matching("line_spoken", KNOWLEDGE_ID) == ()


def test_rolled_back_turn_leaves_every_speaker_line_offered() -> None:
    state = _state_3a_with_sayable_line()
    before = _offered_lines(state)

    state.apply_proposal(
        _proposal(
            BRANDON_LINE,
            game_break=GameBreakWarning(
                warning_id="spoken_line_test_break",
                reason="test rollback",
                snapshot_id="spoken_line_test_snapshot",
            ),
        )
    )

    assert _offered_lines(state) == before
    assert state.facts.matching("line_spoken", KNOWLEDGE_ID) == ()


def test_spoken_line_remains_valid_grounding_for_brandon_dialogue() -> None:
    state = _state_3a_with_sayable_line()
    state.apply_proposal(_proposal(BRANDON_LINE))
    proposal = ResolvedTurnProposal(
        segments=(
            NarrationSegment(
                kind="dialogue",
                speaker_id="theorist",
                text=BRANDON_LINE,
                grounding_ids=(KNOWLEDGE_ID,),
            ),
        )
    )

    context = NarrationSafetyValidator().validate(
        state,
        state,
        proposal,
        KnowledgeProjector(),
        "Ask Brandon what happened.",
    )

    assert KNOWLEDGE_ID in {item.id for item in context.committed_knowledge}


def test_repeating_the_same_spoken_line_keeps_one_fact() -> None:
    state = _state_3a_with_sayable_line()
    proposal = _proposal(BRANDON_LINE)

    state.apply_proposal(proposal)
    state.apply_proposal(proposal)

    assert state.facts.matching("line_spoken", KNOWLEDGE_ID) == (
        Fact(predicate="line_spoken", subject=KNOWLEDGE_ID, value="true"),
    )
