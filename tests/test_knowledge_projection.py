"""Phase 2 shadow E2E contract for progressive Scene 1A knowledge."""

from __future__ import annotations

from pathlib import Path

import pytest

from bench.core import advance_state_to_scene
from storygame.runtime.contracts import FactOperation, NarrationSegment, ResolvedTurnProposal, StoryEventProposal
from storygame.runtime.engine import SCENE_ENTRY_REQUEST, RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.item_facts import ItemFactsProvider
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.persistence import RuntimeStateSqliteStore
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import ProposalValidationError
from storygame.runtime.world_model import apply_scene_placements, apply_world_effects, world_for
from storygame.story_package.loader import load_story_package
from storygame.story_package.models import Audience, KnowledgeDefinition
from storygame.story_source.lookup import story_text
from tests._legacy_package import legacy_package
from tests.story_words import sw
from tests.test_richer_3a import (
    ARRIVED,
    NEW_A_R1_STATEMENT,
    NEW_A_R2_STATEMENT,
    OLD_A_R1_STATEMENT,
    OLD_A_R2_STATEMENT,
    _engine,
)

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _ids(items: object) -> set[str]:
    return {item.id for item in items}  # type: ignore[union-attr]


def _scene_1b_state(package=PACKAGE) -> RuntimeState:
    state = RuntimeState.bootstrap(package)
    state.current_scene_id = "1B"
    state.phase = next(scene.metadata.freytag_phase for scene in package.scenes if scene.metadata.scene_id == "1B")
    state._assert_scene_entry_fact("1B")
    return state


def _scene_state(scene_id: str) -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = scene_id
    state.phase = next(scene.metadata.freytag_phase for scene in PACKAGE.scenes if scene.metadata.scene_id == scene_id)
    state._assert_scene_entry_fact(scene_id)
    apply_scene_placements(PACKAGE, state.facts, scene_id)
    return state


def _assert_story_fact(state: RuntimeState, fact_id: str) -> None:
    state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))


def test_3a_reunited_statements_project_together_and_shrink_the_scene_prompt() -> None:
    state, _engine_instance = _engine(true_facts=ARRIVED)
    for knowledge_id in ("k_sl_3a_a_r1", "k_sl_3a_a_r2"):
        state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject=knowledge_id, value="true"))
    provider = ItemFactsProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=state,
        item_facts={},
        mode="single_call",
        seed_from_package=True,
        held_by=True,
    )
    provider.prepare_turn("Look around.")
    prompt = provider.assemble_turn_prompt("Look around.")
    scene = provider._section_user_prompt(prompt["context"]).split("SCENE:\n", 1)[1].split("\n\n", 1)[0]

    assert NEW_A_R1_STATEMENT in scene
    assert NEW_A_R2_STATEMENT in scene
    assert OLD_A_R1_STATEMENT not in scene
    assert OLD_A_R2_STATEMENT not in scene
    old_scene = scene.replace(NEW_A_R1_STATEMENT, OLD_A_R1_STATEMENT).replace(NEW_A_R2_STATEMENT, OLD_A_R2_STATEMENT)
    assert len(scene) < len(old_scene)

    lines = (
        provider._section_user_prompt(prompt["context"]).split("CONSTRAINTS:\n", 1)[1].split("\n\n", 1)[0].splitlines()
    )
    authored_lines = [
        line
        for line in lines
        if "may say this aloud:" in line
        and any(
            text in line
            for text in (
                sw("I've been organizing everyone with secret announcements over our $secret_channel.plural."),
                "Freeing this block doesn't mean much unless we expose the other sites too.",
                sw(
                    "Dr. $friend.last's been organizing everyone with secret announcements over the $secret_channel.plural."  # noqa: E501
                ),
                sw("Dr. $friend.last says freeing this block means little unless we expose the other sites."),
            )
        )
    ]
    assert len(authored_lines) == 4
    assert all(NEW_A_R1_STATEMENT not in line and NEW_A_R2_STATEMENT not in line for line in authored_lines)


