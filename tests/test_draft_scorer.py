from __future__ import annotations

import json
from pathlib import Path

import pytest

from factory.draft_scorer import Score, score_line
from storygame.runtime.draft_record import PieceRecord

ROOT = Path(__file__).parents[1]
CASES = {row["id"]: row for row in json.loads((ROOT / "tests/fixtures/draft_turn/cases.json").read_text())}
BAD = json.loads((ROOT / "tests/fixtures/draft_turn/scorer-bad-examples.json").read_text())


def record(**changes) -> PieceRecord:
    values = {
        "line_index": 1,
        "piece_index": 1,
        "command": "a command",
        "scene": "a scene",
        "freytag_phase": "rising",
        "objective_id": "objective",
        "turn_before": 0,
        "turn_after": 1,
        "outcome": "committed",
    }
    values.update(changes)
    return PieceRecord(**values)


def case(terms: list[str], *, stops: list[str | None] | None = None, turns: int = 1, calls: int = 0):
    return {"expect": {"stops": stops or [None], "turns_counted": turns, "model_calls": calls, "terms": terms}}


def score(terms, records=(), published="", calls=(), **kwargs):
    return score_line(case(terms, calls=len(calls)), records=records, published=published, calls=calls, **kwargs)


def assert_score(result: Score, *, failed=(), unscored=()):
    assert result.failed == tuple(failed)
    assert result.unscored == tuple(unscored)


def test_score_shape_and_verdicts():
    assert Score().verdict == "pass"
    assert Score(unscored=("unknown",)).verdict == "incomplete"
    assert Score(failed=(("stops", "stop_mismatch"),), unscored=("unknown",)).verdict == "fail"


def test_always_run_checks_are_exact():
    terms = ["stops", "turns_counted", "model_calls"]
    result = score_line(
        case(terms, stops=[None], turns=1, calls=1),
        records=[record(stop="fixed", outcome="noncommitted", turn_after=0)],
        published="",
        calls=[{"kind": "draft", "piece": 9, "usable": False}, {"kind": "review", "piece": 1, "usable": True}],
    )
    assert_score(
        result,
        failed=(
            ("stops", "stop_mismatch"),
            ("turns_counted", "turn_count"),
            ("model_calls", "call_count"),
            ("model_calls", "unrecorded_calls"),
        ),
    )


