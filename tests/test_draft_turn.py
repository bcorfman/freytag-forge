from __future__ import annotations

import json
from pathlib import Path

import pytest

from factory.draft_fake_model import FakeModel
from storygame.runtime import draft_turn
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.persistence import RuntimeStateSqliteStore
from storygame.runtime.state import RuntimeState, RuntimeStateError
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]


def reply(prose: str = "Kristin studies the back door.", **overrides):
    value = {
        "prose": prose,
        "attempt": {"about": ["back door"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
    value.update(overrides)
    return value


def state_for(name: str = "continuity-initiative"):
    root = ROOT / "data" / "stories" / name
    if name == "lighthouse-keeper":
        root = ROOT / "tests" / "fixtures" / "stories" / name
    return RuntimeState.bootstrap(load_story_package(root))


def payload(state: RuntimeState) -> str:
    return RuntimeStateSqliteStore._payload(state)


def test_t01_end_to_end_scores_and_publishes():
    from factory.draft_scorer import score_line

    case = json.loads((ROOT / "tests/fixtures/draft_turn/cases.json").read_text())[0]
    state = state_for()
    line = payload(state)
    fake = FakeModel(case["calls"])
    result = run_draft_line(state, case["line"], fake)
    score = score_line(
        case,
        records=result.records,
        published=result.published,
        calls=fake.log,
        snapshots={"line": line, "piece:1": line, "after": payload(state)},
        package=state.package,
    )
    assert score.verdict == "pass"
    assert not score.failed and not score.unscored


@pytest.mark.parametrize(
    ("field", "step", "code"),
    [
        ("clarify", 5, "clarification_not_built"),
        ("additions", 7, "additions_not_built"),
        ("changes", 7, "changes_not_built"),
        ("commitments", 7, "commitments_not_built"),
    ],
)
def test_unbuilt_reply_fields_fail_without_mutating(field, step, code):
    state = state_for()
    before = payload(state)
    values = {
        "clarify": ["x", "y"],
        "additions": [{"ref": "new1", "name": "x", "kind": "thing", "parent": "back door", "description": "x"}],
        "changes": [{"op": "state", "thing": "back door", "by": "Kristin", "value": "open"}],
        "commitments": [{"kind": "relationship", "by": "Kristin", "about": ["back door"], "text": "x"}],
    }
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": reply(**{field: values[field]})}])
    result = run_draft_line(state, "Examine the back door.", fake)
    assert result.published == ""
    assert result.records[0].stop == "piece_failure"
    assert [item.model_dump(mode="json") for item in result.records[0].refusals] == [
        {"step": step, "code": code, "fields": [field]}
    ]
    assert payload(state) == before


def test_bad_json_reply_is_not_accepted():
    state = state_for()
    before = payload(state)
    fake = FakeModel([{"kind": "draft", "piece": 1, "raw": "not json"}])

    result = run_draft_line(state, "Examine the back door.", fake)

    assert len(result.records) == 1
    record = result.records[0]
    assert result.published == ""
    assert record.stop == "piece_failure"
    assert record.outcome == "rejected"
    assert record.refusals[0].step == 4
    assert record.refusals[0].code == "bad_json"
    assert record.refusals[0].fields == []
    assert record.parsed_reply is None
    assert record.draft_prose is None
    assert fake.log == [{"kind": "draft", "piece": 1, "usable": False}]
    assert payload(state) == before


def test_discovery_reply_is_not_accepted():
    state = state_for()
    before = payload(state)
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": reply(discovery="unknown-handle")}])

    result = run_draft_line(state, "Examine the back door.", fake)

    assert len(result.records) == 1
    record = result.records[0]
    assert result.published == ""
    assert record.stop == "piece_failure"
    assert record.outcome == "rejected"
    assert record.refusals[0].model_dump(mode="json") == {
        "step": 8,
        "code": "discovery_not_built",
        "fields": ["discovery"],
    }
    assert record.parsed_reply is None
    assert record.draft_prose is None
    assert fake.log == [{"kind": "draft", "piece": 1, "usable": True}]
    assert payload(state) == before


def test_compound_line_does_not_call_model():
    state = state_for()
    fake = FakeModel([])

    with pytest.raises(NotImplementedError):
        run_draft_line(state, "Examine the back door and open the drawer.", fake)

    assert fake.requests == []


def test_finished_story_does_not_call_model():
    state = state_for()
    state.story_complete = True
    fake = FakeModel([])

    with pytest.raises(RuntimeStateError):
        run_draft_line(state, "Examine the back door.", fake)

    assert fake.requests == []


def test_transport_error_is_restored_and_logged():
    state = state_for()
    before = payload(state)
    fake = FakeModel([{"kind": "error", "piece": 1, "error": "timeout"}])
    result = run_draft_line(state, "Examine the back door.", fake)
    record = result.records[0]
    assert result.published == "" and record.stop == "infrastructure"
    assert record.turn_before == record.turn_after and record.line_restored
    assert fake.log == [{"kind": "draft", "piece": 1, "usable": False}]
    assert payload(state) == before


def test_unsafe_hidden_prose_is_rejected():
    state = state_for()
    before = payload(state)
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": reply("Michelle's memory card lies here.")}])
    result = run_draft_line(state, "Examine the back door.", fake)
    record = result.records[0]
    assert result.published == "" and record.stop == "piece_failure"
    assert record.refusals[0].step == 10
    assert payload(state) == before


def test_caller_state_is_unchanged_during_model_call_and_nontransport_error_propagates():
    state = state_for()
    before = payload(state)

    def observe(request):
        assert payload(state) == before
        raise LookupError("model bug")

    with pytest.raises(LookupError):
        run_draft_line(state, "Examine the back door.", observe)
    assert payload(state) == before


def test_end_exception_does_not_publish(monkeypatch):
    state = state_for()
    before = payload(state)
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": reply()}])

    def fail(*_args, **_kwargs):
        raise RuntimeError("finish failed")

    monkeypatch.setattr(draft_turn.RuntimeEngine, "_complete_accepted_turn", fail)
    with pytest.raises(RuntimeError):
        run_draft_line(state, "Examine the back door.", fake)
    assert payload(state) == before


def test_compound_and_finished_story_do_not_call_model(monkeypatch):
    state = state_for()
    fake = FakeModel([])
    monkeypatch.setattr(draft_turn, "split_command", lambda _line: ["one", "two"])
    with pytest.raises(NotImplementedError):
        run_draft_line(state, "compound", fake)
    state = state_for()
    state.story_complete = True
    with pytest.raises(RuntimeStateError):
        run_draft_line(state, "anything", fake)
    assert fake.requests == []


def test_unknown_and_hidden_about_names_are_not_recorded():
    state = state_for()
    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(attempt={"about": ["not real", "Michelle's memory card"], "relocates": []}),
            }
        ]
    )
    result = run_draft_line(state, "Examine the back door.", fake)
    assert result.records[0].about_ids == []


def test_lighthouse_keeper_accepts_prose_only_piece():
    state = state_for("lighthouse-keeper")
    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply("Ada studies the sea chest.", attempt={"about": ["sea chest"], "relocates": []}),
            }
        ]
    )
    result = run_draft_line(state, "Open the sea chest.", fake)
    assert result.records[0].outcome == "committed"
    assert result.published == "Ada studies the sea chest."


def test_publishing_keeps_the_loaded_story_object():
    state = state_for()
    package = state.package
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": reply()}])

    result = run_draft_line(state, "Examine the back door.", fake)

    assert result.records[0].outcome == "committed"
    assert state.package is package
    assert state.turn_index == 1