def test_josephines_route_terms_no_longer_collide_with_ordinary_phone_talk() -> None:
    term_to_knowledge = PACKAGE.knowledge_indexes.term_to_knowledge

    assert (
        not {
            "josephine's message",
            "her message",
            "message from josephine",
            "josephine's note",
        }
        & term_to_knowledge.keys()
    )
    assert set(term_to_knowledge.get("josephine's encrypted message", ())) == set()
    assert set(term_to_knowledge.get("her encrypted message", ())) == set()
    assert set(term_to_knowledge.get("encrypted message from josephine", ())) == set()
    assert set(term_to_knowledge.get("josephine's encrypted note", ())) == set()
    assert set(term_to_knowledge.get("coded message", ())) == set()

    leak_term_to_knowledge = PACKAGE.knowledge_indexes.leak_term_to_knowledge
    assert set(leak_term_to_knowledge.get("josephine's encrypted message", ())) == set()
    assert set(leak_term_to_knowledge.get("encrypted message from josephine", ())) == set()
    assert set(leak_term_to_knowledge.get("coded message", ())) == set()
    assert set(leak_term_to_knowledge.get("rescue efforts", ())) == set()
    assert set(leak_term_to_knowledge.get("security officer", ())) == set()
    assert set(term_to_knowledge.get("rescue efforts", ())) == {"k_resolution_player_rescue"}
    assert set(term_to_knowledge.get("security officer", ())) == set()


@pytest.mark.parametrize(
    ("audience", "kind", "player_visible", "expected"),
    [
        ("player", "public", True, True),
        ("friend", "characters", False, True),
        ("player", "characters", False, False),
        ("player", "world_only", False, False),
    ],
)
def test_audience_visibility_matrix(audience: str, kind: str, player_visible: bool, expected: bool) -> None:
    scoped_audience = Audience(
        kind=kind,
        character_ids=("friend",) if kind == "characters" else (),
        player_visible=player_visible,
    )
    item = PACKAGE.knowledge.knowledge[0].model_copy(update={"audience": scoped_audience})

    assert KnowledgeProjector._visible_to(item, audience) is expected


def test_public_scene_entry_is_not_sayable_by_an_npc() -> None:
    projection = KnowledgeProjector().project(_scene_1b_state(), "theorist", "Search the park.")

    assert "k_scene_1b_entry" not in _ids(projection.sayable_knowledge)


def test_public_scene_entry_remains_in_players_committed_knowledge() -> None:
    projection = KnowledgeProjector().project(_scene_1b_state(), PLAYER_AUDIENCE, "Search the park.")

    assert "k_scene_1b_entry" in _ids(projection.committed_knowledge)


def test_shown_once_claim_stays_committed_but_rests_after_the_opening() -> None:
    claim = next(item for item in PACKAGE.knowledge.knowledge if item.id == "k_scene_1a_entry")
    knowledge = PACKAGE.knowledge.model_copy(
        update={
            "knowledge": tuple(
                claim.model_copy(update={"shown_once": True}) if item.id == claim.id else item
                for item in PACKAGE.knowledge.knowledge
            )
        }
    )
    package = PACKAGE.model_copy(update={"knowledge": knowledge})
    state = RuntimeState.bootstrap(package)
    state.turn_index = 1

    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "Inspect the room.")

    assert claim.id in _ids(projection.committed_knowledge)
    assert projection.rested_ids == (claim.id,)


def test_shown_once_claim_is_not_rested_on_the_opening_projection() -> None:
    claim = next(item for item in PACKAGE.knowledge.knowledge if item.id == "k_scene_1a_entry")
    knowledge = PACKAGE.knowledge.model_copy(
        update={
            "knowledge": tuple(
                claim.model_copy(update={"shown_once": True}) if item.id == claim.id else item
                for item in PACKAGE.knowledge.knowledge
            )
        }
    )
    package = PACKAGE.model_copy(update={"knowledge": knowledge})

    projection = KnowledgeProjector().project(RuntimeState.bootstrap(package), PLAYER_AUDIENCE, "")

    assert projection.rested_ids == ()