@pytest.mark.parametrize(
    ("terms", "records", "published", "kwargs", "failed", "unscored"),
    [
        (
            ["reveal(card)"],
            [record(discovery={"requested": "h", "verdict": "yes", "granted": True}, deliveries=["card"])],
            "",
            {"handles": {"h": "card"}},
            (),
            (),
        ),
        (
            ["reveal(card)"],
            [record(discovery={"requested": "h", "verdict": "yes", "granted": True}, deliveries=[])],
            "",
            {"handles": {"h": "card"}},
            (("reveal(card)", "not_granted"),),
            (),
        ),
        (
            ["reveal(card)"],
            [
                record(
                    stop="fixed",
                    outcome="noncommitted",
                    turn_after=0,
                    discovery={"requested": "h", "verdict": "yes", "granted": True},
                )
            ],
            "",
            {"handles": {"h": "card"}},
            (("reveal(card)", "rejected_transaction"),),
            (),
        ),
        (["no_reveal(any)"], [record()], "", {}, (), ()),
        (
            ["no_reveal(card)"],
            [record(discovery={"requested": "h", "verdict": "no", "granted": False}, deliveries=[])],
            "",
            {"handles": {"h": "card"}},
            (),
            (),
        ),
        (
            ["no_reveal(card)"],
            [record(discovery={"requested": "h", "verdict": "yes", "granted": True}, deliveries=["card"])],
            "",
            {"handles": {"h": "card"}},
            (("no_reveal(card)", "revealed"),),
            (),
        ),
        (
            ["delivered_once(card)"],
            [record(deliveries=["card"])],
            "secret",
            {"delivery_texts": {"card": "secret"}},
            (),
            (),
        ),
        (
            ["delivered_once(card)"],
            [record(deliveries=["card"])],
            "secret secret",
            {"delivery_texts": {"card": "secret"}},
            (("delivered_once(card)", "delivery_count"),),
            (),
        ),
        (
            ["delivered_once(card)"],
            [record(deliveries=["card"])],
            "Secret",
            {"delivery_texts": {"card": "secret"}},
            (("delivered_once(card)", "delivery_count"),),
            (),
        ),
        (
            ["delivered_once(card)"],
            [record(deliveries=["card"]), record(piece_index=2, deliveries=["card"])],
            "secret",
            {"delivery_texts": {"card": "secret"}},
            (("delivered_once(card)", "delivery_count"),),
            (),
        ),
        (
            ["not_published(secret words)"],
            [record()],
            "visible secret words",
            {},
            (("not_published(secret words)", "published"),),
            (),
        ),
        (["nothing_published"], [record()], "", {}, (), ()),
        (["nothing_published"], [record()], "visible", {}, (("nothing_published", "published_text"),), ()),
        (["no_warning"], [record()], "", {}, (), ()),
        (
            ["no_warning"],
            [
                record(
                    stop="warning",
                    outcome="noncommitted",
                    turn_after=0,
                    game_break={},
                    warning={"sources": ["dependency"], "threatened_ids": ["x"]},
                )
            ],
            "",
            {},
            (("no_warning", "warning_raised"),),
            (),
        ),
        (
            ["repair(draft_conflict)"],
            [
                record(
                    repair={"attempted": True, "reasons": ["draft_conflict"], "repair_dropped": [], "flattened": False}
                )
            ],
            "",
            {},
            (),
            (),
        ),
        (["repair(draft_conflict)"], [record()], "", {}, (("repair(draft_conflict)", "repair_missing"),), ()),
        (
            ["repair_dropped(paper boat)"],
            [record(repair={"attempted": True, "reasons": [], "repair_dropped": ["paper boat"], "flattened": False})],
            "",
            {},
            (),
            (),
        ),
        (
            ["flattened"],
            [record(repair={"attempted": True, "reasons": [], "repair_dropped": [], "flattened": True})],
            "",
            {},
            (),
            (),
        ),
        (
            ["review_required(a, b)"],
            [
                record(
                    review={
                        "requested": True,
                        "required_because": ["a", "b"],
                        "answers_command": "yes",
                        "changes_match": "yes",
                        "conflicts": [],
                    }
                )
            ],
            "",
            {},
            (),
            (),
        ),
        (
            ["review_required(a, b)"],
            [
                record(
                    review={
                        "requested": True,
                        "required_because": ["a"],
                        "answers_command": "yes",
                        "changes_match": "yes",
                        "conflicts": [],
                    }
                )
            ],
            "",
            {},
            (("review_required(a, b)", "review_not_required"),),
            (),
        ),
        (
            ["promise_deadline_set"],
            [record(thread_events=[{"thread_id": "t", "event": "opened", "promiser": "p", "deadline_turn": 4}])],
            "",
            {},
            (),
            (),
        ),
        (
            ["promise_deadline_set"],
            [record(thread_events=[{"thread_id": "t", "event": "opened", "promiser": "p"}])],
            "",
            {},
            (("promise_deadline_set", "no_deadline"),),
            (),
        ),
        (
            ["counted_failure"],
            [record(stop="piece_failure", outcome="rejected", turn_after=0, rejected=True)],
            "",
            {},
            (),
            (),
        ),
        (["counted_failure"], [record()], "", {}, (("counted_failure", "not_counted_failure"),), ()),
        (["holder(card, player)", "reveal"], [record()], "", {}, (), ("holder(card, player)", "reveal")),
    ],
)
def test_supported_rules_and_unscored_terms(terms, records, published, kwargs, failed, unscored):
    expected = case(
        terms,
        stops=[record.stop for record in records],
        turns=sum(record.turn_after - record.turn_before for record in records if not record.line_restored),
        calls=0,
    )
    assert_score(
        score_line(expected, records=records, published=published, calls=[], **kwargs), failed=failed, unscored=unscored
    )


def test_accepted_filter_excludes_rejected_record_from_deliveries():
    terms = ["no_reveal(any)", "delivered_once(card)"]
    rejected = record(stop="fixed", outcome="noncommitted", turn_after=0, deliveries=["card"])
    expected = case(terms, stops=["fixed"], turns=0)
    assert_score(
        score_line(expected, records=[rejected], published="secret", calls=[], delivery_texts={"card": "secret"}),
        failed=(("delivered_once(card)", "delivery_count"),),
    )


def _call(kind: str, usable: bool = True, piece: int = 1) -> dict:
    return {"kind": kind, "piece": piece, "usable": usable}


def _t11_result():
    model_calls = [
        {"kind": "draft", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0},
        {"kind": "review", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0},
    ]
    records = [
        record(
            discovery={"requested": "h", "verdict": "yes", "granted": True},
            deliveries=["k_sl_1a_b_r0"],
            model_calls=model_calls,
        )
    ]
    return records, "A secret.", [_call("draft"), _call("review")]


