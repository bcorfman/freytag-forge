from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from storygame.runtime import draft_line
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_pending import resolve_draft_warning
from storygame.runtime.draft_scorer import score_line
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.persistence import RuntimeStateSqliteStore
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw, sw_data

ROOT = Path(__file__).parents[1]
CASES = {case["id"]: case for case in sw_data(json.loads((ROOT / "tests/fixtures/draft_turn/cases.json").read_text()))}


def _state(case: dict) -> RuntimeState:
    state = RuntimeState.bootstrap(load_story_package(ROOT / "data/stories" / case["story"]))
    if "K3X" in case["setup"]:
        for predicate in ("friend_warning_known", "key_evidence_recovered"):
            state.facts.assert_fact(Fact(predicate=predicate, subject="story", value="true"))
        for subject in ("k_sl_1a_b_r0", "k_sl_1a_b_r2"):
            state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject=subject, value="true"))
        world = world_for(state.package, state.facts)
        protagonist = state.package.world.protagonist_id
        world.set_status("friend_phone", "destroyed")
        world.reveal("key_evidence")
        world.move("key_evidence", protagonist, by=protagonist)
    return state


def _score(case_id: str, monkeypatch: pytest.MonkeyPatch):
    case = CASES[case_id]
    state = _state(case)
    before = RuntimeStateSqliteStore._payload(state)
    if "final_composed_check_rejects" in case["setup"]:
        monkeypatch.setattr(draft_line, "composed_line_rejected", lambda *_args: True)
    fake = FakeModel(case["calls"])
    result = run_draft_line(state, case["line"], fake)
    snapshots = {"line": before, "piece:1": before, "after": RuntimeStateSqliteStore._payload(state)}
    if case_id == "T17":
        piece_state = deepcopy(_state(case))
        run_draft_line(piece_state, case["pieces"][0], FakeModel([case["calls"][0]]))
        snapshots["piece:2"] = RuntimeStateSqliteStore._payload(piece_state)
    kwargs = {}
    if case_id == "T18":
        answer = FakeModel(
            [
                {
                    "kind": "draft",
                    "piece": 1,
                    "reply": {
                        "prose": sw("$player.first pulls the drawer open."),
                        "attempt": {"about": ["drawer"], "relocates": []},
                        "clarify": [],
                        "additions": [],
                        "changes": [{"op": "state", "thing": "drawer", "value": "open", "by": sw("$player.first")}],
                        "commitments": [],
                        "discovery": None,
                    },
                }
            ]
        )
        answered_result = run_draft_line(state, "the drawer", answer, line_index=2)
        kwargs["answered"] = {
            "records": answered_result.records,
            "published": answered_result.published,
            "calls": answer.log,
        }
    if case_id == "T21":
        went_back = resolve_draft_warning(state, "go_back")
        snapshots["after"] = RuntimeStateSqliteStore._payload(state)
        kwargs["went_back"] = {"records": went_back.records, "published": went_back.published}
    return score_line(
        case,
        records=result.records,
        published=result.published,
        calls=fake.log,
        snapshots=snapshots,
        package=state.package,
        **kwargs,
    )


@pytest.mark.parametrize("case_id", ("T14", "T15", "T17", "T18", "T21", "T22", "T23", "T27", "T28"))
def test_every_line_case_scores_a_clean_pass(case_id: str, monkeypatch: pytest.MonkeyPatch) -> None:
    result = _score(case_id, monkeypatch)
    assert result.failed == (), (case_id, result.failed)
    assert result.unscored == (), (case_id, result.unscored)


def test_a_line_term_that_does_not_hold_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    case = CASES["T15"]
    state = _state(case)
    fake = FakeModel(case["calls"])
    result = run_draft_line(state, case["line"], fake)
    spoiled = score_line(
        {**case, "expect": {**case["expect"], "terms": ["piece_not_run(2)"]}},
        records=result.records,
        published=result.published,
        calls=fake.log,
        package=state.package,
    )
    assert spoiled.failed == (("piece_not_run(2)", "piece_ran"),)