def test_shown_once_claim_is_not_rested_when_input_names_a_recall_entity() -> None:
    claim = next(item for item in PACKAGE.knowledge.knowledge if item.id == "k_scene_1a_entry")
    knowledge = PACKAGE.knowledge.model_copy(
        update={
            "knowledge": tuple(
                claim.model_copy(update={"shown_once": True, "recalled_by": ("lake_photograph",)})
                if item.id == claim.id
                else item
                for item in PACKAGE.knowledge.knowledge
            )
        }
    )
    package = PACKAGE.model_copy(update={"knowledge": knowledge})
    state = RuntimeState.bootstrap(package)
    state.turn_index = 1

    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "Inspect the lake photograph.")

    assert projection.rested_ids == ()


def test_claim_without_shown_once_is_never_rested() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.turn_index = 1

    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "Inspect the room.")

    shown_once_ids = {item.id for item in PACKAGE.knowledge.knowledge if item.shown_once}
    assert set(projection.rested_ids) <= shown_once_ids
    assert shown_once_ids, "the story rests at least one claim"


def test_moving_3b_knowledge_hides_frame_and_scene_line_but_stays_projected() -> None:
    state = _scene_state("3B")
    _assert_story_fact(state, "human_security_control")
    _assert_story_fact(state, "executive_office_reached")
    _assert_story_fact(state, "records_chime_given")
    _assert_story_fact(state, "case_recovered")
    state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject="k_sl_3b_e_r1", value="true"))

    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "Inspect the executive office.")

    assert projection.scene_frame == ""
    assert "k_sl_3b_e_r1" in projection.scene_hidden_ids
    assert "k_sl_3b_e_r1" in _ids(projection.committed_knowledge)
    assert "k_sl_3b_e_r1" in _ids(projection.sayable_knowledge)


def test_3b_frame_remains_without_the_moving_fact() -> None:
    state = _scene_state("3B")
    _assert_story_fact(state, "human_security_control")

    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "Inspect the executive office.")

    assert projection.scene_frame == ""
    assert projection.scene_hidden_ids == ()


def test_3b_effect_knowledge_hides_scene_line_but_keeps_frame_and_commitment() -> None:
    state = _scene_state("3B")
    _establish(state, "k_sl_3b_c_r1")

    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "Inspect the broadcast relay.")

    assert projection.scene_frame == ""
    assert "k_sl_3b_c_r1" in projection.scene_hidden_ids
    assert "k_sl_3b_c_r1" in _ids(projection.committed_knowledge)


def test_3c_effect_knowledge_stays_committed_when_hidden() -> None:
    state = _scene_state("3C")
    _establish(state, "k_sl_3c_b_r1")

    projection = KnowledgeProjector().project(
        state, PLAYER_AUDIENCE, sw("Take the portable $evidence_case.noun from $executive.first.")
    )

    assert "k_sl_3c_b_r1" in projection.scene_hidden_ids
    assert "k_sl_3c_b_r1" in _ids(projection.committed_knowledge)


def test_protagonist_effect_knowledge_still_blanks_frame() -> None:
    state = _scene_state("3B")
    _assert_story_fact(state, "human_security_control")
    _assert_story_fact(state, "executive_office_reached")

    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "Inspect the executive office.")

    assert projection.scene_frame == ""


def test_inspection_2a_knowledge_is_scene_local() -> None:
    state = _scene_state("2A")
    state.active_event_ids.add("SL-2A-C")
    _assert_story_fact(state, "manifold_fault_found")

    projection = KnowledgeProjector().project(
        state, "player", "Explain the cooling-water pressure fault and ventilation problem to the supervisor."
    )

    assert "k_sl_2a_c_r5" in _ids(projection.candidates)
    assert all(item.id.startswith("k_sl_2a") for item in projection.candidates)


def test_moving_2a_knowledge_does_not_hide_the_2b_frame() -> None:
    state = _scene_state("2B")

    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "Approach the facility entrance.")
    frame = next(item for item in PACKAGE.knowledge.scene_frames if item.scene_id == "2B")

    assert projection.scene_frame == frame.situation
    assert projection.scene_hidden_ids == ()