def _t25_result():
    model_calls = [{"kind": "draft", "usable": False, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0}] * 2
    return (
        [record(stop="piece_failure", outcome="rejected", turn_after=0, rejected=True, model_calls=model_calls)],
        "",
        [
            _call("draft", False),
            _call("draft", False),
        ],
    )


def _t22_result():
    return (
        [
            record(
                line_restored=True,
                model_calls=[{"kind": "draft", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0}],
            ),
            record(
                piece_index=2,
                turn_before=1,
                turn_after=1,
                stop="infrastructure",
                outcome="noncommitted",
                line_restored=True,
                model_calls=[
                    {"kind": "draft", "usable": False, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0}
                ],
            ),
        ],
        "",
        [_call("draft"), _call("draft", False, piece=2)],
    )


def _t10_result():
    model_calls = [
        {"kind": "draft", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0},
        {"kind": "review", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0},
        {"kind": "draft", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0},
    ]
    return (
        [
            record(
                repair={"attempted": True, "reasons": ["draft_conflict"], "repair_dropped": [], "flattened": False},
                model_calls=model_calls,
            )
        ],
        "The deadbolt is still thrown.",
        [_call("draft"), _call("review"), _call("draft")],
    )


def _t24_result():
    model_calls = [
        {"kind": "draft", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0},
        {"kind": "draft", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0},
    ]
    return (
        [
            record(
                repair={
                    "attempted": True,
                    "reasons": ["undeclared_state"],
                    "repair_dropped": ["paper boat"],
                    "flattened": True,
                },
                model_calls=model_calls,
            )
        ],
        "",
        [_call("draft"), _call("draft")],
    )


def _t08_result():
    model_calls = [
        {"kind": "draft", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0},
        {"kind": "review", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0},
    ]
    return (
        [
            record(
                review={
                    "requested": True,
                    "required_because": ["new_person", "new_commitment"],
                    "answers_command": "yes",
                    "changes_match": "yes",
                    "conflicts": [],
                },
                thread_events=[
                    {"thread_id": "t", "event": "opened", "promiser": "delivery driver", "deadline_turn": 4}
                ],
                model_calls=model_calls,
            )
        ],
        "",
        [_call("draft"), _call("review")],
    )


def _unspoiled_for(bad_id: str):
    builders = {
        "B02": _t11_result,
        "B06": _t25_result,
        "B07": _t11_result,
        "B09": _t22_result,
        "B11": _t10_result,
        "B12": _t24_result,
        "B14": _t08_result,
    }
    records, published, calls = builders[bad_id]()
    kwargs = {}
    if bad_id in {"B02", "B07"}:
        kwargs = {"handles": {"h": "k_sl_1a_b_r0"}, "delivery_texts": {"k_sl_1a_b_r0": "A secret."}}
    return (records, published, calls, kwargs)


def _spoiled_from(bad_id: str, result):
    records, published, calls, kwargs = result
    if bad_id == "B02":
        records = [
            records[0].model_copy(
                update={
                    "stop": "piece_failure",
                    "outcome": "rejected",
                    "turn_after": 0,
                    "rejected": True,
                    "discovery": records[0].discovery.model_copy(update={"granted": False}),
                    "deliveries": [],
                }
            )
        ]
        published = ""
    elif bad_id == "B06":
        records = [records[0].model_copy(update={"model_calls": []})]
    elif bad_id == "B07":
        published = "A secret. A secret."
    elif bad_id == "B09":
        published = "Kristin picks up the phone."
    elif bad_id == "B11":
        values = records[0].model_dump()
        values.update(
            {
                "stop": "warning",
                "outcome": "noncommitted",
                "game_break": {},
                "warning": {"sources": ["dependency"], "threatened_ids": ["x"]},
            }
        )
        records = [PieceRecord.model_validate(values)]
    elif bad_id == "B12":
        values = records[0].model_dump()
        values["repair"] = {
            "attempted": True,
            "reasons": ["undeclared_state"],
            "repair_dropped": [],
            "flattened": False,
        }
        records = [PieceRecord.model_validate(values)]
    elif bad_id == "B14":
        records = [
            records[0].model_copy(
                update={"thread_events": [records[0].thread_events[0].model_copy(update={"deadline_turn": None})]}
            )
        ]
    return records, published, calls, kwargs


