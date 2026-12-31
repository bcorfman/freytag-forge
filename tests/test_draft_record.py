from __future__ import annotations

from copy import deepcopy

import pytest
from pydantic import ValidationError

from storygame.runtime.draft_record import PieceRecord, _Change, classifier_run
from storygame.runtime.outcome_contract import classify_run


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
        "request_trimmed",
        "listed_names",
        "branch_id",
        "stop",
        "line_restored",
        "rejected",
        "game_break",
        "committed_facts",
        "grounding_ids",
        "null_grounding_ids",
        "candidates_offered",
        "offered",
        "pressure_event",
        "npc_move",
        "story_complete",
        "recovery",
        "transition_cause",
        "text",
        "ending_latched",
        "matched_candidate",
        "about_ids",
        "commitments",
        "objective_changed",
        "raw_replies",
        "parsed_reply",
        "refusals",
        "additions",
        "denied_additions",
        "changes",
        "dropped_moves",
        "dropped_changes",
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
        "draft_prose_published",
        "pressure_moment_sent",
        "pressure_moment_source",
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
    "change",
    [
        {"op": "state", "thing": "t", "by": "b", "value": "closed", "engine_added": True},
        {"op": "damage", "thing": "t", "by": "b", "value": "destroyed", "engine_added": True},
        {"op": "state", "thing": "t", "by": "b", "value": "open", "engine_added": "true"},
    ],
)
def test_engine_added_is_strict_and_only_open_state(change):
    expect_invalid(changes=[change])


def test_engine_added_move_is_valid():
    change = _Change(op="place", thing="t", by="b", to="p", engine_added=True)

    assert change.engine_added is True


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
        }
    )


def test_warning_load_ignores_removed_branch_objective_id():
    record = PieceRecord.model_validate(
        base(
            stop="warning",
            outcome="noncommitted",
            game_break={},
            warning={
                "sources": ["dependency"],
                "threatened_ids": [],
                "branch_objective_id": None,
            },
        )
    )

    assert not hasattr(record.warning, "branch_objective_id")


def test_refusal_fields_are_a_strict_list_of_strings():
    assert PieceRecord(**base(refusals=[{"step": 5, "code": "bad", "fields": ["clarify"]}])).refusals[0].fields == [
        "clarify"
    ]
    expect_invalid(refusals=[{"step": 5, "code": "bad", "fields": ("clarify",)}])
    expect_invalid(refusals=[{"step": 5, "code": "bad", "fields": [1]}])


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
            {
                "op": "set",
                "thing": "t",
                "by": "b",
                "to": None,
                "value": None,
                "under": False,
                "axis": None,
                "previous": None,
                "previous_under": False,
            },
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


