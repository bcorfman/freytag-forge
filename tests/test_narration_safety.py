"""Adversarial pre-commit narration safety coverage."""

from pathlib import Path

import pytest

from storygame.runtime.contracts import NarrationSegment, RuntimeContractError, parse_turn_proposal
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import ProposalValidationError
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from storygame.story_package.models import Audience
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def test_provider_cannot_smuggle_canonical_operations_or_event_ids() -> None:
    for leaked in (
        {"operations": [{"operation": "assert", "fact": {"predicate": "x", "subject": "story"}}]},
        {"event_id": "SL-1A-B"},
    ):
        with pytest.raises(RuntimeContractError):
            parse_turn_proposal({"segments": [{"kind": "narration", "text": "The room is quiet."}], **leaked})


def _run_rejected(
    text: str,
    *,
    selected: list[str] | None = None,
    beats: tuple[str, ...] = (),
    package=PACKAGE,
) -> ProposalValidationError:
    state = RuntimeState.bootstrap(package)
    state.active_event_ids.add("SL-1A-B")
    payload = {
        "segments": [{"kind": "narration", "text": text, **({"grounding_ids": selected} if selected else {})}],
        "selected_knowledge_ids": selected or [],
    }
    before = state.snapshot()

    def provider(_player_input: str) -> dict[str, object]:
        state.last_turn_delivery = state.last_turn_delivery.model_copy(update={"beats_projected": beats})
        return payload

    with pytest.raises(ProposalValidationError) as caught:
        RuntimeEngine(state, provider).turn("Search the desk drawer.")
    assert state.snapshot() == before
    return caught.value


def _run_accepted(text: str, *, beats: tuple[str, ...] = (), package=PACKAGE):
    state = RuntimeState.bootstrap(package)
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    assert world_for(PACKAGE, state.facts).move("player_laptop", "player").ok
    state.active_event_ids.add("SL-1A-B")

    def provider(_player_input: str) -> dict[str, object]:
        state.last_turn_delivery = state.last_turn_delivery.model_copy(update={"beats_projected": beats})
        return {"segments": [{"kind": "narration", "text": text}], "selected_knowledge_ids": []}

    return RuntimeEngine(state, provider).turn("Search the desk drawer.")


@pytest.mark.parametrize(
    ("command", "text", "expected_code", "expected_term"),
    [
        (
            sw("Look for $theorist.first."),
            sw("$theorist.first waits beside the door."),
            "narration_known_term_leak",
            sw("$theorist.first").casefold(),
        ),
        ("Listen to the damaged recording.", sw("$player.first hears the damaged recording."), None, None),
        (
            sw("Look for $theorist.first's office."),
            sw("$theorist.first waits beside the door."),
            "narration_known_term_leak",
            sw("$theorist.first").casefold(),
        ),
        (
            "Search the desk drawer.",
            sw("$theorist.first waits beside the door."),
            "narration_known_term_leak",
            sw("$theorist.first").casefold(),
        ),
        (
            "Listen to the damaged recording.",
            sw("$player.first hears the damaged recording beside the emergency broadcasts."),
            "narration_known_term_leak",
            "emergency broadcasts",
        ),
        (
            "Inspect the selection system.",
            "The selection system is already ranking people.",
            "protected_narration_leak",
            None,
        ),
        (
            "  ",
            sw("$theorist.first waits beside the door."),
            "narration_known_term_leak",
            sw("$theorist.first").casefold(),
        ),
    ],
)
def test_player_input_does_not_justify_other_narration_guards(
    command: str, text: str, expected_code: str | None, expected_term: str | None
) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.active_event_ids.add("SL-1A-B")
    payload = {"segments": [{"kind": "narration", "text": text}], "selected_knowledge_ids": []}

    if expected_code is None:
        result = RuntimeEngine(state, lambda _: payload).turn(command)
        assert result.segments[0].text == text
        return

    with pytest.raises(ProposalValidationError) as caught:
        RuntimeEngine(state, lambda _: payload).turn(command)
    assert caught.value.code == expected_code
    assert caught.value.term == expected_term