def test_bad_examples_have_unspoiled_and_spoiled_pairs():
    expected = {
        "B02": (
            "T11",
            (
                ("stops", "stop_mismatch"),
                ("turns_counted", "turn_count"),
                ("reveal(k_sl_1a_b_r0)", "rejected_transaction"),
                ("delivered_once(k_sl_1a_b_r0)", "delivery_count"),
            ),
            ("holder(Michelle's memory card, Kristin)", "review_saw_delivery"),
        ),
        "B06": (
            "T25",
            (("model_calls", "unrecorded_calls"),),
            ("nothing_changed", "fallback(names goal and one visible thing)"),
        ),
        "B07": (
            "T11",
            (("delivered_once(k_sl_1a_b_r0)", "delivery_count"),),
            ("holder(Michelle's memory card, Kristin)", "review_saw_delivery"),
        ),
        "B09": (
            "T22",
            (("nothing_published", "published_text"),),
            ("restored(line)", "not_holder(Michelle's phone, Kristin)"),
        ),
        "B11": ("T10", (("stops", "stop_mismatch"), ("no_warning", "warning_raised")), ()),
        "B12": (
            "T24",
            (("repair_dropped(paper boat)", "dropped_not_recorded"), ("flattened", "not_flattened")),
            ("not_created(paper boat)",),
        ),
        "B14": (
            "T08",
            (("promise_deadline_set", "no_deadline"),),
            (
                "created(delivery driver, character, outside the house)",
                "commitment(delivery driver, Kristin's truck)",
                "thread_open(delivery driver)",
                "knows_no_protected_secret(delivery driver)",
            ),
        ),
    }
    bad_rows = {row["id"]: row["of"] for row in BAD if row["id"] in expected}
    assert bad_rows == {bad_id: details[0] for bad_id, details in expected.items()}
    for bad_id, (case_id, failed, unscored) in expected.items():
        good_records, good_published, good_calls, good_kwargs = _unspoiled_for(bad_id)
        records, published, calls, kwargs = _spoiled_from(bad_id, _unspoiled_for(bad_id))
        good = score_line(
            CASES[case_id], records=good_records, published=good_published, calls=good_calls, **good_kwargs
        )
        assert good.failed == ()
        assert good.unscored == unscored
        assert good.verdict == ("incomplete" if unscored else "pass")
        spoiled = score_line(CASES[case_id], records=records, published=published, calls=calls, **kwargs)
        assert spoiled.failed == failed
        assert spoiled.unscored == unscored


@pytest.mark.parametrize(
    ("records", "kwargs", "failed"),
    [
        (
            [
                record(
                    line_restored=True,
                    discovery={"requested": "h", "verdict": "yes", "granted": True},
                    deliveries=["card"],
                )
            ],
            {"handles": {"h": "card"}},
            (("reveal(card)", "rejected_transaction"),),
        ),
        (
            [record(discovery={"requested": "h", "verdict": "no", "granted": False}, deliveries=["card"])],
            {"handles": {"h": "card"}},
            (("reveal(card)", "not_granted"),),
        ),
        (
            [record(discovery={"requested": "h", "verdict": "yes", "granted": True}, deliveries=["card"])],
            {"handles": {"h": "other"}},
            (("reveal(card)", "not_granted"),),
        ),
    ],
)
def test_s_must_not_grant_reveals_without_matching_accepted_discovery(records, kwargs, failed):
    expected = case(
        ["reveal(card)"],
        stops=[record.stop for record in records],
        turns=sum(r.turn_after - r.turn_before for r in records if not r.line_restored),
    )
    result = score_line(expected, records=records, published="", calls=[], **kwargs)
    assert_score(result, failed=failed)
    assert_score(
        score(
            ["reveal(card)"],
            records=[record(discovery={"requested": "h", "verdict": "yes", "granted": True}, deliveries=["card"])],
            handles={"h": "card"},
        )
    )


@pytest.mark.parametrize(
    ("term", "records", "failed"),
    [
        ("no_reveal(card)", [record(deliveries=["card"])], (("no_reveal(card)", "revealed"),)),
        (
            "no_reveal(card)",
            [record(discovery={"requested": "h", "verdict": "yes", "granted": True}, deliveries=[])],
            (("no_reveal(card)", "revealed"),),
        ),
        ("no_reveal(any)", [record(deliveries=["card"])], (("no_reveal(any)", "revealed"),)),
        (
            "no_reveal(any)",
            [record(discovery={"requested": "h", "verdict": "yes", "granted": True}, deliveries=[])],
            (("no_reveal(any)", "revealed"),),
        ),
    ],
)
def test_s_must_not_pass_no_reveal_when_delivery_or_grant_exists(term, records, failed):
    assert_score(score([term], records=records, handles={"h": "card"}), failed=failed)
    assert_score(score([term], records=[record()]))


