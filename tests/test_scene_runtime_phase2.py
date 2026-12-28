"""Phase 2 contracts: facts, snapshots, strict provider parsing, and atomicity."""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.contracts import (
    FactOperation,
    GameBreakWarning,
    NarrationSegment,
    ResolvedTurnProposal,
    RuntimeContractError,
    SceneTransitionProposal,
    StoryEventProposal,
    join_narration,
    parse_turn_proposal,
)
from storygame.runtime.facts import Fact
from storygame.runtime.persistence import RuntimeSaveError, RuntimeStateSqliteStore
from storygame.runtime.state import RuntimeState, RuntimeStateError
from storygame.runtime.validation import (
    ProgressionValidator,
    ProposalValidationError,
    predicate_matches,
    unavailable_entity_ids,
)
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from storygame.story_package.models import FactPredicate
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def test_narration_join_respects_a_paragraph_break_the_previous_segment_wrote() -> None:
    """Authored entry text ends its own paragraph; the join must not indent what follows."""

    joined = join_narration(
        (
            NarrationSegment(kind="narration", text="Her drive took forever.\n\n"),
            NarrationSegment(kind="narration", text="The kitchen was in disarray."),
        )
    )

    assert joined == "Her drive took forever.\n\nThe kitchen was in disarray."
    assert "\n\n " not in joined
    # Two ordinary segments still read as one paragraph with a single space between them.
    assert (
        join_narration(
            (
                NarrationSegment(kind="narration", text="She knelt."),
                NarrationSegment(kind="narration", text="The bench was cold."),
            )
        )
        == "She knelt. The bench was cold."
    )


def test_provider_envelope_is_normalized_but_invalid_json_fails_closed() -> None:
    proposal = parse_turn_proposal(
        {"response": sw('{"segments":[{"kind":"narration","text":"$player.first looks around."}]}')}
    )

    assert proposal.narration == sw("$player.first looks around.")
    structured = parse_turn_proposal({"segments": [{"kind": "action", "text": sw("$player.first checks the door.")}]})
    assert structured.narration == sw("$player.first checks the door.")
    reveal = parse_turn_proposal(
        {
            "segments": [{"kind": "narration", "text": "A damaged recording crackles to life."}],
            "selected_knowledge_ids": ["k_sl_1a_b_r2"],
        }
    )
    assert reveal.selected_knowledge_ids == ("k_sl_1a_b_r2",)
    with pytest.raises(RuntimeContractError):
        parse_turn_proposal({"content": "not JSON"})
    with pytest.raises(RuntimeContractError):
        parse_turn_proposal({"segments": [{"kind": "narration", "text": "ok"}], "unknown": True})


def test_fact_store_helpers_round_trip() -> None:
    fact = Fact(predicate="located", subject="player", object="friend_home")
    state = RuntimeState.bootstrap(PACKAGE)
    entry_fact = Fact(predicate="scene_1a_entry_known", subject="story", value="true")
    state.facts.assert_fact(fact)

    assert Fact(predicate="located", subject="player", object="friend_home") in state.facts.asserted
    assert state.facts.matching("located", "player") == (fact,)
    assert {item for item in state.facts.asserted if not item.predicate.startswith("wk_")} == {fact, entry_fact}
    state.facts.retract_fact(fact)
    assert Fact(predicate="located", subject="player", object="friend_home") not in state.facts.asserted


def test_scene_entry_fact_is_committed_at_bootstrap() -> None:
    state = RuntimeState.bootstrap(PACKAGE)

    assert Fact(predicate="scene_1a_entry_known", subject="story", value="true") in state.facts.asserted


def test_invalid_transition_or_event_is_atomic() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    original = set(state.facts.asserted)
    proposal = ResolvedTurnProposal(
        segments=(NarrationSegment(kind="narration", text="This cannot commit."),),
        operations=(FactOperation(operation="assert", fact=Fact(predicate="noticed", subject="key_evidence")),),
        transition=SceneTransitionProposal(transition_id="t_1b_1c"),
    )

    with pytest.raises(RuntimeStateError):
        state.apply_proposal(proposal)

    assert state.facts.asserted == original
    assert state.current_scene_id == "1A"


def test_warning_persists_and_return_restores_exact_snapshot(tmp_path) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    before = state.snapshot()
    warning = GameBreakWarning(
        warning_id="destroyed_dependency",
        reason="The remaining route may be unsatisfiable.",
        affected_ids=("key_evidence",),
        snapshot_id="snapshot_before_card",
    )
    state.apply_proposal(
        ResolvedTurnProposal(
            segments=(NarrationSegment(kind="narration", text="The card is ruined."),),
            operations=(FactOperation(operation="assert", fact=Fact(predicate="destroyed", subject="key_evidence")),),
            game_break=warning,
        )
    )
    store = RuntimeStateSqliteStore(tmp_path / "runtime.sqlite")
    store.save("session", state)
    restored = store.load("session", PACKAGE)

    assert restored.pending_break == warning
    assert restored.facts.asserted == before.facts.asserted
    with pytest.raises(RuntimeStateError):
        restored.apply_proposal(ResolvedTurnProposal(segments=(NarrationSegment(kind="narration", text="Ignore it."),)))
    restored.resolve_break("return_to_scene")
    assert restored.snapshot() == before