@pytest.mark.parametrize(
    ("text", "expected_code"),
    [
        pytest.param(
            sw("$theorist.first waits beside the door."),
            "narration_known_term_leak",
            id="future_entity_name_or_alias_is_rejected_without_grounding",
        ),
        pytest.param(
            "The Regional facility's detention level opens ahead.",
            "narration_known_term_leak",
            id="target_scene_detail_is_rejected_before_transition",
        ),
        pytest.param(
            sw("$theorist.first's hidden archive proves the future route is safe."),
            "narration_known_term_leak",
            id="invented_game_breaking_evidence_cannot_satisfy_a_future_dependency",
        ),
    ],
)
def test_rejected_narration_cannot_leak_future_details(text: str, expected_code: str) -> None:
    error = _run_rejected(text)

    assert error.code == expected_code


def test_determiner_variant_shares_knowledge_owners_with_bare_term() -> None:
    indexes = PACKAGE.knowledge_indexes

    assert (
        indexes.term_to_knowledge[sw("the $key_evidence.noun")] == indexes.term_to_knowledge[sw("$key_evidence.noun")]
    )


def test_earned_memory_card_accepts_determiner_but_unearned_term_is_rejected() -> None:
    knowledge_id = "k_sl_1a_b_r2"
    knowledge = PACKAGE.knowledge_indexes.by_id[knowledge_id]
    state = RuntimeState.bootstrap(PACKAGE)
    assert world_for(PACKAGE, state.facts).move("player_laptop", "player").ok
    for effect in knowledge.establishes:
        state.facts.assert_fact(Fact(predicate=effect.fact_id, subject="story", value=str(effect.value).lower()))
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))

    proposal = RuntimeEngine(
        state,
        lambda _: {
            "segments": [
                {
                    "kind": "narration",
                    "text": sw("The $key_evidence.noun is safe in $friend.first's hands."),
                    "grounding_ids": [knowledge_id],
                }
            ]
        },
    ).turn(sw("Inspect the $key_evidence.noun."))

    assert proposal.segments[0].text == sw("The $key_evidence.noun is safe in $friend.first's hands.")

    error = _run_rejected(sw("The $key_evidence.noun waits beneath the drawer."))
    assert error.code in {"uncited_knowledge", "narration_known_term_leak"}


def test_scene_2c_accepts_neutral_negotiation_wording_before_commitment() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = "2C"
    state.phase = next(scene.metadata.freytag_phase for scene in PACKAGE.scenes if scene.metadata.scene_id == "2C")
    state._assert_scene_entry_fact("2C")
    text = sw("$player.first listens to $executive.first's offer and weighs the route ahead.")

    proposal = RuntimeEngine(
        state,
        lambda _: {"segments": [{"kind": "narration", "text": text}], "selected_knowledge_ids": []},
    ).turn(sw("Discuss $executive.first's offer."))
    assert proposal.segments[0].text == text


@pytest.mark.parametrize(
    "text",
    [
        sw("$player.first follows the maintenance access route into the holding block."),
        sw("$player.first sees that $executive.first's secured office can broadcast the evidence."),
        sw("$player.first hears the cells can be opened. Open the detention cells."),
    ],
)
def test_scene_2c_still_rejects_reviewed_knowledge_terms_before_reveal(text: str) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = "2C"
    state.phase = next(scene.metadata.freytag_phase for scene in PACKAGE.scenes if scene.metadata.scene_id == "2C")
    state._assert_scene_entry_fact("2C")
    for predicate in ("secret_system_evidence", "evidence_ready_to_transmit"):
        state.facts.assert_fact(Fact(predicate=predicate, subject="story", value="true"))

    with pytest.raises(ProposalValidationError) as caught:
        RuntimeEngine(
            state,
            lambda _: {"segments": [{"kind": "narration", "text": text}], "selected_knowledge_ids": []},
        ).turn(sw("Discuss $executive.first's offer."))
    assert caught.value.code == "narration_known_term_leak"


