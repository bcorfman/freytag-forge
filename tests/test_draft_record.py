from __future__ import annotations

from copy import deepcopy

import pytest
from pydantic import ValidationError

from factory.outcome_contract import classify_run
from storygame.runtime.draft_record import PieceRecord, classifier_run


def base(**overrides):
    value = {
        "line_index": 1,
        "piece_index": 1,
        "command": "typed",
        "scene": "scene",
        "freytag_phase": "exposition",
        "objective_id": "objective",
        "turn_before": 0,
        "turn_after": 1,
        "outcome": "committed",
    }
    value.update(overrides)
    return value


def expect_invalid(**overrides):
    with pytest.raises(ValidationError):
        PieceRecord(**base(**overrides))


def test_all_record_fields_exist_and_round_trip_strictly():
    record = PieceRecord(**base())
    expected = {
        "line_index",
        "piece_index",
        "command",
        "scene",
        "freytag_phase",
        "objective_id",
        "turn_before",
        "turn_after",
        "outcome",
        "branch_id",
        "stop",
        "line_restored",
        "rejected",
        "game_break",
        "committed_facts",
        "grounding_ids",
        "null_grounding_ids",
        "candidates_offered",
        "pressure_event",
        "npc_move",
        "story_complete",
        "recovery",
        "transition_cause",
        "text",
        "ending_latched",
        "matched_candidate",
        "raw_replies",
        "parsed_reply",
        "refusals",
        "additions",
        "changes",
        "facts_added",
        "facts_removed",
        "quiet_count",
        "stall_count",
        "cues",
        "pressure_source",
        "npc_move_actor",
        "thread_events",
        "progress",
        "progress_kind",
        "fact_origins",
        "stopped_by_call_limit",
        "discovery",
        "review",
        "repair",
        "fallback",
        "warning",
        "off_route",
        "deliveries",
        "repeated_delivery",
        "witnesses",
        "tentpole_fired",
        "model_calls",
        "draft_prose",
    }
    assert set(record.model_fields) == expected, "the public record must expose every contract field"
    assert PieceRecord.model_validate_json(record.model_dump_json()) == record, "records must JSON round-trip"
    assert record.model_config["frozen"] is True, "records must be frozen"


@pytest.mark.parametrize(
    ("field", "value", "reason"),
    [
        ("line_index", 0, "line_index must be at least one"),
        ("piece_index", 0, "piece_index must be at least one"),
        ("turn_before", -1, "turn_before cannot be negative"),
        ("turn_after", -1, "turn_after cannot be negative"),
        ("outcome", "other", "outcome has three exact values"),
        ("stop", "other", "stop has exact engine values"),
        ("transition_cause", "other", "transition cause has exact values"),
        ("line_index", "3", "strict integers reject coercion"),
        ("committed_facts", "fact", "collection fields reject scalar strings"),
    ],
)
def test_field_rules(field, value, reason):
    expect_invalid(**{field: value})


def test_unknown_keys_are_forbidden():
    expect_invalid(unknown_key=True)


@pytest.mark.parametrize(
    ("overrides", "reason"),
    [
        ({"stop": None, "outcome": "rejected"}, "free records must commit"),
        ({"stop": None, "turn_after": 0}, "a counted turn advances exactly once"),
        ({"stop": "piece_failure", "outcome": "committed", "rejected": True}, "piece failure rejects"),
        ({"stop": "piece_failure", "outcome": "rejected", "rejected": False}, "piece failure marks rejected"),
        ({"stop": "piece_failure", "outcome": "rejected", "rejected": True, "turn_after": 1}, "failure restores turn"),
        ({"stop": "clarification", "outcome": "committed"}, "clarification is noncommitted"),
        ({"stop": "fixed", "outcome": "noncommitted", "committed_facts": ["x"]}, "fixed stop commits no facts"),
        ({"stop": "infrastructure", "outcome": "noncommitted", "turn_after": 1}, "infrastructure costs no turn"),
        ({"stop": "composed_rejected", "outcome": "noncommitted", "turn_after": 1}, "composed rejection costs no turn"),
        ({"stop": "warning", "outcome": "noncommitted"}, "warning requires both warning and game break"),
        ({"stop": "warning", "outcome": "noncommitted", "game_break": {}, "warning": {}}, "warning payload is typed"),
        (
            {"stop": "clarification", "outcome": "noncommitted", "stopped_by_call_limit": True},
            "call limit is a piece failure",
        ),
    ],
)
def test_consistency_rules(overrides, reason):
    expect_invalid(**overrides)