@pytest.mark.nightly
def test_naming_only_daniel_does_not_recall_earlier_scene_knowledge() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    advance_state_to_scene(PACKAGE, state, "2C")

    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, sw("Ask $theorist.first what he is hiding."))
    committed_ids = _ids(projection.committed_knowledge)
    items_by_id = {item.id: item for item in PACKAGE.knowledge.knowledge}

    assert all(state.current_scene_id in items_by_id[item_id].available_in_scenes for item_id in committed_ids)
    assert not any(item_id.startswith("k_sl_2a") for item_id in committed_ids)


@pytest.mark.nightly
def test_naming_a_corridor_recalls_earlier_scene_knowledge() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    advance_state_to_scene(PACKAGE, state, "2C")
    _establish(state, "k_sl_2a_c_r5")

    projection = KnowledgeProjector().project(
        state, PLAYER_AUDIENCE, sw("Ask $theorist.first about the infrastructure corridors.")
    )

    assert "k_sl_2a_c_r5" in _ids(projection.committed_knowledge)


def test_scene_entry_is_not_recalled_after_leaving_its_scene() -> None:
    scene_1a = next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == "1A")
    scene_1b = next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == "1B")

    state_1a = RuntimeState(package=PACKAGE, current_scene_id="1A", phase=scene_1a.metadata.freytag_phase)
    state_1a._assert_scene_entry_fact("1A")
    in_scene = KnowledgeProjector().project(state_1a, PLAYER_AUDIENCE, sw("Pick up $friend.first's phone."))
    assert "k_scene_1a_entry" in _ids(in_scene.committed_knowledge)

    state_1b = RuntimeState(package=PACKAGE, current_scene_id="1B", phase=scene_1b.metadata.freytag_phase)
    state_1b._assert_scene_entry_fact("1A")
    state_1b._assert_scene_entry_fact("1B")
    after_leaving = KnowledgeProjector().project(
        state_1b, PLAYER_AUDIENCE, sw("Put $friend.first's photograph in my pocket.")
    )
    assert "k_scene_1a_entry" not in _ids(after_leaving.committed_knowledge)


def test_character_scoped_scene_entry_remains_sayable_by_that_character() -> None:
    public_entry = next(item for item in PACKAGE.knowledge.knowledge if item.id == "k_scene_1b_entry")
    scoped_entry = public_entry.model_copy(
        update={"audience": Audience(kind="characters", character_ids=("theorist",), player_visible=False)}
    )
    knowledge = PACKAGE.knowledge.model_copy(
        update={
            "knowledge": tuple(
                scoped_entry if item.id == scoped_entry.id else item for item in PACKAGE.knowledge.knowledge
            )
        }
    )
    package = PACKAGE.model_copy(update={"knowledge": knowledge})

    projection = KnowledgeProjector().project(_scene_1b_state(package), "theorist", "Search the park.")

    assert "k_scene_1b_entry" in _ids(projection.sayable_knowledge)