@pytest.mark.parametrize(
    ("scene", "command", "text"),
    [
        (
            "2B",
            "Read the maintenance reports.",
            sw("$player.first opens a coded message on the terminal, but the screen shows only static."),
        ),
        ("2B", "Search the archive.", sw("The archive crisis presses on $player.first as the lights flicker.")),
        ("1B", "Search the park.", sw("$player.first looks for an escape route past the checkpoint.")),
        (
            "2C",
            sw("Confront $executive.first about the broadcast controls."),
            sw("$executive.first stands behind $executive.first's desk and does not answer."),
        ),
        (
            "3C",
            "Support the independent rescue efforts.",
            sw("$player.first joins the people organizing rescue efforts outside the gates."),
        ),
        (
            "2A",
            "Examine the security checkpoint.",
            "A security officer waves a line of staff through the checkpoint.",
        ),
    ],
)
def test_ordinary_scene_wording_is_not_a_leak(scene: str, command: str, text: str) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = scene
    state.phase = next(
        scene_data.metadata.freytag_phase for scene_data in PACKAGE.scenes if scene_data.metadata.scene_id == scene
    )
    state._assert_scene_entry_fact(scene)

    def provider(_player_input: str) -> dict[str, object]:
        return {"segments": [{"kind": "narration", "text": text}], "selected_knowledge_ids": []}

    proposal = RuntimeEngine(state, provider).turn(command)
    assert proposal.segments[0].text == text


def test_scene_2c_accepts_copied_secret_system_files_when_known() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = "2C"
    state.phase = next(
        scene_data.metadata.freytag_phase for scene_data in PACKAGE.scenes if scene_data.metadata.scene_id == "2C"
    )
    state._assert_scene_entry_fact("2C")
    state.facts.assert_fact(Fact(predicate="secret_system_evidence", subject="story", value="true"))
    text = sw("$player.first carried the copied $secret_system files. She could check them now.")

    proposal = RuntimeEngine(
        state,
        lambda _: {"segments": [{"kind": "narration", "text": text}], "selected_knowledge_ids": []},
    ).turn("Look around.")

    assert proposal.segments[0].text == text


def test_scene_2a_still_rejects_guard_leak_terms() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = "2A"
    state.phase = next(scene.metadata.freytag_phase for scene in PACKAGE.scenes if scene.metadata.scene_id == "2A")
    state._assert_scene_entry_fact("2A")

    with pytest.raises(ProposalValidationError) as caught:
        RuntimeEngine(
            state,
            lambda _: {
                "segments": [
                    {
                        "kind": "narration",
                        "text": sw("$executive.first is watching the camera from the security office."),
                    }
                ],
                "selected_knowledge_ids": [],
            },
        ).turn("Examine the security checkpoint.")

    assert caught.value.code == "narration_known_term_leak"


def test_scene_1b_rejects_unearned_person_name() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = "1B"
    state.phase = next(scene.metadata.freytag_phase for scene in PACKAGE.scenes if scene.metadata.scene_id == "1B")
    state._assert_scene_entry_fact("1B")

    def provider(_player_input: str) -> dict[str, object]:
        return {
            "segments": [{"kind": "narration", "text": sw("$executive.first waits beside the door.")}],
            "selected_knowledge_ids": [],
        }

    with pytest.raises(ProposalValidationError):
        RuntimeEngine(state, provider).turn("Search the park.")


@pytest.mark.parametrize(
    "text",
    [sw("$player.first follows the maintenance access route into the holding block.")],
)
def test_scene_2c_rejects_unearned_reveal_content(text: str) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = "2C"
    state.phase = next(scene.metadata.freytag_phase for scene in PACKAGE.scenes if scene.metadata.scene_id == "2C")
    state._assert_scene_entry_fact("2C")
    for predicate in ("secret_system_evidence", "evidence_ready_to_transmit"):
        state.facts.assert_fact(Fact(predicate=predicate, subject="story", value="true"))
    assert Fact(predicate="purge_clock_started", subject="story", value="true") not in state.facts.asserted

    def provider(_player_input: str) -> dict[str, object]:
        return {"segments": [{"kind": "narration", "text": text}], "selected_knowledge_ids": []}

    with pytest.raises(ProposalValidationError):
        RuntimeEngine(state, provider).turn(sw("Discuss $executive.first's offer."))


