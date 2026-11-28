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


def test_bad_examples_are_copied_and_spoils_are_caught_exactly():
    expected = {
        "B02": (
            "T11",
            (
                ("stops", "stop_mismatch"),
                ("turns_counted", "turn_count"),
                ("reveal(k_sl_1a_b_r0)", "rejected_transaction"),
            ),
            ("holder(Michelle's memory card, Kristin)", "delivered_once(k_sl_1a_b_r0)", "review_saw_delivery"),
        ),
        "B06": (
            "T25",
            (("model_calls", "call_count"), ("model_calls", "unrecorded_calls")),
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
        "B11": ("T10", (("no_warning", "warning_raised"),), ()),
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
    assert {row["id"]: row["of"] for row in BAD if row["id"] in expected} == {
        key: value[0] for key, value in expected.items()
    }
    for bad_id, (case_id, failed, unscored) in expected.items():
        assert bad_id in {row["id"] for row in BAD}
        if bad_id == "B02":
            model_calls = [
                {"kind": "draft", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0},
                {"kind": "review", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0},
            ]
            records = [
                record(
                    stop="fixed",
                    outcome="noncommitted",
                    turn_after=0,
                    discovery={"requested": "h", "verdict": "yes", "granted": True},
                    model_calls=model_calls,
                )
            ]
            kwargs = {"handles": {"h": "k_sl_1a_b_r0"}}
            calls = [{"kind": "draft", "piece": 1, "usable": True}, {"kind": "review", "piece": 1, "usable": True}]
        elif bad_id == "B06":
            records = [
                record(
                    stop="piece_failure",
                    outcome="rejected",
                    turn_after=0,
                    rejected=True,
                    model_calls=[
                        {"kind": "draft", "usable": False, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0}
                    ]
                    * 2,
                )
            ]
            kwargs = {}
            calls = []
        elif bad_id == "B07":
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
            kwargs = {"handles": {"h": "k_sl_1a_b_r0"}, "delivery_texts": {"k_sl_1a_b_r0": "A secret."}}
            calls = [{"kind": "draft", "piece": 1, "usable": True}, {"kind": "review", "piece": 1, "usable": True}]
        elif bad_id == "B09":
            records = [
                record(
                    line_restored=True,
                    model_calls=[
                        {"kind": "draft", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0}
                    ],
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
            ]
            kwargs = {}
            calls = [{"kind": "draft", "piece": 1, "usable": True}, {"kind": "draft", "piece": 2, "usable": False}]
        elif bad_id == "B11":
            model_calls = [
                {"kind": "draft", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0},
                {"kind": "review", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0},
                {"kind": "draft", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0},
            ]
            records = [
                record(
                    warning={"sources": ["dependency"], "threatened_ids": ["x"]},
                    repair={"attempted": True, "reasons": ["draft_conflict"], "repair_dropped": [], "flattened": False},
                    model_calls=model_calls,
                )
            ]
            kwargs = {}
            calls = [
                {"kind": "draft", "piece": 1, "usable": True},
                {"kind": "review", "piece": 1, "usable": True},
                {"kind": "draft", "piece": 1, "usable": True},
            ]
        elif bad_id == "B12":
            model_calls = [
                {"kind": "draft", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0},
                {"kind": "draft", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0},
            ]
            records = [
                record(
                    repair={
                        "attempted": True,
                        "reasons": ["undeclared_state"],
                        "repair_dropped": [],
                        "flattened": False,
                    },
                    model_calls=model_calls,
                )
            ]
            kwargs = {}
            calls = [{"kind": "draft", "piece": 1, "usable": True}, {"kind": "draft", "piece": 1, "usable": True}]
        else:
            model_calls = [
                {"kind": "draft", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0},
                {"kind": "review", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0},
            ]
            records = [
                record(
                    thread_events=[{"thread_id": "t", "event": "opened", "promiser": "p"}],
                    review={
                        "requested": True,
                        "required_because": ["new_person", "new_commitment"],
                        "answers_command": "yes",
                        "changes_match": "yes",
                        "conflicts": [],
                    },
                    model_calls=model_calls,
                )
            ]
            kwargs = {}
            calls = [{"kind": "draft", "piece": 1, "usable": True}, {"kind": "review", "piece": 1, "usable": True}]
        published = "A secret. A secret." if bad_id == "B07" else "piece one prose" if bad_id == "B09" else ""
        result = score_line(CASES[case_id], records=records, published=published, calls=calls, **kwargs)
        assert result.failed == failed, bad_id
        assert result.unscored == unscored, bad_id