@pytest.mark.parametrize(
    "overrides",
    [
        {"turn_before": -1},
        {"turn_after": -1},
        {"quiet_count": -1},
        {"stall_count": -1},
        {"model_calls": [{"kind": "draft", "usable": True, "input_tokens": -1, "output_tokens": 0, "latency_ms": 0}]},
        {"model_calls": [{"kind": "draft", "usable": True, "input_tokens": 0, "output_tokens": -1, "latency_ms": 0}]},
        {"model_calls": [{"kind": "draft", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": -1}]},
        {"refusals": [{"step": 15, "code": "bad"}]},
    ],
)
def test_e0_must_not_accept_negative_counters_or_late_refusals(overrides):
    expect_invalid(**overrides)


@pytest.mark.parametrize(
    ("overrides", "valid"),
    [
        ({"outcome": "other"}, {"outcome": "committed"}),
        ({"pressure_source": "other", "pressure_event": True}, {"pressure_source": "clock"}),
        ({"progress_kind": "other", "progress": True}, {"progress_kind": "reveal"}),
        (
            {"thread_events": [{"thread_id": "t", "event": "other"}]},
            {"thread_events": [{"thread_id": "t", "event": "opened"}]},
        ),
        (
            {"discovery": {"requested": "h", "verdict": "other", "granted": False}},
            {"discovery": {"requested": "h", "verdict": "no", "granted": False}},
        ),
        (
            {
                "review": {
                    "requested": True,
                    "required_because": [],
                    "answers_command": "other",
                    "changes_match": None,
                    "conflicts": [],
                }
            },
            {
                "review": {
                    "requested": True,
                    "required_because": [],
                    "answers_command": "yes",
                    "changes_match": None,
                    "conflicts": [],
                }
            },
        ),
        (
            {
                "review": {
                    "requested": True,
                    "required_because": [],
                    "answers_command": None,
                    "changes_match": "other",
                    "conflicts": [],
                }
            },
            {
                "review": {
                    "requested": True,
                    "required_because": [],
                    "answers_command": None,
                    "changes_match": "no",
                    "conflicts": [],
                }
            },
        ),
        (
            {
                "review": {
                    "requested": True,
                    "required_because": [],
                    "answers_command": None,
                    "changes_match": None,
                    "conflicts": [{"caused_by": "other", "fact": "f", "uncertain": False}],
                }
            },
            {
                "review": {
                    "requested": True,
                    "required_because": [],
                    "answers_command": None,
                    "changes_match": None,
                    "conflicts": [{"caused_by": "draft", "fact": "f", "uncertain": False}],
                }
            },
        ),
        (
            {"warning": {"sources": ["other"], "threatened_ids": []}},
            {"warning": {"sources": ["dependency"], "threatened_ids": []}},
        ),
        (
            {
                "stop": "warning",
                "outcome": "noncommitted",
                "game_break": {},
                "warning": {"sources": ["dependency"], "threatened_ids": [], "choice": "other"},
            },
            {
                "stop": "warning",
                "outcome": "noncommitted",
                "game_break": {},
                "warning": {"sources": ["dependency"], "threatened_ids": [], "choice": "continue"},
            },
        ),
        (
            {
                "model_calls": [
                    {"kind": "other", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0}
                ]
            },
            {
                "model_calls": [
                    {"kind": "draft", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0}
                ]
            },
        ),
    ],
)
def test_e0_must_not_accept_values_outside_allowed_sets(overrides, valid):
    expect_invalid(**overrides)
    assert PieceRecord(**base(**valid))


def test_e0_must_not_accept_near_miss_without_opportunity():
    expect_invalid(cues=[{"kind": "near_miss", "entity_id": "entity"}])
    assert PieceRecord(**base(cues=[{"kind": "near_miss", "entity_id": "entity", "opportunity_id": "opportunity"}]))


@pytest.mark.parametrize(
    "overrides",
    [
        {"stop": "piece_failure", "outcome": "committed", "rejected": True, "turn_after": 0},
        {"stop": "piece_failure", "outcome": "rejected", "rejected": False, "turn_after": 0},
    ],
)
def test_e0_must_not_accept_malformed_piece_failures(overrides):
    expect_invalid(**overrides)
    assert PieceRecord(**base(stop="piece_failure", outcome="rejected", rejected=True, turn_after=0))


@pytest.mark.parametrize("stop", ["clarification", "fixed", "infrastructure", "composed_rejected"])
def test_e0_must_not_accept_free_stops_with_wrong_outcome_or_facts(stop):
    expect_invalid(stop=stop, outcome="committed")
    expect_invalid(stop=stop, outcome="noncommitted", committed_facts=["fact"])
    assert PieceRecord(**base(stop=stop, outcome="noncommitted", turn_after=0))


def test_e0_must_not_accept_warning_without_game_break_or_warning():
    warning = {"sources": ["dependency"], "threatened_ids": []}
    kwargs = {"stop": "warning", "outcome": "committed", "turn_before": 10, "turn_after": 99}
    expect_invalid(**kwargs, warning=warning)
    expect_invalid(**kwargs, game_break={})
    assert PieceRecord(**base(**kwargs, game_break={}, warning=warning))


@pytest.mark.parametrize("overrides", [{"rejected": True}, {"stopped_by_call_limit": True}])
def test_e0_must_not_accept_failure_flags_on_non_failures(overrides):
    expect_invalid(**overrides)
    assert PieceRecord(
        **base(stop="piece_failure", outcome="rejected", rejected=True, stopped_by_call_limit=True, turn_after=0)
    )


def test_e0_must_not_classify_line_restored_records():
    record = PieceRecord(**base(line_restored=True))
    assert classifier_run([record])["turns"] == []


@pytest.mark.parametrize("field", ["turn_before", "turn_after"])
def test_e0_must_not_accept_negative_turns_on_a_warning_stop(field):
    warning = {"sources": ["dependency"], "threatened_ids": []}
    valid = base(stop="warning", outcome="noncommitted", turn_before=0, turn_after=0, game_break={}, warning=warning)
    assert PieceRecord(**valid)
    invalid = dict(valid, **{field: -1})
    expect_invalid(**invalid)


def test_e0_must_not_accept_an_outcome_outside_the_allowed_set_on_a_warning_stop():
    warning = {"sources": ["dependency"], "threatened_ids": []}
    valid = base(stop="warning", outcome="noncommitted", turn_before=0, turn_after=0, game_break={}, warning=warning)
    assert PieceRecord(**valid)
    expect_invalid(**dict(valid, outcome="other"))


def test_e0_must_not_accept_a_free_stop_with_a_committing_outcome():
    valid = base(stop="clarification", outcome="noncommitted", turn_before=0, turn_after=0)
    assert PieceRecord(**valid)
    expect_invalid(**dict(valid, outcome="committed"))


def test_e0_must_not_accept_committed_facts_on_a_free_stop():
    valid = base(stop="clarification", outcome="noncommitted", turn_before=0, turn_after=0)
    assert PieceRecord(**valid)
    expect_invalid(**dict(valid, committed_facts=["fact"]))


@pytest.mark.parametrize(
    ("invalid", "valid"),
    [
        (
            {"commitments": [{"kind": "other", "by": "actor", "to": None, "about": ["topic"]}]},
            {"commitments": [{"kind": "promise", "by": "actor", "to": None, "about": ["topic"]}]},
        ),
        (
            {"commitments": [{"by": "actor", "to": None, "about": ["topic"]}]},
            {"commitments": [{"kind": "promise", "by": "actor", "to": None, "about": ["topic"]}]},
        ),
        (
            {"commitments": [{"kind": "promise", "to": None, "about": ["topic"]}]},
            {"commitments": [{"kind": "promise", "by": "actor", "to": None, "about": ["topic"]}]},
        ),
        (
            {"commitments": [{"kind": "promise", "by": "actor", "to": None}]},
            {"commitments": [{"kind": "promise", "by": "actor", "to": None, "about": ["topic"]}]},
        ),
        (
            {"commitments": [{"kind": "promise", "by": 1, "to": None, "about": ["topic"]}]},
            {"commitments": [{"kind": "promise", "by": "actor", "to": None, "about": ["topic"]}]},
        ),
        (
            {"commitments": [{"kind": "promise", "by": "actor", "to": 1, "about": ["topic"]}]},
            {"commitments": [{"kind": "promise", "by": "actor", "to": None, "about": ["topic"]}]},
        ),
        (
            {"commitments": [{"kind": "promise", "by": "actor", "to": None, "about": "topic"}]},
            {"commitments": [{"kind": "promise", "by": "actor", "to": None, "about": ["topic"]}]},
        ),
        (
            {"commitments": [{"kind": "promise", "by": "actor", "to": None, "about": [1]}]},
            {"commitments": [{"kind": "promise", "by": "actor", "to": None, "about": ["topic"]}]},
        ),
        ({"about_ids": "id"}, {"about_ids": ["id"]}),
        ({"about_ids": [1]}, {"about_ids": ["id"]}),
        ({"objective_changed": "yes"}, {"objective_changed": True}),
        (
            {"changes": [{"op": "set", "thing": "thing", "by": "actor", "previous_under": "yes"}]},
            {"changes": [{"op": "set", "thing": "thing", "by": "actor", "previous_under": False}]},
        ),
        (
            {"changes": [{"op": "set", "thing": "thing", "by": "actor", "axis": 1}]},
            {"changes": [{"op": "set", "thing": "thing", "by": "actor", "axis": None}]},
        ),
        (
            {"changes": [{"op": "set", "thing": "thing", "by": "actor", "previous": 1}]},
            {"changes": [{"op": "set", "thing": "thing", "by": "actor", "previous": None}]},
        ),
    ],
)
def test_e0_must_not_accept_invalid_commitment_about_or_change_fields(invalid, valid):
    expect_invalid(**invalid)
    assert PieceRecord(**base(**valid))
