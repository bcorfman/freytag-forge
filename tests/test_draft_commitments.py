from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_scorer import score_line
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.persistence import RuntimeStateSqliteStore
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw, sw_data

ROOT = Path(__file__).parents[1]
CASES = {case["id"]: case for case in sw_data(json.loads((ROOT / "tests/fixtures/draft_turn/cases.json").read_text()))}


def _state() -> RuntimeState:
    return RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))


def payload(state: RuntimeState) -> str:
    value = sw_data(json.loads(RuntimeStateSqliteStore._payload(state)))
    value.pop("draft_log", None)
    return json.dumps(value, sort_keys=True)


def _reply(**changes):
    value = {
        "prose": sw("$player.first studies the back door."),
        "attempt": {"about": ["back door"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
    value.update(changes)
    return value


def test_a_promise_is_reviewed_and_stored(tmp_path: Path):
    state = _state()
    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": _reply(
                    commitments=[
                        {
                            "kind": "promise",
                            "by": sw("$player.first"),
                            "to": sw("$player.first"),
                            "about": ["back door"],
                            "text": "I will check the door.",
                        }
                    ]
                ),
            },
            {
                "kind": "review",
                "piece": 1,
                "reply": {"answers_command": "yes", "changes_match": "yes", "discovery_met": None, "conflicts": []},
            },
        ]
    )
    result = run_draft_line(state, "Examine the back door.", fake)
    record = result.records[0]
    assert record.review.required_because == ["new_commitment"]
    assert len(record.commitments) == 1
    commitment = record.commitments[0]
    assert commitment.by == state.package.world.protagonist_id
    world = world_for(state.package, state.facts)
    assert world.commitments_about(commitment.by)[0].text == "I will check the door."
    store = RuntimeStateSqliteStore(tmp_path / "state.sqlite")
    store.save("session", state)
    loaded = store.load("session", state.package)
    assert [item.text for item in world_for(loaded.package, loaded.facts).commitments_about(commitment.by)] == [
        "I will check the door."
    ]


def test_one_bad_commitment_refuses_everything():
    state = _state()
    before = payload(state)
    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": _reply(
                    additions=[
                        {
                            "ref": "new1",
                            "name": "paper boat",
                            "kind": "thing",
                            "parent": sw("$player.first"),
                            "description": "A boat.",
                        }
                    ],
                    commitments=[
                        {"kind": "relationship", "by": sw("$player.first"), "about": ["missing thing"], "text": "No."}
                    ],
                ),
            }
        ]
    )
    result = run_draft_line(state, "Fold a boat.", fake, repair_used=True)
    assert result.records[0].refusals[0].code == "name_not_available"
    assert result.records[0].refusals[0].fields == ["commitments.0.about.0"]
    assert payload(state) == before


def test_a_new_person_may_promise_by_ref():
    state = _state()
    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": _reply(
                    additions=[
                        {
                            "ref": "new1",
                            "name": "courier",
                            "kind": "character",
                            "parent": "outside the house",
                            "description": "A courier.",
                            "role": "scenery",
                            "person": {"part": "A courier.", "motivation": "To deliver."},
                        }
                    ],
                    commitments=[
                        {
                            "kind": "promise",
                            "by": "new1",
                            "to": sw("$player.first"),
                            "about": ["back door"],
                            "text": "The courier will watch the door.",
                        }
                    ],
                ),
            },
            {
                "kind": "review",
                "piece": 1,
                "reply": {"answers_command": "yes", "changes_match": "yes", "discovery_met": None, "conflicts": []},
            },
        ]
    )
    result = run_draft_line(state, "Call to someone outside.", fake)
    assert result.records[0].commitments[0].by == result.records[0].additions[0].id


def test_draft_conflict_is_not_claimed_for_another_conflict():
    case = CASES["T10"]
    state = _state()
    calls = [*case["calls"]]
    calls[1] = {
        **calls[1],
        "reply": {
            **calls[1]["reply"],
            "conflicts": [
                {"caused_by": "command", "draft_words": "unmarked and open", "fact": "f1", "uncertain": False}
            ],
        },
    }
    fake = FakeModel(calls)
    result = run_draft_line(state, case["line"], fake)
    case = {**case, "expect": {**case["expect"], "terms": ["repair(draft_conflict)"]}}
    score = score_line(case, records=result.records, published=result.published, calls=fake.log, package=state.package)
    assert score.failed == (("repair(draft_conflict)", "repair_missing"),)


def test_fixture_commitment_cases_score():
    case = CASES["T08"]
    state = _state()
    fake = FakeModel(case["calls"])
    result = run_draft_line(state, case["line"], fake)
    record = result.records[0]
    assert record.review.required_because == ["new_person", "new_commitment"]
    assert record.commitments[0].by == record.additions[0].id

    case = CASES["T10"]
    state = _state()
    before = RuntimeStateSqliteStore._payload(state)
    fake = FakeModel(case["calls"])
    result = run_draft_line(state, case["line"], fake)
    score = score_line(
        case,
        records=result.records,
        published=result.published,
        calls=fake.log,
        package=state.package,
        snapshots={"line": before, "piece:1": before, "after": payload(state)},
    )
    assert score.verdict == "pass", score