def test_nested_records_and_collection_items_are_strict_and_extra_forbidden():
    expect_invalid(recovery={"cost_committed": "yes", "cost_shown": False})
    expect_invalid(recovery={"cost_committed": False, "cost_shown": False, "extra": 1})
    assert PieceRecord(**base(refusals=[{"step": 1, "code": "bad"}])).refusals[0].code == "bad"
    expect_invalid(refusals=[{"step": 0, "code": "bad"}])
    assert PieceRecord(**base(cues=[{"kind": "pressure"}])).cues[0].kind == "pressure"
    expect_invalid(cues=[{"kind": "wrong"}])
    valid_model_call = {"kind": "draft", "usable": True, "input_tokens": 1, "output_tokens": 2, "latency_ms": 3}
    assert PieceRecord(**base(model_calls=[valid_model_call])).model_calls[0].kind == "draft"
    expect_invalid(
        model_calls=[{"kind": "draft", "usable": True, "input_tokens": "1", "output_tokens": 2, "latency_ms": 3}]
    )
    expect_invalid(
        warning={
            "sources": [],
            "threatened_ids": [],
            "by": None,
            "route_remained": None,
            "choice": None,
            "branch_objective_id": None,
        }
    )


@pytest.mark.parametrize(
    ("field", "entry", "entry_with_extra", "positional", "readback"),
    [
        (
            "refusals",
            {"step": 1, "code": "bad"},
            {"step": 1, "code": "bad", "extra": True},
            (1, "bad"),
            {"step": 1, "code": "bad"},
        ),
        (
            "additions",
            {"ref": "r", "id": "i", "kind": "k", "role": "r", "origin_turn": 1},
            {
                "ref": "r",
                "id": "i",
                "kind": "k",
                "role": "r",
                "origin_turn": 1,
                "extra": True,
            },
            ("r", "i", "k", "r", None, False, 1),
            {"ref": "r", "id": "i", "kind": "k", "role": "r", "points_to": None, "downgraded": False, "origin_turn": 1},
        ),
        (
            "changes",
            {"op": "set", "thing": "t", "by": "b"},
            {"op": "set", "thing": "t", "by": "b", "extra": True},
            ("set", "t", "b", None, None, False),
            {"op": "set", "thing": "t", "by": "b", "to": None, "value": None, "under": False},
        ),
        (
            "cues",
            {"kind": "pressure"},
            {"kind": "pressure", "extra": True},
            ("pressure", None, None, None),
            {"kind": "pressure", "thread_id": None, "entity_id": None, "opportunity_id": None},
        ),
        (
            "thread_events",
            {"thread_id": "thread", "event": "opened"},
            {"thread_id": "thread", "event": "opened", "extra": True},
            ("thread", "opened", None, None),
            {"thread_id": "thread", "event": "opened", "promiser": None, "deadline_turn": None},
        ),
        (
            "model_calls",
            {"kind": "draft", "usable": True, "input_tokens": 1, "output_tokens": 2, "latency_ms": 3},
            {"kind": "draft", "usable": True, "input_tokens": 1, "output_tokens": 2, "latency_ms": 3, "extra": True},
            ("draft", True, 1, 2, 3),
            {"kind": "draft", "usable": True, "input_tokens": 1, "output_tokens": 2, "latency_ms": 3},
        ),
        (
            "review",
            {
                "requested": True,
                "required_because": [],
                "answers_command": None,
                "changes_match": None,
                "conflicts": [{"caused_by": "draft", "fact": "f", "uncertain": False}],
            },
            {
                "requested": True,
                "required_because": [],
                "answers_command": None,
                "changes_match": None,
                "conflicts": [{"caused_by": "draft", "fact": "f", "uncertain": False, "extra": True}],
            },
            None,
            None,
        ),
    ],
)
def test_named_nested_records_are_strict_and_position_is_rejected(field, entry, entry_with_extra, positional, readback):
    if field == "review":
        valid = {"review": entry}
        invalid_extra = {"review": entry_with_extra}
        assert PieceRecord(**base(**valid)).review.model_dump() == entry
        with pytest.raises(ValidationError):
            PieceRecord(**base(**invalid_extra))
        with pytest.raises(ValidationError):
            PieceRecord(**base(review={**entry, "conflicts": [("draft", "f", False)]}))
        return

    assert PieceRecord(**base(**{field: [entry]})).model_dump()[field][0] == readback
    with pytest.raises(ValidationError):
        PieceRecord(**base(**{field: [entry_with_extra]}))
    with pytest.raises(ValidationError):
        PieceRecord(**base(**{field: [positional]}))


