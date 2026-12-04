from pathlib import Path

from bench.core import advance_state_to_scene
from storygame.runtime.facts import Fact
from storygame.runtime.reference_resolution import clarification_text, resolve_references, resolved_reference_names
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import _compile_knowledge_indexes, load_story_package
from storygame.story_package.models import ItemPlacement
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
CARD_WORD = sw("$key_evidence.noun").split()[-1]


def _state(package=PACKAGE, scene_id: str = "1A", *, recovered: bool = False) -> RuntimeState:
    state = RuntimeState.bootstrap(package)
    advance_state_to_scene(package, state, scene_id)
    if recovered:
        state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    return state


def _card_collision_package():
    transit_card = next(item for item in PACKAGE.world.items if item.id == "route_clue")
    key_evidence = next(item for item in PACKAGE.world.items if item.id == "key_evidence")
    world = PACKAGE.world.model_copy(
        update={
            "items": tuple(
                transit_card.model_copy(update={"name": f"transit {CARD_WORD}"})
                if item.id == transit_card.id
                else key_evidence.model_copy(update={"name": sw("$friend.first's $key_evidence.noun")})
                if item.id == key_evidence.id
                else item
                for item in PACKAGE.world.items
            )
        }
    )
    scenes = tuple(
        scene.model_copy(
            update={
                "metadata": scene.metadata.model_copy(
                    update={
                        "item_ids": (*scene.metadata.item_ids, "route_clue"),
                        "item_placements": {
                            **scene.metadata.item_placements,
                            "route_clue": ItemPlacement(parent="player"),
                        },
                    }
                )
            }
        )
        if scene.metadata.scene_id == "1A"
        else scene
        for scene in PACKAGE.scenes
    )
    return PACKAGE.model_copy(
        update={
            "world": world,
            "scenes": scenes,
            "knowledge_indexes": _compile_knowledge_indexes(PACKAGE.knowledge, world),
        }
    )


def test_protected_card_is_not_a_reference_before_discovery() -> None:
    state = _state()

    for command in (f"Search the {CARD_WORD}.", f"Take the {CARD_WORD}."):
        result = resolve_references(state, command)
        assert result.outcome == "passthrough"
        assert result.question is None
        assert result.resolutions == ()
        assert resolved_reference_names(state, command) == ()


def test_discovered_card_resolves_to_its_full_name() -> None:
    state = _state(recovered=True)

    command = f"Read the {sw('$key_evidence.noun').split()[-1]}."
    result = resolve_references(state, command)

    assert result.outcome == "resolved"
    assert result.command == command
    alias = sw("$key_evidence.noun").split()[-1]
    assert result.resolutions == ((alias, "key_evidence"),)
    assert resolved_reference_names(state, command) == (sw("$friend.first's $key_evidence.noun"),)


def test_two_unprotected_cards_ask_and_answer_with_a_spliced_name() -> None:
    state = _state(_card_collision_package(), recovered=True)
    command = f"Use the {CARD_WORD}."

    question = resolve_references(state, command)
    answer = resolve_references(state, "transit", clarifies=command)

    assert question.outcome == "asked"
    assert question.question is not None
    assert clarification_text(question.question) == (
        f"Do you mean {sw("$friend.first's $key_evidence.noun")} or the transit {CARD_WORD}?"
    )
    assert answer.outcome == "answered"
    assert answer.command == f"Use the transit {CARD_WORD}."
    assert answer.resolutions == ((CARD_WORD, "route_clue"),)


def test_protected_memory_card_does_not_make_transit_card_ambiguous() -> None:
    state = _state(_card_collision_package())

    result = resolve_references(state, f"Use the {CARD_WORD}.")

    assert result.outcome == "resolved"
    assert result.question is None
    assert result.command == f"Use the {CARD_WORD}."
    assert result.resolutions == ((CARD_WORD, "route_clue"),)


def test_earning_memory_card_makes_the_same_collision_ambiguous() -> None:
    state = _state(_card_collision_package())
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))

    result = resolve_references(state, f"Use the {CARD_WORD}.")

    assert result.outcome == "asked"
    assert result.question is not None
    assert result.question.options == (
        ("key_evidence", sw("$friend.first's $key_evidence.noun")),
        ("route_clue", f"transit {CARD_WORD}"),
    )


def test_characterization_held_transit_card_bare_and_article_are_guarded() -> None:
    """Synthetic state: narration refuses both forms.

    Reference resolution still resolves the bare noun to the transit item.
    """
    import pytest

    from storygame.runtime.contracts import NarrationSegment, ResolvedTurnProposal
    from storygame.runtime.knowledge import KnowledgeGuards, KnowledgeProjector
    from storygame.runtime.narration_safety import NarrationSafetyValidator
    from storygame.runtime.validation import ProposalValidationError
    from storygame.runtime.world_model import world_for

    state = _state(_card_collision_package())
    assert world_for(state.package, state.facts).parent("route_clue") == "player"
    indexes = state.package.knowledge_indexes
    from storygame.story_package.loader import guarded_narration_terms

    assert "card" not in guarded_narration_terms(indexes)
    assert "card" in indexes.disclosure_guards
    assert "key_evidence_word_guard" in indexes.disclosure_guards["card"]
    assert "k_sl_1a_b_r0" in indexes.leak_term_to_knowledge["the card"]
    assert KnowledgeGuards(state).unearned(indexes.leak_term_to_knowledge["the card"])
    validator = NarrationSafetyValidator()
    with pytest.raises(ProposalValidationError, match="guarded term 'card'") as rejected:
        validator.validate(
            state,
            state,
            ResolvedTurnProposal(segments=(NarrationSegment(kind="narration", text="card"),)),
            KnowledgeProjector(),
            f"Use the transit {CARD_WORD}.",
        )
    assert rejected.value.code == "disclosure_guard_leak"
    with pytest.raises(ProposalValidationError, match="unavailable knowledge 'the card'") as rejected:
        validator.validate(
            state,
            state,
            ResolvedTurnProposal(segments=(NarrationSegment(kind="narration", text="the card"),)),
            KnowledgeProjector(),
            f"Use the transit {CARD_WORD}.",
        )
    assert rejected.value.code == "narration_known_term_leak"