def test_pending_break_can_proceed_and_save_rejects_story_mismatch(tmp_path) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.set_pending_break(
        GameBreakWarning(warning_id="risk", reason="Risk acknowledged.", affected_ids=(), snapshot_id="snapshot_risk")
    )
    state.resolve_break("proceed")
    assert not state.has_pending_break
    store = RuntimeStateSqliteStore(tmp_path / "runtime.sqlite")
    store.save("session", state)
    mismatched = PACKAGE.model_copy(update={"story_id": "another_story"})
    with pytest.raises(RuntimeSaveError):
        store.load("session", mismatched)


def test_knowledge_schema_save_cutover_rejects_legacy_snapshot_version(tmp_path) -> None:
    store = RuntimeStateSqliteStore(tmp_path / "runtime.sqlite")
    store.save("session", RuntimeState.bootstrap(PACKAGE))
    with store._connect() as connection:  # noqa: SLF001 - fixture simulates a v1 persisted row.
        connection.execute("UPDATE runtime_snapshots SET version = 3 WHERE session_id = ?", ("session",))

    with pytest.raises(RuntimeSaveError, match="incompatible"):
        store.load("session", PACKAGE)

    assert store.SCHEMA_VERSION == 5


def test_version_4_save_is_refused(tmp_path) -> None:
    store = RuntimeStateSqliteStore(tmp_path / "runtime.sqlite")
    store.save("session", RuntimeState.bootstrap(PACKAGE))
    with store._connect() as connection:  # noqa: SLF001 - fixture simulates a legacy persisted row.
        connection.execute("UPDATE runtime_snapshots SET version = 4 WHERE session_id = ?", ("session",))

    with pytest.raises(RuntimeSaveError, match="incompatible"):
        store.load("session", PACKAGE)


def test_save_load_keeps_moved_thing(tmp_path) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    world = world_for(PACKAGE, state.facts)
    assert world.move("friend_phone", PACKAGE.world.protagonist_id).ok
    expected_parent = world.parent("friend_phone")
    store = RuntimeStateSqliteStore(tmp_path / "runtime.sqlite")
    store.save("session", state)

    restored = store.load("session", PACKAGE)

    assert world_for(PACKAGE, restored.facts).parent("friend_phone") == expected_parent


def test_successful_proposal_commits_events_and_transition() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.active_event_ids.add("SL-1A-A")
    fact = Fact(predicate="noticed", subject="friend_phone")
    state.apply_proposal(
        ResolvedTurnProposal(
            segments=(NarrationSegment(kind="narration", text=sw("$player.first pockets the phone.")),),
            operations=(FactOperation(operation="assert", fact=fact),),
            events=(
                {
                    "event_id": "SL-1A-A",
                    "operations": [{"operation": "assert", "fact": {"predicate": "seen", "subject": "key_evidence"}}],
                },
            ),
            transition=SceneTransitionProposal(transition_id="t_1a_1b"),
        )
    )

    assert state.current_scene_id == "1B"
    assert state.phase == "rising_action"
    assert Fact(predicate="noticed", subject="friend_phone") in state.facts.asserted
    assert Fact(predicate="seen", subject="key_evidence") in state.facts.asserted
    assert state.fired_event_ids == {"SL-1A-A"}


def test_invalid_break_decisions_and_missing_save_fail_closed(tmp_path) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    with pytest.raises(RuntimeStateError, match="no pending"):
        state.resolve_break("proceed")
    state.set_pending_break(
        GameBreakWarning(warning_id="risk", reason="Risk acknowledged.", snapshot_id="snapshot_risk")
    )
    with pytest.raises(RuntimeStateError, match="proceed or return_to_scene"):
        state.require_turn_allowed()
    with pytest.raises(RuntimeStateError, match="must be proceed"):
        state.resolve_break("maybe")

    store = RuntimeStateSqliteStore(tmp_path / "runtime.sqlite")
    with pytest.raises(RuntimeSaveError, match="does not exist"):
        store.load("missing", PACKAGE)


def test_internal_validator_rejects_protected_and_unrouted_canonical_operations() -> None:
    validator = ProgressionValidator(PACKAGE)
    state = RuntimeState.bootstrap(PACKAGE)
    for operation in (
        FactOperation(operation="assert", fact=Fact(predicate="facility_proof", subject="story", value="true")),
        FactOperation(
            operation="assert", fact=Fact(predicate="secret_system_selection_system", subject="story", value="true")
        ),
    ):
        proposal = ResolvedTurnProposal(
            segments=(NarrationSegment(kind="narration", text="Internal validation fixture."),), operations=(operation,)
        )
        with pytest.raises(ProposalValidationError):
            validator.validate(state, proposal)