@pytest.mark.parametrize(
    ("cue", "valid"),
    [
        ({"kind": "pressure"}, True),
        ({"kind": "pressure", "thread_id": "thread", "entity_id": "entity", "opportunity_id": "opportunity"}, True),
        ({"kind": "goal", "entity_id": "entity"}, True),
        ({"kind": "closing", "thread_id": "thread"}, True),
        ({"kind": "remembered", "entity_id": "entity"}, True),
        ({"kind": "near_miss", "opportunity_id": "opportunity", "entity_id": "entity"}, True),
        ({"kind": "goal"}, False),
        ({"kind": "closing"}, False),
        ({"kind": "remembered"}, False),
        ({"kind": "near_miss", "opportunity_id": "opportunity"}, False),
    ],
)
def test_cue_kind_requires_only_its_declared_ids(cue, valid):
    if valid:
        assert PieceRecord(**base(cues=[cue])).cues[0].kind == cue["kind"]
    else:
        expect_invalid(cues=[cue])


def test_all_nested_record_kinds_round_trip_with_every_field_filled():
    record = PieceRecord(
        **base(
            refusals=[{"step": 1, "code": "bad"}],
            additions=[
                {
                    "ref": "ref",
                    "id": "id",
                    "kind": "kind",
                    "role": "role",
                    "points_to": "target",
                    "downgraded": True,
                    "origin_turn": 2,
                }
            ],
            changes=[{"op": "set", "thing": "thing", "by": "by", "to": "new", "value": "value", "under": True}],
            cues=[{"kind": "near_miss", "thread_id": "thread", "entity_id": "entity", "opportunity_id": "opportunity"}],
            thread_events=[{"thread_id": "thread", "event": "opened", "promiser": "promiser", "deadline_turn": 4}],
            model_calls=[{"kind": "review", "usable": True, "input_tokens": 1, "output_tokens": 2, "latency_ms": 3}],
            review={
                "requested": True,
                "required_because": ["reason"],
                "answers_command": "yes",
                "changes_match": "no",
                "conflicts": [{"caused_by": "command", "fact": "fact", "uncertain": True}],
            },
        )
    )
    assert PieceRecord.model_validate_json(record.model_dump_json()) == record


