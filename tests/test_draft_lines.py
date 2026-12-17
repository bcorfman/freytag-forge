from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime import draft_line
from storygame.runtime.contracts import NarrationSegment, ResolvedTurnProposal
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.narration_safety import NarrationSafetyValidator
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import ProposalValidationError
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw, sw_data

ROOT = Path(__file__).parents[1]
CASE_IDS = ("T14", "T15", "T17", "T21", "T22", "T23", "T27", "T28")


def _case(case_id: str) -> dict:
    cases = sw_data(json.loads((ROOT / "tests/fixtures/draft_turn/cases.json").read_text()))
    return next(case for case in cases if case["id"] == case_id)


def _state(case: dict) -> RuntimeState:
    state = RuntimeState.bootstrap(load_story_package(ROOT / "data/stories" / case["story"]))
    if "K3X" in case["setup"]:
        for predicate, subject in (
            ("friend_warning_known", "friend"),
            ("key_evidence_recovered", "key_evidence"),
        ):
            state.facts.assert_fact(Fact(predicate=predicate, subject=subject, value="true"))
        for subject in ("k_sl_1a_b_r0", "k_sl_1a_b_r2"):
            state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject=subject, value="true"))
        world = world_for(state.package, state.facts)
        protagonist = state.package.world.protagonist_id
        world.set_status("friend_phone", "destroyed")
        world.reveal("key_evidence")
        world.move("key_evidence", protagonist, by=protagonist)
    return state


@pytest.mark.parametrize("case_id", CASE_IDS)
def test_fixture_line_cases(case_id: str, monkeypatch: pytest.MonkeyPatch) -> None:
    case = _case(case_id)
    state = _state(case)
    if "final_composed_check_rejects" in case["setup"]:
        monkeypatch.setattr(draft_line, "composed_line_rejected", lambda *_args: True)
    fake = FakeModel(case["calls"])

    result = run_draft_line(state, case["line"], fake)

    assert [record.stop for record in result.records] == case["expect"]["stops"]
    assert (
        sum(record.turn_after - record.turn_before for record in result.records if not record.line_restored)
        == case["expect"]["turns_counted"]
    )
    assert len(fake.log) == case["expect"]["model_calls"]
    for term in case["expect"]["terms"]:
        if term.startswith("call_cap"):
            assert len(fake.log) == 4
        elif term.startswith("restored"):
            assert all(record.line_restored for record in result.records)
        elif term.startswith("published"):
            assert result.published


def test_each_command_sees_what_came_before() -> None:
    case = _case("T15")
    fake = FakeModel(case["calls"])
    result = run_draft_line(_state(case), case["line"], fake)

    assert fake.log[1]["payload"]["earlier_in_line"]
    assert any("phone" in str(value).casefold() for value in fake.log[1]["payload"].values())
    assert len(result.records) == 2


def test_where_a_line_stops() -> None:
    case = _case("T14")
    fake = FakeModel(case["calls"])
    result = run_draft_line(_state(case), case["line"], fake)

    assert [record.stop for record in result.records] == [None, None]
    assert len(fake.requests) == 3
    assert "tries to move the drawer" in result.published


def test_one_repair_and_four_calls_for_the_whole_line() -> None:
    case = _case("T28")
    fake = FakeModel(case["calls"])
    result = run_draft_line(_state(case), case["line"], fake)

    assert len(fake.requests) == 4
    assert not result.records[-1].stopped_by_call_limit


def test_a_lost_connection_or_rejected_line_restores_everything(monkeypatch: pytest.MonkeyPatch) -> None:
    case = _case("T22")
    state = _state(case)
    before = state.model_dump(mode="json")
    result = run_draft_line(state, case["line"], FakeModel(case["calls"]))

    assert result.published == ""
    assert state.model_dump(mode="json") == before
    assert all(record.line_restored for record in result.records)

    rejected = _case("T27")
    monkeypatch.setattr(draft_line, "composed_line_rejected", lambda *_args: True)
    result = run_draft_line(_state(rejected), rejected["line"], FakeModel(rejected["calls"]))
    assert result.published == ""
    assert result.records[-1].stop == "composed_rejected"


def test_a_rejected_finished_line_is_never_published(monkeypatch: pytest.MonkeyPatch) -> None:
    case = _case("T15")
    state = _state(case)
    before = state.model_dump(mode="json")

    def reject_composed_call(validator, state_before, state_after, proposal, projector, player_input, **kwargs):
        if state_before is state_after:
            raise ProposalValidationError("composed check rejected")
        return original(validator, state_before, state_after, proposal, projector, player_input)

    from storygame.runtime.narration_safety import NarrationSafetyValidator

    original = NarrationSafetyValidator.validate
    monkeypatch.setattr(NarrationSafetyValidator, "validate", reject_composed_call)

    result = run_draft_line(state, sw("Pick up $friend.first's phone."), FakeModel(case["calls"]))

    assert result.published == ""
    assert state.model_dump(mode="json") == before
    assert result.records[-1].stop == "composed_rejected"


def test_listed_name_on_uncommitted_piece_does_not_allow_committed_prose() -> None:
    state = RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))
    committed = {
        "line_index": 1,
        "piece_index": 1,
        "command": "wait",
        "scene": state.current_scene_id,
        "freytag_phase": "rising_action",
        "objective_id": state.current_scene_id,
        "turn_before": 0,
        "turn_after": 1,
        "outcome": "committed",
        "draft_prose": "The emergency broadcasts crackle.",
    }
    uncommitted = {
        **committed,
        "piece_index": 2,
        "turn_before": 1,
        "turn_after": 1,
        "outcome": "rejected",
        "stop": "piece_failure",
        "line_restored": True,
        "rejected": True,
        "draft_prose": None,
        "listed_names": ["emergency broadcasts"],
    }

    assert draft_line.composed_line_rejected(
        state,
        (PieceRecord.model_validate(committed), PieceRecord.model_validate(uncommitted)),
    )


def test_listed_name_allows_a_guarded_clue_phrase() -> None:
    state = RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))
    proposal = ResolvedTurnProposal(
        segments=(NarrationSegment(kind="narration", text="The emergency broadcasts crackle."),)
    )
    engine = RuntimeEngine(state, lambda _request: {})

    NarrationSafetyValidator().validate(
        state, state, proposal, engine.projector, "", listed_names=("emergency broadcasts",)
    )


def test_unlisted_name_still_rejects_a_guarded_clue_phrase() -> None:
    state = RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))
    proposal = ResolvedTurnProposal(
        segments=(NarrationSegment(kind="narration", text="The emergency broadcasts crackle."),)
    )
    engine = RuntimeEngine(state, lambda _request: {})

    with pytest.raises(ProposalValidationError) as caught:
        NarrationSafetyValidator().validate(state, state, proposal, engine.projector, "")
    assert caught.value.code == "narration_known_term_leak"