@pytest.mark.parametrize(
    ("text", "expected_codes"),
    [
        pytest.param(
            "The selection system is already ranking people.",
            {"protected_narration_leak", "narration_known_term_leak"},
            id="protected_concept_alias_is_rejected",
        ),
        pytest.param(
            sw("The hidden $key_evidence.noun waits beneath the drawer."),
            {"uncited_knowledge", "narration_known_term_leak"},
            id="uncited_knowledge_is_rejected_even_when_the_candidate_is_eligible",
        ),
        pytest.param(
            "The damaged recording warns against emergency broadcasts.",
            {"uncited_knowledge", "narration_known_term_leak"},
            id="unselected_candidate_effects_cannot_be_asserted_as_true",
        ),
    ],
)
def test_rejected_narration_cannot_use_unavailable_knowledge(text: str, expected_codes: set[str]) -> None:
    error = _run_rejected(text)

    assert error.code in expected_codes


def test_wrong_speaker_dialogue_cannot_use_a_private_projection() -> None:
    knowledge_id = "k_sl_1a_b_r2"
    original = PACKAGE.knowledge_indexes.by_id[knowledge_id]
    private = original.model_copy(
        update={"audience": Audience(kind="characters", character_ids=("friend",), player_visible=True)}
    )
    package = PACKAGE.model_copy(
        update={
            "knowledge": PACKAGE.knowledge.model_copy(
                update={
                    "knowledge": tuple(
                        private if item.id == knowledge_id else item for item in PACKAGE.knowledge.knowledge
                    )
                }
            ),
            "knowledge_indexes": PACKAGE.knowledge_indexes.model_copy(
                update={"by_id": {**PACKAGE.knowledge_indexes.by_id, knowledge_id: private}}
            ),
        }
    )
    state = RuntimeState.bootstrap(package)
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    assert world_for(package, state.facts).move("player_laptop", "player").ok
    state.active_event_ids.add("SL-1A-B")
    text = sw(
        sw(
            "$friend.first's $key_evidence.noun was under the $player.initials.upper drawer a"
            "nd plays the damaged recording about emergency broadcasts."
        )  # noqa: E501
    )
    payload = {
        "segments": [
            {
                "kind": "dialogue",
                "speaker_id": "player",
                "text": text,
                "grounding_ids": [knowledge_id],
            }
        ],
        "selected_knowledge_ids": [knowledge_id],
    }

    with pytest.raises(ProposalValidationError) as caught:
        RuntimeEngine(state, lambda _: payload).turn(sw("Ask $friend.first about the recording."))

    assert caught.value.code == "dialogue_grounding_not_sayable"


def test_named_durable_incidental_claim_is_rejected_but_local_color_is_allowed() -> None:
    error = _run_rejected(sw("$player.first finds the hidden $key_evidence.noun in the drawer."))
    assert error.code in {"uncited_knowledge", "narration_known_term_leak"}

    state = RuntimeState.bootstrap(PACKAGE)
    proposal = RuntimeEngine(
        state,
        lambda _: {"segments": [{"kind": "narration", "text": "A loose screw glints beside the desk."}]},
    ).turn("Search the desk drawer.")
    assert proposal.segments == (NarrationSegment(kind="narration", text="A loose screw glints beside the desk."),)


def test_projected_beat_licenses_only_its_own_uncommitted_vocabulary() -> None:
    beat = "scene-1a2--friends-last-investigation"

    proposal = _run_accepted(
        sw("$player.first turns over the $key_evidence.noun she has just worked loose."), beats=(beat,)
    )
    assert proposal.segments[0].text == sw("$player.first turns over the $key_evidence.noun she has just worked loose.")

    no_beat = _run_rejected(sw("$player.first turns over the $key_evidence.noun she has just worked loose."))
    assert no_beat.code == "narration_known_term_leak"

    unrelated = _run_rejected("The facility entrance waits somewhere beyond the trees.", beats=(beat,))
    assert unrelated.code == "narration_known_term_leak"

    protected = _run_rejected("The selection system is already ranking people.", beats=(beat,))
    assert protected.code == "protected_narration_leak"