def test_scene_1a_shadow_timeline_is_fact_backed_and_causal() -> None:
    """Temporary deterministic E2E fixture retained through every redesign phase."""

    state = RuntimeState.bootstrap(PACKAGE)
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    assert world_for(PACKAGE, state.facts).move("player_laptop", "player").ok
    projector = KnowledgeProjector(max_candidates=8)

    opening = projector.project(state, PLAYER_AUDIENCE, sw("Inspect $friend.first's phone."))
    assert "k_sl_1a_b_r2" not in _ids(opening.committed_knowledge)
    assert "k_sl_1a_b_r2" not in _ids(opening.candidates)
    assert all("patrol" not in item.id for item in opening.committed_knowledge)

    # Shadow eligibility starts only after the package's route has activated;
    # the warning is still a candidate, never a committed discovery.
    state.active_event_ids.update({"SL-1A-A", "SL-1A-B"})
    recording = projector.project(
        state, PLAYER_AUDIENCE, sw("Play the damaged recording on $friend.first's $key_evidence.noun.")
    )
    assert "k_sl_1a_b_r2" in _ids(recording.candidates)
    assert "k_sl_1a_b_r2" not in _ids(recording.committed_knowledge)
    assert recording.payload_size() < 8_192

    warning = PACKAGE.knowledge_indexes.by_id["k_sl_1a_b_r2"]
    state.apply_proposal(
        ResolvedTurnProposal(
            segments=(
                NarrationSegment(
                    kind="narration", text=sw("The damaged recording begins with $friend.first's breath catching.")
                ),
            ),
            events=(
                StoryEventProposal(
                    event_id="SL-1A-B",
                    realization_id="SL-1A-B-R2",
                    operations=tuple(
                        FactOperation(
                            operation=effect.op,
                            fact=Fact(predicate=effect.fact_id, subject="story", value=str(effect.value).lower()),
                        )
                        for effect in warning.establishes
                    ),
                ),
            ),
        )
    )
    after_recording = projector.project(state, PLAYER_AUDIENCE, "Replay the recording.")
    assert "k_sl_1a_b_r2" in _ids(after_recording.committed_knowledge)
    assert not {"k_sl_1a_b_r1", "k_sl_1a_b_r2"} & _ids(after_recording.candidates)

    # A patrol route cannot supply its tape/pressure knowledge until the patrol
    # route itself is active and its exact effects have been committed.
    assert not {"k_sl_1a_c_r1", "k_sl_1a_c_r2"} & _ids(recording.candidates)
    state.active_event_ids.add("SL-1A-C")
    state.facts.assert_fact(Fact(predicate="patrol_in_house", subject="story", value="true"))
    patrol = projector.project(state, PLAYER_AUDIENCE, "Check the gate after the patrol searched the house.")
    assert {"k_sl_1a_c_r1", "k_sl_1a_c_r2"} <= _ids(patrol.candidates)


def test_scene_1a_route_windows_preserve_the_recording_timeline() -> None:
    package = legacy_package(PACKAGE, {"k_sl_1a_a_r1", "k_sl_1a_c_r1"}, strip_must_convey=True)
    state = RuntimeState.bootstrap(package)
    world = world_for(package, state.facts)
    assert world.move("player_laptop", "player").ok
    responses = iter(
        (
            {
                "segments": [
                    {
                        "kind": "narration",
                        "text": "Forced entry leaves a concrete contradiction.",
                        "grounding_ids": ["k_sl_1a_a_r1"],
                    }
                ],
                "selected_knowledge_ids": ["k_sl_1a_a_r1"],
            },
            {
                "segments": [
                    {
                        "kind": "narration",
                        "text": sw("A $key_evidence.noun is taped beneath the drawer. $friend.first left it there."),
                        "grounding_ids": ["k_sl_1a_b_r0"],
                    }
                ],
                "selected_knowledge_ids": ["k_sl_1a_b_r0"],
            },
            {
                "segments": [
                    {
                        "kind": "narration",
                        "text": story_text("claim:k_sl_1a_b_r1.text", package=package),
                        "grounding_ids": ["k_sl_1a_b_r1"],
                    }
                ],
                "selected_knowledge_ids": ["k_sl_1a_b_r1"],
            },
            {
                "segments": [
                    {
                        "kind": "narration",
                        "text": "The patrol approaches the gate.",
                    }
                ],
            },
        )
    )
    engine = RuntimeEngine(state, lambda _: next(responses))

    expected_candidates = (
        {"k_sl_1a_a_r1", "k_sl_1a_f_r1", "k_sl_1a_g_r2", "k_sl_1a_l_r2"},
        {"k_sl_1a_b_r0", "k_sl_1a_f_r1", "k_sl_1a_g_r2", "k_sl_1a_m_r1"},
        {"k_sl_1a_b_r1", "k_sl_1a_b_r2", "k_sl_1a_g_r2", "k_sl_1a_l_r2"},
        {"k_sl_1a_g_r1", "k_sl_1a_g_r2", "k_sl_1a_h_r1", "k_sl_1a_l_r2"},
    )
    for player_input, expected in zip(
        (
            "Inspect the back door.",
            "Look beneath the drawer.",
            sw("Read the files on $friend.first's $key_evidence.noun."),
            "Check the gate.",
        ),
        expected_candidates,
        strict=True,
    ):
        engine._activate_pacing()
        assert _ids(engine.projector.project(state, PLAYER_AUDIENCE, player_input).candidates) == expected
        engine.turn(player_input)


