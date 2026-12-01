from __future__ import annotations

import json
from pathlib import Path

import pytest

from factory.draft_fake_model import FakeModel
from storygame.runtime import draft_line
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import ProposalValidationError
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]
CASE_IDS = ("T14", "T15", "T17", "T21", "T22", "T23", "T27", "T28")


def _case(case_id: str) -> dict:
    cases = json.loads((ROOT / "tests/fixtures/draft_turn/cases.json").read_text())
    return next(case for case in cases if case["id"] == case_id)


def _state(case: dict) -> RuntimeState:
    state = RuntimeState.bootstrap(load_story_package(ROOT / "data/stories" / case["story"]))
    if "K3X" in case["setup"]:
        for predicate, subject in (
            ("josephine_warning_known", "josephine"),
            ("memory_card_recovered", "memory_card"),
        ):
            state.facts.assert_fact(Fact(predicate=predicate, subject=subject, value="true"))
        for subject in ("k_sl_1a_b_r0", "k_sl_1a_b_r2"):
            state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject=subject, value="true"))
        world = world_for(state.package, state.facts)
        protagonist = state.package.world.protagonist_id
        world.set_status("josephine_phone", "destroyed")
        world.reveal("memory_card")
        world.move("memory_card", protagonist, by=protagonist)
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

    assert [record.stop for record in result.records] == ["fixed"]
    assert len(fake.requests) == 1


def test_one_repair_and_four_calls_for_the_whole_line() -> None:
    case = _case("T28")
    fake = FakeModel(case["calls"])
    result = run_draft_line(_state(case), case["line"], fake)

    assert len(fake.requests) == 4
    assert result.records[-1].stopped_by_call_limit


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

    def reject_composed_call(
        validator, state_before, state_after, proposal, projector, player_input, allowed_guarded_mentions=()
    ):
        if state_before is state_after:
            raise ProposalValidationError("composed check rejected")
        return original(
            validator,
            state_before,
            state_after,
            proposal,
            projector,
            player_input,
            allowed_guarded_mentions,
        )

    from storygame.runtime.narration_safety import NarrationSafetyValidator

    original = NarrationSafetyValidator.validate
    monkeypatch.setattr(NarrationSafetyValidator, "validate", reject_composed_call)

    result = run_draft_line(state, "Pick up Josephine's phone.", FakeModel(case["calls"]))

    assert result.published == ""
    assert state.model_dump(mode="json") == before
    assert result.records[-1].stop == "composed_rejected"
