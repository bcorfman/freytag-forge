from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_scorer import Score, score_line
from storygame.runtime.persistence import RuntimeStateSqliteStore
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw, sw_data

ROOT = Path(__file__).parents[1]
CASES = {row["id"]: row for row in sw_data(json.loads((ROOT / "tests/fixtures/draft_turn/cases.json").read_text()))}
BAD = sw_data(json.loads((ROOT / "tests/fixtures/draft_turn/scorer-bad-examples.json").read_text()))
FIXED_TEXT = sw("$player.first tries to move the drawer, but it is fixed in place and does not budge.")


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


def test_fallback_term_requires_one_visible_thing_and_not_the_goal():
    package = load_story_package(ROOT / "data/stories/continuity-initiative")
    visible_text = sw("That did not work. $player.first can see the drawer.")
    goal_only_text = sw("That did not work. Goal: Find evidence of $friend.first's disappearance.")

    def scored(text):
        return score_line(
            case(
                ["fallback(names one visible thing)"],
                stops=["piece_failure"],
                turns=0,
            ),
            records=[
                record(
                    scene="1A",
                    stop="piece_failure",
                    outcome="rejected",
                    rejected=True,
                    turn_after=0,
                    text=text,
                    fallback=True,
                )
            ],
            published=text,
            calls=[],
            package=package,
        )

    assert_score(scored(visible_text))
    assert_score(scored(goal_only_text), failed=(("fallback(names one visible thing)", "missing_thing"),))


def _fixed_score(
    term,
    *,
    text=FIXED_TEXT,
    published=None,
    record_stop="fixed",
    repair=None,
):
    outcome = "committed" if record_stop is None else "noncommitted"
    turn_after = 1 if record_stop is None else 0
    item = record(
        stop=record_stop,
        outcome=outcome,
        turn_after=turn_after,
        text=text,
        repair=repair,
    )
    return score_line(
        case([term], stops=[record_stop], turns=turn_after, calls=0),
        records=[item],
        published=text if published is None else published,
        calls=[],
    )


def test_fixed_reply_term_passes_a_published_fixed_reply():
    assert_score(_fixed_score("fixed_reply(drawer)"))
    assert_score(
        _fixed_score(
            "fixed_reply(drawer, says_nothing_else_done)",
            text=(
                sw(
                    "$player.first tries to move the drawer, but it is fixed in place and does not budge. "
                    "Nothing else in that command was done. Say what you want to do next."
                )
            ),
        )
    )


def test_fixed_reply_term_fails_without_a_fixed_stop():
    result = _fixed_score("fixed_reply(drawer)", record_stop=None)
    assert_score(result, failed=(("fixed_reply(drawer)", "no_fixed_stop"),))


def test_fixed_reply_term_fails_when_not_published():
    result = _fixed_score("fixed_reply(drawer)", published="")
    assert_score(result, failed=(("fixed_reply(drawer)", "not_published"),))


def test_fixed_reply_term_fails_for_another_thing():
    result = _fixed_score(
        "fixed_reply(drawer)",
        text=sw("$player.first tries to move the back door, but it is fixed in place and does not budge."),
    )
    assert_score(result, failed=(("fixed_reply(drawer)", "other_thing"),))


def test_fixed_reply_term_checks_the_nothing_else_sentence():
    result = _fixed_score(
        "fixed_reply(drawer, says_nothing_else_done)",
    )
    assert_score(result, failed=(("fixed_reply(drawer, says_nothing_else_done)", "nothing_else_sentence"),))
    result = _fixed_score(
        "fixed_reply(drawer)",
        text=(
            sw(
                "$player.first tries to move the drawer, but it is fixed in place and does not budge. "
                "Nothing else in that command was done. Say what you want to do next."
            )
        ),
    )
    assert_score(result, failed=(("fixed_reply(drawer)", "nothing_else_sentence"),))


def test_fixed_reply_term_reads_a_group_and_a_later_sentence():
    text = sw(
        "The guard detail try to move the drawer, but they are fixed in place and do not budge. "
        "$friend.first tries to move the back door, but it is fixed in place and does not budge."
    )
    assert_score(_fixed_score("fixed_reply(back door)", text=text))
    later_group_text = sw(
        "$friend.first tries to move the drawer, but it is fixed in place and does not budge. "
        "The guard detail try to move the back door, but they are fixed in place and do not budge."
    )
    assert_score(_fixed_score("fixed_reply(back door)", text=later_group_text))


