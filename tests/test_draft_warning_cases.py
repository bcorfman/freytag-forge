from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_pending import resolve_draft_warning
from storygame.runtime.draft_scorer import score_line
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.persistence import RuntimeStateSqliteStore
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw_data

ROOT = Path(__file__).parents[1]
CASES = {
    case["id"]: case
    for case in sw_data(json.loads((ROOT / "tests/fixtures/draft_turn/cases.json").read_text(encoding="utf-8")))
}


def _payload(state: RuntimeState) -> str:
    return RuntimeStateSqliteStore._payload(state)


def _state(case_id: str) -> RuntimeState:
    package = load_story_package(ROOT / "data/stories/continuity-initiative")
    if case_id == "T29":
        package = package.model_copy(
            update={"world": package.world.model_copy(update={"protected_entities": ("friend",)})}
        )
    state = RuntimeState.bootstrap(package)
    world = world_for(package, state.facts)
    if case_id in {"T19", "T20"}:
        for fact in (
            Fact(predicate="friend_warning_known", subject="story", value="true"),
            Fact(predicate="key_evidence_recovered", subject="story", value="true"),
            Fact(predicate="knowledge_narrated", subject="k_sl_1a_b_r0", value="true"),
            Fact(predicate="knowledge_narrated", subject="k_sl_1a_b_r2", value="true"),
        ):
            state.facts.assert_fact(fact)
        assert world.set_status("friend_phone", "destroyed").ok
        assert world.reveal("key_evidence").ok
        assert world.move("key_evidence", "player", by="player").ok
    else:
        assert world.move("friend", "kitchen", by="player").ok
    return state


def _score_case(case_id: str):
    case = CASES[case_id]
    state = _state(case_id)
    before = _payload(state)
    fake = FakeModel(case["calls"])
    held = run_draft_line(state, case["line"], fake, repair_used=True)
    pending = _payload(state)
    store = RuntimeStateSqliteStore(Path("/tmp") / f"draft-warning-{case_id}.sqlite")
    store.save(case_id, state)
    loaded_for_back = store.load(case_id, state.package)
    resolve_draft_warning(loaded_for_back, "go_back")
    after = _payload(loaded_for_back)
    loaded_for_continue = store.load(case_id, state.package)
    continued_result = resolve_draft_warning(loaded_for_continue, "continue")
    continued_snapshot = _payload(loaded_for_continue)
    snapshots = {
        "line": before,
        "piece:1": before,
        "pending": pending,
        "reloaded": pending,
        "after": after,
        "continued": continued_snapshot,
    }
    continued = {
        "records": continued_result.records,
        "published": continued_result.published,
        "calls": fake.log,
    }
    return score_line(
        case,
        records=held.records,
        published=held.published,
        calls=fake.log,
        snapshots=snapshots,
        package=state.package,
        continued=continued,
    )


def test_the_warning_cases_score_a_clean_pass() -> None:
    for case_id in ("T19", "T20", "T29"):
        score = _score_case(case_id)
        assert score.failed == (), (case_id, score.failed)
        assert score.unscored == (), (case_id, score.unscored)


def test_a_warning_term_that_does_not_hold_fails() -> None:
    case = CASES["T19"]
    state = _state("T19")
    fake = FakeModel(case["calls"])
    held = run_draft_line(state, case["line"], fake, repair_used=True)
    record = held.records[0].model_copy(update={"warning": held.records[0].warning.model_copy(update={"sources": []})})
    snapshots = {"pending": _payload(state), "continued": _payload(state), "after": _payload(state)}
    spoiled = score_line(
        {**case, "expect": {**case["expect"], "terms": ["warning(dependency, memory_card)", "pending"]}},
        records=[record],
        published=held.published,
        calls=fake.log,
        snapshots=snapshots,
        package=state.package,
    )
    assert spoiled.failed == (("warning(dependency, memory_card)", "warning_missing"),)

    spoiled_pending = score_line(
        {**case, "expect": {**case["expect"], "terms": ["pending"]}},
        records=held.records,
        published=held.published,
        calls=fake.log,
        snapshots={"pending": _payload(state).replace('"pending_draft":', '"pending_draft_broken":')},
        package=state.package,
    )
    assert spoiled_pending.failed == (("pending", "pending_missing"),)

    resolved_pending = sw_data(json.loads(_payload(state)))
    resolved_pending["pending_draft"]["record"]["warning"]["choice"] = "continue"
    resolved = score_line(
        {**case, "expect": {**case["expect"], "terms": ["pending"]}},
        records=held.records,
        published=held.published,
        calls=fake.log,
        snapshots={"pending": json.dumps(resolved_pending)},
        package=state.package,
    )
    assert resolved.failed == (("pending", "choice_recorded"),)

    answered_record = held.records[-1].model_copy(
        update={"warning": held.records[-1].warning.model_copy(update={"choice": "continue"})}
    )
    answered = score_line(
        {**case, "expect": {**case["expect"], "terms": ["pending"]}},
        records=[answered_record],
        published=held.published,
        calls=fake.log,
        snapshots={"pending": _payload(state)},
        package=state.package,
    )
    assert answered.failed == (("pending", "choice_recorded"),)

    continued = {"records": held.records, "published": "", "calls": fake.log}
    spoiled_continue = score_line(
        {**case, "expect": {**case["expect"], "terms": ["on_continue: candidate_prose_published"]}},
        records=held.records,
        published=held.published,
        calls=fake.log,
        snapshots={"continued": _payload(state)},
        package=state.package,
        continued=continued,
    )
    assert spoiled_continue.failed == (("on_continue: candidate_prose_published", "candidate_not_published"),)