def test_turn_rejection_has_a_stable_registered_code() -> None:
    payload = {
        "segments": [{"kind": "narration", "text": "A quiet detail.", "grounding_ids": ["k_invented_source"]}],
        "selected_knowledge_ids": [],
    }

    def provider(text: str) -> dict[str, object]:
        return (
            {"segments": [{"kind": "narration", "text": "A quiet house."}]} if text == SCENE_ENTRY_REQUEST else payload
        )

    def reject() -> ProposalValidationError:
        state = RuntimeState.bootstrap(PACKAGE)
        engine = RuntimeEngine(state, provider)
        engine.opening()
        with pytest.raises(ProposalValidationError) as caught:
            engine.turn("Search the drawer.")
        return caught.value

    first = reject()
    second = reject()
    assert str(first) == "segment grounding is not committed or selected knowledge"
    assert first.code == "invalid_grounding_reference"
    assert second.code == first.code


def test_projection_is_stable_across_turn_recording_and_save_load(tmp_path: Path) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    engine = RuntimeEngine(
        state,
        lambda _: {"segments": [{"kind": "narration", "text": "Dust shifts beneath the desk as she searches."}]},
    )

    engine.turn("Search the desk.")
    assert state.turn_records[0].id == "turn_1"
    assert engine.last_projection is not None

    store = RuntimeStateSqliteStore(tmp_path / "shadow.sqlite")
    store.save("shadow", state)
    restored = store.load("shadow", PACKAGE)
    projector = KnowledgeProjector()
    assert projector.project(restored, PLAYER_AUDIENCE, "Search the desk.") == projector.project(
        state, PLAYER_AUDIENCE, "Search the desk."
    )


def test_future_or_ambiguous_input_does_not_expand_shadow_context() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.active_event_ids.add("SL-1A-B")
    projector = KnowledgeProjector()

    ordinary = projector.project(state, PLAYER_AUDIENCE, "Search the desk.")
    future_named = projector.project(
        state, PLAYER_AUDIENCE, sw("Call $theorist.first about $secret_system and the facility.")
    )

    assert future_named.referenced_entity_ids == ()
    assert _ids(future_named.candidates) == _ids(ordinary.candidates)
    assert sw("$secret_system") not in future_named.model_dump_json()


def test_committed_projection_stays_bounded_as_the_story_accumulates() -> None:
    """A whole playthrough of committed knowledge must still fit one narration turn.

    Unbounded growth made every later turn slower than the last until the Worker
    call timed out and the player lost the turn in Act 3.
    """

    package = load_story_package(Path("data/stories/continuity-initiative"))
    state = RuntimeState.bootstrap(package)
    state.current_scene_id = "3C"
    state.phase = next(scene.metadata.freytag_phase for scene in package.scenes if scene.metadata.scene_id == "3C")
    for fact_id in sorted(package.world.facts):
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    apply_world_effects(package, state.facts)
    apply_scene_placements(package, state.facts, "3C")

    projector = KnowledgeProjector()
    projection = projector.project(state, PLAYER_AUDIENCE, "Act.")

    scene_local = [
        item
        for item in package.knowledge.knowledge
        if "3C" in item.available_in_scenes and item.audience.player_visible
    ]
    assert len(projection.committed_knowledge) == min(projector.max_committed_knowledge, len(scene_local))
    assert projection.payload_size() < 8000, "a late-game turn must not approach the narration timeout"

    # The current scene keeps its grounding; distant history is what gives way.
    by_id = {item.id: item for item in package.knowledge.knowledge}
    kept_scene_local = [
        item.id for item in projection.committed_knowledge if "3C" in by_id[item.id].available_in_scenes
    ]
    all_scene_local = [
        item.id
        for item in package.knowledge.knowledge
        if "3C" in item.available_in_scenes and item.id in {k.id for k in projection.committed_knowledge}
    ]
    assert kept_scene_local == all_scene_local, "every established Scene 3C unit must survive the bound"

    # Bounding must stay deterministic so a reloaded session projects identically.
    assert projector.project(state, PLAYER_AUDIENCE, "Act.").committed_knowledge == projection.committed_knowledge