def test_s_must_not_pass_delivered_once_without_delivery_text():
    assert_score(
        score(["delivered_once(card)"], records=[record(deliveries=["card"])]), unscored=("delivered_once(card)",)
    )
    assert_score(
        score(
            ["delivered_once(card)"],
            records=[record(deliveries=["card"])],
            delivery_texts={"card": "secret"},
            published="secret",
        )
    )


def test_s_must_match_not_published_case_insensitively():
    assert_score(
        score(["not_published(Secret Words)"], published="a SECRET WORDS line", records=[record()]),
        failed=(("not_published(Secret Words)", "published"),),
    )
    assert_score(score(["not_published(Secret Words)"], published="a different line", records=[record()]))


def test_s_must_not_pass_no_warning_when_accepted_record_has_warning():
    warning = {"sources": ["dependency"], "threatened_ids": []}
    assert_score(score(["no_warning"], records=[record(warning=warning)]), failed=(("no_warning", "warning_raised"),))
    assert_score(score(["no_warning"], records=[record()]))


@pytest.mark.parametrize(
    ("repair", "expected"),
    [
        (
            {"attempted": False, "reasons": ["draft_conflict"], "repair_dropped": [], "flattened": False},
            (("repair(draft_conflict)", "repair_missing"),),
        ),
        (
            {"attempted": True, "reasons": ["other"], "repair_dropped": [], "flattened": False},
            (("repair(draft_conflict)", "repair_missing"),),
        ),
    ],
)
def test_s_must_not_count_unattempted_or_wrong_repairs(repair, expected):
    assert_score(score(["repair(draft_conflict)"], records=[record(repair=repair)]), failed=expected)
    assert_score(
        score(
            ["repair(draft_conflict)"],
            records=[
                record(
                    repair={"attempted": True, "reasons": ["draft_conflict"], "repair_dropped": [], "flattened": False}
                )
            ],
        )
    )


def test_s_must_not_satisfy_review_required_without_requested_review():
    review = {
        "requested": False,
        "required_because": ["a"],
        "answers_command": None,
        "changes_match": None,
        "conflicts": [],
    }
    assert_score(
        score(["review_required(a)"], records=[record(review=review)]),
        failed=(("review_required(a)", "review_not_required"),),
    )
    review["requested"] = True
    assert_score(score(["review_required(a)"], records=[record(review=review)]))


@pytest.mark.parametrize(
    ("records", "expected"),
    [
        ([record()], (("promise_deadline_set", "no_deadline"),)),
        (
            [
                record(
                    thread_events=[
                        {"thread_id": "a", "event": "opened", "promiser": "p", "deadline_turn": 4},
                        {"thread_id": "b", "event": "opened", "promiser": "q"},
                    ]
                )
            ],
            (("promise_deadline_set", "no_deadline"),),
        ),
        (
            [
                record(
                    thread_events=[
                        {"thread_id": "a", "event": "opened", "promiser": "p", "deadline_turn": 4},
                        {"thread_id": "b", "event": "opened", "deadline_turn": None},
                    ]
                )
            ],
            (),
        ),
        (
            [
                record(
                    stop="fixed",
                    outcome="noncommitted",
                    turn_after=0,
                    thread_events=[{"thread_id": "a", "event": "opened", "promiser": "p", "deadline_turn": 4}],
                )
            ],
            (("promise_deadline_set", "no_deadline"),),
        ),
    ],
)
def test_s_must_require_an_accepted_promised_deadline(records, expected):
    expected_case = case(
        ["promise_deadline_set"],
        stops=[record.stop for record in records],
        turns=sum(record.turn_after - record.turn_before for record in records if not record.line_restored),
    )
    assert_score(score_line(expected_case, records=records, published="", calls=[]), failed=expected)
    assert_score(
        score(
            ["promise_deadline_set"],
            records=[
                record(thread_events=[{"thread_id": "a", "event": "opened", "promiser": "p", "deadline_turn": 4}])
            ],
        )
    )


def test_s_must_not_count_other_stops_as_counted_failure():
    other_stop = record(stop="fixed", outcome="noncommitted", turn_after=0)
    records = [other_stop]
    expected = case(["counted_failure"], stops=["fixed"], turns=0)
    assert_score(
        score_line(expected, records=records, published="", calls=[]),
        failed=(("counted_failure", "not_counted_failure"),),
    )
    records = [record(stop="piece_failure", outcome="rejected", rejected=True, turn_after=0)]
    expected = case(["counted_failure"], stops=["piece_failure"], turns=0)
    assert_score(score_line(expected, records=records, published="", calls=[]))