def test_internal_validator_checks_event_ownership_and_transition_triggers() -> None:
    validator = ProgressionValidator(PACKAGE)
    state = RuntimeState.bootstrap(PACKAGE)
    inactive = ResolvedTurnProposal(
        segments=(NarrationSegment(kind="narration", text="No active route."),),
        events=(StoryEventProposal(event_id="SL-1A-B", realization_id="SL-1A-B-R2"),),
    )
    with pytest.raises(ProposalValidationError, match="not active"):
        validator.validate(state, inactive)

    state.active_event_ids.add("SL-1A-B")
    wrong_effects = inactive.model_copy(
        update={"events": (StoryEventProposal(event_id="SL-1A-B", realization_id="SL-1A-B-R2"),)}
    )
    with pytest.raises(ProposalValidationError, match="operations"):
        validator.validate(state, wrong_effects)
    transition = ResolvedTurnProposal(
        segments=(NarrationSegment(kind="narration", text="Too soon to leave."),),
        transition=SceneTransitionProposal(transition_id="t_1a_1b"),
    )
    with pytest.raises(ProposalValidationError, match="triggers"):
        validator.validate(state, transition)


def test_internal_dependency_analysis_honors_declared_fallbacks() -> None:
    validator = ProgressionValidator(PACKAGE)
    facts = RuntimeState.bootstrap(PACKAGE).facts.clone()
    facts.assert_fact(Fact(predicate="incapacitated", subject="key_evidence"))
    assert validator.unsatisfied_dependencies("1A", facts) == ()
    facts.assert_fact(Fact(predicate="destroyed", subject="theorist"))
    assert "theorist" in validator.unsatisfied_dependencies("1A", facts)
    assert validator.eligible_transitions(RuntimeState.bootstrap(PACKAGE)) == ()


def test_dependency_unavailable_by_axis_pole() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    world = world_for(PACKAGE, state.facts)
    validator = ProgressionValidator(PACKAGE)

    assert "route_clue" not in validator.unsatisfied_dependencies("1B", state.facts)
    world.set_axis("route_clue", "destroyed")
    assert "route_clue" in validator.unsatisfied_dependencies("1B", state.facts)

    world.set_axis("route_clue", "intact")
    assert "route_clue" not in validator.unsatisfied_dependencies("1B", state.facts)


def test_npc_dependency_unavailable_by_axis_pole() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    world = world_for(PACKAGE, state.facts)
    validator = ProgressionValidator(PACKAGE)

    assert "theorist" not in validator.unsatisfied_dependencies("1B", state.facts)
    world.set_axis("theorist", "unconscious")
    assert "theorist" in validator.unsatisfied_dependencies("1B", state.facts)

    world.set_axis("theorist", "conscious")
    assert "theorist" not in validator.unsatisfied_dependencies("1B", state.facts)


def test_dependency_axis_pole_honours_fallback() -> None:
    item = next(item for item in PACKAGE.world.items if item.id == "key_evidence")
    world_source = PACKAGE.world.model_copy(
        update={
            "items": tuple(
                item.model_copy(update={"axes": [{"intact": [], "destroyed": []}], "unavailable": "destroyed"})
                if current.id == "key_evidence"
                else current
                for current in PACKAGE.world.items
            )
        }
    )
    package = PACKAGE.model_copy(update={"world": world_source})
    state = RuntimeState.bootstrap(package)
    world_for(package, state.facts).set_axis("key_evidence", "destroyed")

    assert "key_evidence" in unavailable_entity_ids(package, state.facts)
    assert "key_evidence" not in ProgressionValidator(package).unsatisfied_dependencies("1A", state.facts)


def test_internal_validator_accepts_a_satisfied_transition_and_false_predicates() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.facts.assert_fact(Fact(predicate="friend_lead_actionable", subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="patrol_return_pressure", subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    validator = ProgressionValidator(PACKAGE)
    proposal = ResolvedTurnProposal(
        segments=(NarrationSegment(kind="narration", text="The route out is ready."),),
        transition=SceneTransitionProposal(transition_id="t_1a_1b"),
    )

    assert validator.validate(state, proposal) == ()
    assert validator.eligible_transitions(state)[0].id == "t_1a_1b"
    assert not predicate_matches(FactPredicate(fact_id="unseen", equals=True), state.facts)
    assert predicate_matches(FactPredicate(fact_id="unseen", equals=False), state.facts)


def test_internal_resolved_proposal_rejects_duplicate_event_ids() -> None:
    event = StoryEventProposal(event_id="SL-1A-B", realization_id="SL-1A-B-R2")
    with pytest.raises(ValueError, match="unique"):
        ResolvedTurnProposal(
            segments=(NarrationSegment(kind="narration", text="Duplicate event fixture."),), events=(event, event)
        )