def test_classifier_view_is_plain_complete_and_does_not_mutate():
    records = [
        PieceRecord(**base(text="published", committed_facts=["fact"], grounding_ids=["g"])),
        PieceRecord(**base(piece_index=2, stop="clarification", outcome="noncommitted", turn_before=1, turn_after=1)),
        PieceRecord(
            **base(
                piece_index=3,
                stop="warning",
                outcome="noncommitted",
                game_break={"x": 1},
                warning={
                    "sources": ["dependency"],
                    "threatened_ids": [],
                    "by": None,
                    "route_remained": True,
                    "choice": "continue",
                    "branch_objective_id": None,
                },
            )
        ),
        PieceRecord(
            **base(piece_index=4, stop="piece_failure", outcome="rejected", rejected=True, turn_before=1, turn_after=1)
        ),
    ]
    before = deepcopy(records)
    result = classifier_run(records, entry_facts=("entry",))
    assert result["entry_facts"] == ["entry"]
    assert [turn["turn"] for turn in result["turns"]] == [1, 2, 3]
    assert all(type(turn) is dict for turn in result["turns"])
    assert set(result["turns"][0]) == {
        "turn",
        "outcome",
        "rejected",
        "game_break",
        "committed_facts",
        "grounding_ids",
        "null_grounding_ids",
        "candidates_offered",
        "pressure_event",
        "npc_move",
        "recovery",
        "transition_cause",
        "story_complete",
        "text",
        "ending_latched",
        "matched_candidate",
    }
    assert records == before, "classification must not mutate records"


def test_classifier_contract_examples():
    committed = PieceRecord(**base(committed_facts=["f"]))
    explored = PieceRecord(**base(piece_index=2, turn_before=1, turn_after=2, grounding_ids=["new"]))
    empty = [
        PieceRecord(**base(piece_index=i, turn_before=i - 1, turn_after=i, candidates_offered=["choice"]))
        for i in range(3, 6)
    ]
    failure = PieceRecord(
        **base(piece_index=6, stop="piece_failure", outcome="rejected", rejected=True, turn_before=5, turn_after=5)
    )
    view = classifier_run([committed, explored, *empty, failure])
    scene = {"reveal_ids": [], "pacing_window": 3}
    classified = classify_run(view, scene)
    assert classified["turns"][0]["action_outcome"] == "world_changed", "committed facts classify as world_changed"
    assert classified["turns"][1]["action_outcome"] == "explored", "new grounding classifies as explored"
    assert classified["status"] == "stuck", "empty candidate turns reach confirmed_stuck"
    assert classified["confirmed_stuck"] == [3, 4, 5], "piece failure is neutral to pacing"


def test_classifier_view_covers_telemetry_and_interleaved_free_stops():
    records = [
        PieceRecord(**base(stop="clarification", outcome="noncommitted", turn_before=1, turn_after=1)),
        PieceRecord(**base(piece_index=2, stop="fixed", outcome="noncommitted", turn_before=1, turn_after=1)),
        PieceRecord(**base(piece_index=3, stop="infrastructure", outcome="noncommitted", turn_before=1, turn_after=1)),
        PieceRecord(
            **base(piece_index=4, stop="composed_rejected", outcome="noncommitted", turn_before=1, turn_after=1)
        ),
        PieceRecord(
            **base(
                piece_index=5,
                stop="warning",
                outcome="noncommitted",
                game_break={"why": "x"},
                warning={
                    "sources": ["protected_list"],
                    "threatened_ids": ["id"],
                    "by": "actor",
                    "route_remained": False,
                    "choice": "go_back",
                    "branch_objective_id": "branch",
                },
            )
        ),
        PieceRecord(
            **base(piece_index=6, stop="piece_failure", outcome="rejected", rejected=True, turn_before=1, turn_after=1)
        ),
    ]
    view = classifier_run(records)
    result = classify_run(view, {"pacing_window": 2})
    assert all(turn["action_outcome"] != "unknown_telemetry" for turn in result["turns"]), (
        "free stops do not corrupt telemetry"
    )
    assert result["turns"][0]["action_outcome"] == "game_break", "warning is a game break"
