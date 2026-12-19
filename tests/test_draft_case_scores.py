from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_pending import resolve_draft_warning
from storygame.runtime.draft_scorer import Score, score_line
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.persistence import RuntimeStateSqliteStore
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import apply_world_effects, world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw_data

ROOT = Path(__file__).parents[1]
CASES = {row["id"]: row for row in sw_data(json.loads((ROOT / "tests/fixtures/draft_turn/cases.json").read_text()))}
CASES["T02"]["calls"][0]["reply"]["attempt"]["makes"] = ["paper boat"]


def _state(case: dict) -> RuntimeState:
    package = load_story_package(ROOT / "data/stories" / case["story"])
    if "protected_entities=[friend]" in case["setup"]:
        package = package.model_copy(
            update={"world": package.world.model_copy(update={"protected_entities": ("friend",)})}
        )
    state = RuntimeState.bootstrap(package)
    world = world_for(package, state.facts)
    setup = set(case["setup"])
    if "K2" in setup:
        state.active_event_ids.update({"SL-1A-E", "SL-1A-F"})
        for reveal_id in ("k_sl_1a_f_r1", "k_sl_1a_f_r3"):
            reveal = package.knowledge_indexes.by_id[reveal_id]
            for effect in reveal.establishes:
                state.facts.assert_fact(
                    Fact(predicate=effect.fact_id, subject="story", value=str(effect.value).lower())
                )
            state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject=reveal_id, value="true"))
            state.fired_event_ids.add(reveal.source.storylet_id)
    if "+patrol" in setup:
        state.facts.assert_fact(Fact(predicate="patrol_on_scene", subject="story", value="true"))
        state.facts.assert_fact(Fact(predicate="patrol_in_house", subject="story", value="true"))
        apply_world_effects(package, state.facts)
    if "friend_in_kitchen(test condition)" in setup:
        assert world.move("friend", "kitchen", by="player").ok
    if "two_things_share_alias(spare key)" in setup:
        for subject in ("friend_tea_mug", "back_door"):
            state.facts.assert_fact(Fact(predicate="wk_alias", subject=subject, value="spare key"))
        assert len(world_for(package, state.facts).matching_ids("spare key")) == 2
    if "K3X" in setup:
        for predicate in ("friend_warning_known", "key_evidence_recovered"):
            state.facts.assert_fact(Fact(predicate=predicate, subject="story", value="true"))
        for subject in ("k_sl_1a_b_r0", "k_sl_1a_b_r2"):
            state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject=subject, value="true"))
        world.set_status("friend_phone", "destroyed")
        world.reveal("key_evidence")
        world.move("key_evidence", "player", by="player")
    return state


def _delivery_texts(state: RuntimeState, case: dict) -> dict[str, str]:
    return {item.id: item.delivery_text for item in state.package.knowledge.knowledge if item.delivery_text}


def run_real_case(case_id: str, tmp_path: Path) -> dict:
    case = CASES[case_id]
    state = _state(case)
    snapshots: dict[str, str] = {}
    kwargs: dict = {}
    if case_id == "T03":
        prior = CASES["T02"]
        prior_result = run_draft_line(state, prior["line"], FakeModel(prior["calls"]))
        assert prior_result.records
        earlier = RuntimeStateSqliteStore._payload(state)
        snapshots["earlier:T02"] = earlier
        store = RuntimeStateSqliteStore(tmp_path / "draft-case-t03.sqlite")
        store.save("T03", state)
        state = store.load("T03", state.package)
        snapshots["reloaded"] = RuntimeStateSqliteStore._payload(state)
    else:
        snapshots["line"] = RuntimeStateSqliteStore._payload(state)
    before = snapshots.get("line", RuntimeStateSqliteStore._payload(state))
    model = FakeModel(case["calls"])
    result = run_draft_line(state, case["line"], model)
    snapshots["line"] = before
    snapshots["piece:1"] = before
    snapshots["after"] = RuntimeStateSqliteStore._payload(state)
    if case_id == "T17":
        piece_state = deepcopy(_state(case))
        first_model = FakeModel([case["calls"][0]])
        run_draft_line(piece_state, case["pieces"][0], first_model)
        snapshots["piece:2"] = RuntimeStateSqliteStore._payload(piece_state)
    if case_id == "T03":
        store = RuntimeStateSqliteStore(tmp_path / "draft-case-t03-after.sqlite")
        store.save("T03-after", state)
        reloaded = store.load("T03-after", state.package)
        snapshots["reloaded"] = RuntimeStateSqliteStore._payload(reloaded)
    if case_id == "T20":
        store = RuntimeStateSqliteStore(tmp_path / "draft-case-t20.sqlite")
        store.save("T20", state)
        loaded = store.load("T20", state.package)
        went_back = resolve_draft_warning(loaded, "go_back")
        snapshots["after"] = RuntimeStateSqliteStore._payload(loaded)
        kwargs["went_back"] = {"records": went_back.records}
    return {
        "case": case,
        "state": state,
        "records": result.records,
        "published": result.published,
        "calls": model.log,
        "snapshots": snapshots,
        "kwargs": kwargs,
        "delivery_texts": _delivery_texts(state, case),
    }


GOOD_CASES = ["T02", "T03", "T04", "T05", "T06", "T07", "T12", "T13", "T25", "T30", "T31"]


@pytest.mark.parametrize("case_id", GOOD_CASES)
def test_good_case_scores_clean(case_id: str, tmp_path: Path) -> None:
    run = run_real_case(case_id, tmp_path)
    result: Score = score_line(
        run["case"],
        records=run["records"],
        published=run["published"],
        calls=run["calls"],
        snapshots=run["snapshots"],
        package=run["state"].package,
        delivery_texts=run["delivery_texts"],
        **run["kwargs"],
    )
    assert result.failed == (), (case_id, result.failed)
    assert result.unscored == (), (case_id, result.unscored)