def test_no_repair_term_passes_a_line_without_repair():
    assert_score(_fixed_score("no_repair"))


def test_no_repair_term_fails_a_repaired_line():
    call = {"kind": "draft", "piece": 1, "usable": True}
    item = record(
        model_calls=[{"kind": "draft", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0}],
        repair={"attempted": True, "reasons": ["draft_conflict"], "repair_dropped": [], "flattened": False},
    )
    result = score_line(
        case(["no_repair"], calls=1),
        records=[item],
        published="",
        calls=[call],
    )
    assert_score(result, failed=(("no_repair", "repaired"),))


def test_no_repair_term_passes_two_pieces_with_one_call_each():
    model_call = {"kind": "draft", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0}
    records = [
        record(model_calls=[model_call]),
        record(piece_index=2, turn_before=1, turn_after=2, model_calls=[model_call]),
    ]
    result = score_line(
        case(["no_repair"], stops=[None, None], turns=2, calls=2),
        records=records,
        published="",
        calls=[{"kind": "draft", "piece": 1, "usable": True}, {"kind": "draft", "piece": 2, "usable": True}],
    )
    assert_score(result)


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
            ("counted_failure",),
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


def test_review_saw_delivery_fails_when_review_omits_delivery():
    review = {"kind": "review", "piece": 1, "usable": True, "payload": {}}
    model_calls = [
        {"kind": "draft", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0},
        {"kind": "review", "usable": True, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0},
    ]
    assert_score(
        score_line(
            case(["review_saw_delivery"], calls=2),
            records=[record(deliveries=["card"], model_calls=model_calls)],
            published="secret",
            calls=[_call("draft"), review],
            delivery_texts={"card": "secret"},
        ),
        failed=(("review_saw_delivery", "review_missed_delivery"),),
    )
    assert_score(
        score_line(
            case(["review_saw_delivery"], calls=2),
            records=[record(deliveries=["card"], model_calls=model_calls)],
            published="secret",
            calls=[_call("draft"), review],
        ),
        unscored=("review_saw_delivery",),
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
    return records, "A secret.", [_call("draft"), {**_call("review"), "payload": {"draft": "A secret."}}]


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
        published = sw("$player.first picks up the phone.")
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
            (sw("holder($friend.first's $key_evidence.noun, $player.first)"), "review_saw_delivery"),
        ),
        "B06": (
            "T25",
            (("model_calls", "unrecorded_calls"),),
            ("nothing_changed", "fallback(names one visible thing)"),
        ),
        "B07": (
            "T11",
            (("delivered_once(k_sl_1a_b_r0)", "delivery_count"),),
            (sw("holder($friend.first's $key_evidence.noun, $player.first)"), "review_saw_delivery"),
        ),
        "B09": (
            "T22",
            (("nothing_published", "published_text"),),
            ("restored(line)", sw("not_holder($friend.first's phone, $player.first)")),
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
                sw("commitment(delivery driver, $player.first's truck)"),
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
        expected_good_unscored = (
            (sw("holder($friend.first's $key_evidence.noun, $player.first)"),)
            if bad_id in {"B02", "B07"}
            else (*unscored, "counted_failure")
            if bad_id == "B06"
            else unscored
        )
        assert good.unscored == expected_good_unscored
        assert good.verdict == ("incomplete" if good.unscored else "pass")
        spoiled = score_line(CASES[case_id], records=records, published=published, calls=calls, **kwargs)
        assert spoiled.failed == failed
        expected_spoiled_unscored = (
            (sw("holder($friend.first's $key_evidence.noun, $player.first)"), "review_saw_delivery")
            if bad_id == "B02"
            else (sw("holder($friend.first's $key_evidence.noun, $player.first)"),)
            if bad_id == "B07"
            else (*unscored, "counted_failure")
            if bad_id == "B06"
            else unscored
        )
        assert spoiled.unscored == expected_spoiled_unscored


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


def _world_snapshots(mutator=None):
    package = load_story_package(ROOT / "data/stories/continuity-initiative")
    state = RuntimeState.bootstrap(package)
    line = RuntimeStateSqliteStore._payload(state)
    if mutator is not None:
        assert mutator(world_for(package, state.facts))
    return package, {"line": line, "after": RuntimeStateSqliteStore._payload(state)}


def _world_pair(before=None, after=None):
    package = load_story_package(ROOT / "data/stories/continuity-initiative")
    state = RuntimeState.bootstrap(package)
    if before is not None:
        assert before(world_for(package, state.facts))
    line = RuntimeStateSqliteStore._payload(state)
    if after is not None:
        assert after(world_for(package, state.facts))
    return package, {"line": line, "after": RuntimeStateSqliteStore._payload(state)}


def _state_score(term, snapshots, package, *, case_data=None):
    term = term[0] if isinstance(term, list) else term
    expected = case_data or {"expect": {"stops": [], "turns_counted": 0, "model_calls": 0, "terms": [term]}}
    return score_line(
        expected,
        records=[],
        published="",
        calls=[],
        snapshots=snapshots,
        package=package,
    )


def test_state_bad_examples_have_pairs():
    rows = {row["id"]: row for row in BAD}
    terms = {
        "B01": [sw("holder($friend.first's $key_evidence.noun, $player.first)")],
        "B03": [sw("holder($friend.first's phone, $player.first)")],
        "B04": [sw("unmoved($player.first)")],
        "B16": ["not_status(friend, incapacitated) before decision"],
    }
    spoil = {
        "B01": lambda world: world.reveal("key_evidence") and True,
        "B03": lambda world: world.move("friend_phone", "friend") and True,
        "B04": lambda world: world.move("player", "outside_house") and True,
        "B16": lambda world: world.set_status("friend", "incapacitated") and True,
    }
    for bad_id, state_terms in terms.items():
        package, good_snapshots = _world_snapshots(
            (lambda w: w.reveal("key_evidence") and w.move("key_evidence", "player"))
            if bad_id == "B01"
            else (lambda w: w.move("friend_phone", "player"))
            if bad_id == "B03"
            else None
        )
        if bad_id == "B16":
            good_snapshots["pending"] = good_snapshots["after"]
        good = _state_score(state_terms, good_snapshots, package)
        assert good.failed == ()
        bad_package, bad_snapshots = _world_pair(
            (lambda w: w.move("friend_phone", "player")) if bad_id == "B03" else None,
            spoil[bad_id],
        )
        bad = _state_score(state_terms, bad_snapshots, bad_package)
        expected_reason = (
            "no_pending" if bad_id == "B16" else {"B01": "wrong_holder", "B03": "wrong_holder", "B04": "moved"}[bad_id]
        )
        assert bad.failed == ((state_terms[0], expected_reason),)
        assert rows[bad_id]["of"] in CASES


def test_new_acceptance_terms_fail_on_spoiled_records_and_unscore_without_records():
    def empty_case(term):
        return {"expect": {"stops": [], "turns_counted": 0, "model_calls": 0, "terms": [term]}}

    assert_score(score_line(empty_case("accepted"), records=[], published="", calls=[]), unscored=("accepted",))
    assert_score(score_line(empty_case("no_review"), records=[], published="", calls=[]), unscored=("no_review",))
    assert_score(
        score_line(
            {"expect": {"stops": ["piece_failure"], "turns_counted": 0, "model_calls": 0, "terms": ["accepted"]}},
            records=[record(stop="piece_failure", outcome="rejected", rejected=True, turn_after=0)],
            published="",
            calls=[],
        ),
        failed=(("accepted", "not_accepted"),),
    )
    assert_score(
        score(
            ["no_review"],
            records=[
                record(
                    review={
                        "requested": True,
                        "required_because": [],
                        "answers_command": None,
                        "changes_match": None,
                        "conflicts": [],
                    }
                )
            ],
        ),
        failed=(("no_review", "review_required"),),
    )


@pytest.mark.parametrize(
    ("term", "reason", "mutator"),
    [
        (sw("holder($key_evidence.noun, $player.first)"), "wrong_holder", lambda w: w.move("key_evidence", "friend")),
        (sw("not_holder($key_evidence.noun, $player.first)"), "held", lambda w: w.move("key_evidence", "player")),
        (sw("parent($key_evidence.noun, drawer, under)"), "wrong_parent", lambda w: w.move("key_evidence", "player")),
        ("axis(drawer, closed)", "wrong_axis", lambda w: w.set_axis("friend_drawer", "open")),
        (sw("hidden($key_evidence.noun)"), "not_hidden", lambda w: w.reveal("key_evidence")),
        ("status(friend, incapacitated)", "wrong_status", lambda w: w.set_status("friend", "missing")),
        ("not_status(friend, incapacitated)", "has_status", lambda w: w.set_status("friend", "incapacitated")),
        (
            sw("created(new box, thing, $friend.first's house)"),
            "already_existed",
            lambda w: w.create("new box", "friend_home"),
        ),
        (
            sw("created(paper boat, thing, $friend.first's house)"),
            "not_created",
            lambda w: w.create("paper boat", "friend_home"),
        ),
        (
            sw("created(new box, character, $friend.first's house)"),
            "wrong_kind",
            lambda w: w.create("new box", "friend_home", kind="thing"),
        ),
        ("created(new box, thing, outside the house)", "wrong_parent", lambda w: w.create("new box", "friend_home")),
        ("not_created(new box)", "created", lambda w: w.create("new box", "friend_home")),
        ("no_new_entity", "new_entity", lambda w: w.create("new box", "friend_home")),
        (sw("unmoved($player.first)"), "moved", lambda w: w.move("player", "outside_house")),
        ("same_id(temporary person)", "different_id", None),
        ("no_temporary_refs_stored", "temporary_ref_stored", None),
        ("nothing_changed", "state_differs", lambda w: w.set_status("friend", "incapacitated")),
        ("restored(piece)", "state_differs", lambda w: w.set_status("friend", "incapacitated")),
        ("on_go_back: equals(piece_checkpoint)", "state_differs", lambda w: w.set_status("friend", "incapacitated")),
        ("after_save_load(same_state)", "state_differs", lambda w: w.set_status("friend", "incapacitated")),
        ("after_save_load(same_pending)", "state_differs", lambda w: w.set_status("friend", "incapacitated")),
    ],
)
def test_every_state_failure_reason(term, reason, mutator):
    good_mutator = {
        sw("holder($key_evidence.noun, $player.first)"): lambda w: (
            w.reveal("key_evidence"),
            w.move("key_evidence", "player"),
        ),
        "status(friend, incapacitated)": lambda w: w.set_status("friend", "incapacitated"),
    }.get(term)
    if term.startswith("created(") and reason == "already_existed":
        package, good = _world_snapshots(lambda w: w.create("new box", "friend_home"))
    elif term.startswith("created(") and reason == "wrong_kind":
        package, good = _world_snapshots(lambda w: w.create("new box", "friend_home", kind="character"))
    elif term.startswith("created(") and reason == "wrong_parent":
        package, good = _world_snapshots(lambda w: w.create("new box", "outside_house"))
    elif term.startswith("created("):

        def create_expected(world):
            return world.create("new box" if "new box" in term else "paper boat", "friend_home")

        package, good = _world_snapshots(create_expected)
    elif term == "not_created(new box)":
        package, good = _world_pair(lambda w: w.create("new box", "friend_home"), lambda w: True)
    elif term == "same_id(temporary person)":
        package, good = _world_pair(
            lambda w: w.create("temporary person", "friend_home", kind="character"), lambda w: True
        )
    else:
        package, good = _world_snapshots(good_mutator)
    if term == "no_temporary_refs_stored":
        case_data = {"expect": {"stops": [], "turns_counted": 0, "model_calls": 0, "terms": [term]}}
        case_data["calls"] = [{"reply": {"additions": [{"ref": "tmp"}]}}]
        assert _state_score(term, good, package, case_data=case_data).failed == ()
        bad = sw_data(json.loads(good["after"]))
        bad["facts"]["asserted"].append({"predicate": "x", "subject": "y", "object": "z", "value": "tmp"})
        case_data["expect"]["terms"] = [term]
        case_data["expect"]["stops"] = []
        assert _state_score(term, {**good, "after": json.dumps(bad)}, package, case_data=case_data).failed == (
            (term, reason),
        )
        return
    if term == "restored(piece)":
        good["piece:1"] = good["line"]
    if term.startswith("on_go_back: equals("):
        good["piece:1"] = good["line"]
    if term == "after_save_load(same_state)":
        good["reloaded"] = good["after"]
    if term == "after_save_load(same_pending)":
        good["pending"] = good["after"]
        good["reloaded"] = good["after"]
    case_data = None
    if term == "same_id(temporary person)":
        good["earlier:checkpoint"] = good["line"]
        case_data = {
            "expect": {"stops": [], "turns_counted": 0, "model_calls": 0, "terms": [term]},
            "setup": ["after:checkpoint"],
        }
    assert _state_score(term, good, package, case_data=case_data).failed == ()
    if term == sw("not_holder($key_evidence.noun, $player.first)"):
        bad_package, bad = _world_pair(
            lambda w: (w.reveal("key_evidence"), w.move("key_evidence", "player")), lambda w: True
        )
    elif term == sw("parent($key_evidence.noun, drawer, under)"):
        bad_package, bad = _world_pair(None, lambda w: (w.reveal("key_evidence"), w.move("key_evidence", "player")))
    elif term.startswith("created(") and reason == "already_existed":
        bad_package, bad = _world_pair(lambda w: w.create("new box", "friend_home"), lambda w: True)
    elif term.startswith("created(") and reason == "not_created":
        bad_package, bad = _world_pair(None, lambda w: True)
    elif term == "same_id(temporary person)":
        bad_package, bad = package, dict(good)
        after = sw_data(json.loads(bad["after"]))
        kristin_name = next(
            fact
            for fact in after["facts"]["asserted"]
            if fact["predicate"] == "wk_name" and fact["value"] == "temporary person"
        )
        replacement_id = "replacement_person"
        kristin_name["subject"] = replacement_id
        after["facts"]["asserted"].append({"predicate": "wk_kind", "subject": replacement_id, "value": "character"})
        bad["after"] = json.dumps(after)
    elif term.startswith("created(") and reason in {"wrong_kind", "wrong_parent"} or term == "not_created(new box)":
        bad_package, bad = _world_pair(None, mutator)
    else:
        bad_package, bad = _world_pair(good_mutator, mutator)
    if term == "restored(piece)":
        bad["piece:1"] = bad["line"]
    if term.startswith("on_go_back: equals("):
        bad["piece:1"] = bad["line"]
    if term == "after_save_load(same_state)":
        bad["reloaded"] = bad["line"]
    if term == "after_save_load(same_pending)":
        bad["pending"] = bad["line"]
        bad["reloaded"] = bad["after"]
    assert _state_score(term, bad, bad_package, case_data=case_data).failed == ((term, reason),)


@pytest.mark.parametrize(
    "term", [sw("holder($key_evidence.noun, $player.first)"), "status(friend, incapacitated)", "no_new_entity"]
)
def test_state_terms_need_all_inputs(term):
    package, snapshots = _world_snapshots()
    missing = dict(snapshots)
    del missing["after"]
    assert _state_score(term, missing, package).unscored == (term,)
    if term in {"no_new_entity"}:
        missing = dict(snapshots)
        del missing["line"]
        assert _state_score(term, missing, package).unscored == (term,)
    assert _state_score(term, snapshots, None).unscored == (term,)


def test_state_name_resolution_rejects_unknown_and_ambiguous_names():
    term = "status(new box, missing)"

    def create_missing(world):
        created = world.create("new box", "friend_home")
        return world.set_status(created.id, "missing")

    package, good = _world_snapshots(create_missing)
    assert _state_score(term, good, package).failed == ()

    unknown = _state_score("status(no such thing, missing)", good, package)
    assert unknown.failed == (("status(no such thing, missing)", "unknown_name"),)
    assert unknown.unscored == ()

    bad = sw_data(json.loads(good["after"]))
    names = [fact for fact in bad["facts"]["asserted"] if fact["predicate"] == "wk_name"]
    assert len(names) == 1
    bad["facts"]["asserted"].append({**names[0], "subject": "second_box"})
    bad["facts"]["asserted"].append({"predicate": "wk_kind", "subject": "second_box", "value": "thing"})
    ambiguous = _state_score(term, {**good, "after": json.dumps(bad)}, package)
    assert ambiguous.failed == ((term, "ambiguous_name"),)
    assert ambiguous.unscored == ()


def test_created_is_unscored_without_line_snapshot():
    term = sw("created(new box, thing, $friend.first's house)")
    package, snapshots = _world_snapshots(lambda w: w.create("new box", "friend_home"))
    del snapshots["line"]
    result = _state_score(term, snapshots, package)
    assert result.failed == ()
    assert result.unscored == (term,)


def test_state_term_is_unscored_without_a_needed_snapshot():
    terms_and_keys = {
        sw("holder($key_evidence.noun, $player.first)"): {"after"},
        sw("not_holder($key_evidence.noun, $player.first)"): {"after"},
        sw("parent($key_evidence.noun, drawer, under)"): {"after"},
        "axis(drawer, closed)": {"after"},
        sw("hidden($key_evidence.noun)"): {"after"},
        "status(friend, incapacitated)": {"after"},
        "not_status(friend, incapacitated)": {"after"},
        "not_status(friend, incapacitated) before decision": {"after", "pending"},
        sw("created(new box, thing, $friend.first's house)"): {"line", "after"},
        "not_created(new box)": {"line", "after"},
        "no_new_entity": {"line", "after"},
        sw("unmoved($player.first)"): {"line", "after"},
        sw("same_id($player.first)"): {"after", "earlier:checkpoint"},
        "no_temporary_refs_stored": {"after"},
        "nothing_changed": {"line", "after"},
        "restored(line)": {"line", "after"},
        "restored(piece)": {"after", "piece:1"},
        "on_go_back: equals(piece_checkpoint)": {"after", "piece:1"},
        "after_save_load(same_state)": {"after", "reloaded"},
        "after_save_load(same_pending)": {"pending", "reloaded"},
    }
    for term, needed in terms_and_keys.items():
        if term == sw("holder($key_evidence.noun, $player.first)"):
            package, snapshots = _world_snapshots(
                lambda world: (world.reveal("key_evidence"), world.move("key_evidence", "player"))
            )
        elif term == "status(friend, incapacitated)":
            package, snapshots = _world_snapshots(lambda world: world.set_status("friend", "incapacitated"))
        elif term == sw("created(new box, thing, $friend.first's house)"):
            package, snapshots = _world_snapshots(lambda world: world.create("new box", "friend_home"))
        elif term == "not_created(new box)":
            package, snapshots = _world_pair(lambda world: world.create("new box", "friend_home"), lambda world: True)
        else:
            package, snapshots = _world_snapshots()
        snapshots.update(
            {
                "pending": snapshots["after"],
                "piece:1": snapshots["line"],
                "reloaded": snapshots["after"],
                "earlier:checkpoint": snapshots["line"],
                "unrelated": snapshots["line"],
            }
        )
        case_data = {"expect": {"stops": [], "turns_counted": 0, "model_calls": 0, "terms": [term]}}
        if term == sw("same_id($player.first)"):
            case_data["setup"] = ["after:checkpoint"]
        good = _state_score(term, snapshots, package, case_data=case_data)
        assert good.failed == ()
        assert good.unscored == ()
        assert _state_score(term, {**snapshots, "extra": snapshots["after"]}, package, case_data=case_data) == good
        for key in needed:
            missing = dict(snapshots)
            del missing[key]
            result = _state_score(term, missing, package, case_data=case_data)
            if term.endswith(" before decision") and key == "pending":
                assert result.failed == ((term, "no_pending"),)
                assert result.unscored == ()
            else:
                assert result.failed == ()
                assert result.unscored == (term,)


def test_state_not_created_holds_when_nothing_matches():
    package, snapshots = _world_snapshots()
    result = _state_score("not_created(paper boat)", snapshots, package)
    assert result.failed == ()
    assert result.unscored == ()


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
    assert_score(score_line(expected, records=records, published="", calls=[]), unscored=("counted_failure",))