def _establish(state: RuntimeState, knowledge_id: str) -> None:
    for effect in PACKAGE.knowledge_indexes.by_id[knowledge_id].establishes:
        value = str(effect.value).lower() if isinstance(effect.value, bool) else str(effect.value)
        state.facts.assert_fact(Fact(predicate=effect.fact_id, subject="story", value=value))


def test_knowledge_outside_the_scene_arrives_only_when_the_player_reaches_for_it() -> None:
    """World knowledge stays in scope, but silence about it costs nothing.

    Everything the current scene's beats describe is always projected. Anything
    else is retrieved only when the player's own words name it, so an earlier
    scene nobody mentions never reaches the narrator, and a player who does
    remember it gets continuity instead of a blank.
    """

    recalled_id = "k_bridge_1b_departure"
    state = RuntimeState.bootstrap(PACKAGE)
    _establish(state, recalled_id)
    projector = KnowledgeProjector()

    assert "1A" not in PACKAGE.knowledge_indexes.by_id[recalled_id].available_in_scenes

    unmentioned = projector.project(state, PLAYER_AUDIENCE, "Search the kitchen for signs of a struggle.")
    assert recalled_id not in _ids(unmentioned.committed_knowledge)

    mentioned = projector.project(state, PLAYER_AUDIENCE, sw("Examine $theorist.first's $route_clue.noun."))
    assert recalled_id in _ids(mentioned.committed_knowledge)

    # The scene's own material is unconditional either way.
    scene_local = {
        item.id
        for item in PACKAGE.knowledge.knowledge
        if "1A" in item.available_in_scenes and item.id in _ids(unmentioned.committed_knowledge)
    }
    assert scene_local <= _ids(mentioned.committed_knowledge)


def test_incidental_words_do_not_recall_knowledge_aliases() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    _establish(state, "k_scene_1b_entry")
    _establish(state, "k_scene_2b_entry")
    projector = KnowledgeProjector()

    for player_input in (
        "Park beside the curb.",
        "Photograph the evidence.",
        "Record the pursuit.",
    ):
        projection = projector.project(state, PLAYER_AUDIENCE, player_input)
        assert "k_scene_1b_entry" not in _ids(projection.committed_knowledge)
        assert "k_scene_2b_entry" not in _ids(projection.committed_knowledge)


def test_entity_references_use_whole_words_and_authored_aliases() -> None:
    from storygame.runtime.knowledge import _input_referenced_entity_ids

    world = PACKAGE.world
    assert "friend" in _input_referenced_entity_ids(world, sw("Call $friend.nickname again."))
    assert "key_evidence" in _input_referenced_entity_ids(world, sw("Turn the $key_evidence.noun over in my hand."))
    assert "key_evidence" in _input_referenced_entity_ids(world, sw("Check $friend.nickname's $key_evidence.noun."))
    assert "friend_home" not in _input_referenced_entity_ids(world, sw("Inspect $friend.nickname's housework."))
    assert _input_referenced_entity_ids(world, "Inspect the blank wall.") == frozenset()


def test_recalled_by_without_shown_once_is_refused() -> None:
    claim = next(
        item for item in PACKAGE.knowledge.knowledge if item.source.kind == "scene_entry" and not item.shown_once
    )
    defaults = claim.model_dump(mode="python")
    assert "shown_once" not in defaults
    assert "recalled_by" not in defaults
    data = claim.model_dump(mode="python")
    data["recalled_by"] = ("lake_photograph",)

    with pytest.raises(ValueError, match=f"{claim.id}.*shown_once"):
        KnowledgeDefinition.model_validate(data)
