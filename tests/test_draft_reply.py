import json
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from storygame.runtime.draft_reply import ReplyRefused, parse_draft_reply, parse_review_reply

ROOT = Path(__file__).parent / "fixtures" / "draft_turn"


def load_json(name):
    return json.loads((ROOT / name).read_text())


def encode(value):
    return json.dumps(value, separators=(",", ":"))


def draft_base():
    return {
        "prose": "A careful account.",
        "attempt": {"about": ["drawer"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }


def review_base():
    return {
        "answers_command": "yes",
        "changes_match": "yes",
        "discovery_met": None,
        "conflicts": [],
    }


def refusal(parser, value, code, field=""):
    with pytest.raises(ReplyRefused) as caught:
        parser(encode(value))
    assert caught.value.code == code
    assert caught.value.field == field


def test_all_offered_replies_parse_and_results_are_frozen():
    cases = load_json("cases.json")
    parsed = []
    for case in cases:
        for call in case["calls"]:
            if "reply" not in call or call["kind"] not in {"draft", "review"}:
                continue
            reply = call["reply"]
            if call["kind"] == "draft":
                handles = () if reply.get("discovery") in {None, "o99"} else (reply["discovery"],)
                if reply.get("discovery") == "o99":
                    with pytest.raises(ReplyRefused) as caught:
                        parse_draft_reply(encode(reply), opportunity_handles=handles)
                    assert caught.value.code == "unknown_handle"
                else:
                    parsed.append(parse_draft_reply(encode(reply), opportunity_handles=handles))
            else:
                handles = tuple(c["fact"] for c in reply["conflicts"])
                parsed.append(parse_review_reply(encode(reply), fact_handles=handles))
    assert parsed
    with pytest.raises(FrozenInstanceError):
        parsed[0].prose = "changed"
    assert isinstance(parsed[0].attempt, tuple)


def test_raw_entries_and_captured_old_replies_are_rejected():
    raw_entries = [obj["raw"] for obj in walk_objects(load_json("cases.json")) if "raw" in obj]
    assert raw_entries
    for raw in raw_entries:
        with pytest.raises(ReplyRefused) as caught:
            parse_draft_reply(raw)
        assert caught.value.code == "bad_json"
    for old in load_json("captured-replies.json"):
        with pytest.raises(ReplyRefused) as caught:
            parse_draft_reply(old["raw"])
        assert caught.value.code in {"unknown_field", "missing_field", "bad_value"}


def walk_objects(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from walk_objects(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk_objects(child)


@pytest.mark.parametrize(
    "raw, code, field",
    [
        ("", "bad_json", ""),
        ('{"prose":1}', "missing_field", None),
        ("[]", "not_object", ""),
        ('{"prose":"x", "prose":"y"}', "duplicate_key", "prose"),
        (encode({**draft_base(), "extra": 1}), "unknown_field", "extra"),
        (encode({**draft_base(), "prose": 1}), "bad_type", "prose"),
        (
            encode(
                {
                    **draft_base(),
                    "additions": [
                        {"ref": "new1", "name": "n", "kind": "thing", "parent": "p", "description": "x" * 301}
                    ],
                }
            ),
            "too_long",
            "additions.0.description",
        ),
        (encode({**draft_base(), "attempt": {"about": [""], "relocates": []}}), "bad_value", "attempt.about.0"),
        (encode({**draft_base(), "clarify": ["only one"]}), "bad_value", "clarify"),
        (
            encode(
                {
                    **draft_base(),
                    "additions": [{"ref": "old", "name": "n", "kind": "thing", "parent": "p", "description": "d"}],
                }
            ),
            "bad_value",
            "additions.0.ref",
        ),
        (
            encode(
                {
                    **draft_base(),
                    "additions": [{"ref": "new1", "name": "n", "kind": "nope", "parent": "p", "description": "d"}],
                }
            ),
            "bad_value",
            "additions.0.kind",
        ),
        (
            encode(
                {
                    **draft_base(),
                    "additions": [{"ref": "new1", "name": "", "kind": "thing", "parent": "p", "description": "d"}],
                }
            ),
            "bad_value",
            "additions.0.name",
        ),
        (
            encode(
                {
                    **draft_base(),
                    "additions": [
                        {"ref": "new1", "name": "n", "kind": "thing", "parent": "p", "description": "d", "under": "yes"}
                    ],
                }
            ),
            "bad_type",
            "additions.0.under",
        ),
        (
            encode(
                {
                    **draft_base(),
                    "additions": [{"ref": "new1", "name": "n", "kind": "character", "parent": "p", "description": "d"}],
                }
            ),
            "missing_field",
            "additions.0.person",
        ),
        (
            encode(
                {
                    **draft_base(),
                    "additions": [
                        {
                            "ref": "new1",
                            "name": "n",
                            "kind": "thing",
                            "parent": "p",
                            "description": "d",
                            "person": {"part": "p", "motivation": "m"},
                        }
                    ],
                }
            ),
            "bad_value",
            "additions.0.person",
        ),
        (
            encode(
                {
                    **draft_base(),
                    "additions": [
                        {
                            "ref": "new1",
                            "name": "n",
                            "kind": "thing",
                            "parent": "p",
                            "description": "d",
                            "connects_to": [],
                        }
                    ],
                }
            ),
            "bad_value",
            "additions.0.connects_to",
        ),
        (
            encode(
                {
                    **draft_base(),
                    "additions": [{"ref": "new1", "name": "n", "kind": "thing", "parent": "p", "description": "d"}] * 5,
                }
            ),
            "too_many",
            "additions",
        ),
        (
            encode(
                {
                    **draft_base(),
                    "additions": [
                        {"ref": "new1", "name": "n", "kind": "thing", "parent": "p", "description": "d"},
                        {"ref": "new1", "name": "m", "kind": "thing", "parent": "p", "description": "d"},
                    ],
                }
            ),
            "duplicate_ref",
            "additions.1.ref",
        ),
        (
            encode({**draft_base(), "changes": [{"op": "move", "thing": "t", "by": "b", "value": "x"}]}),
            "unknown_field",
            "changes.0.value",
        ),
        (
            encode({**draft_base(), "changes": [{"op": "state", "thing": "t", "by": "b"}]}),
            "missing_field",
            "changes.0.value",
        ),
        (
            encode({**draft_base(), "changes": [{"op": "status", "thing": "t", "by": "b", "value": "gone"}]}),
            "bad_value",
            "changes.0.value",
        ),
        (
            encode({**draft_base(), "changes": [{"op": "move", "thing": "t", "by": "b", "to": "x"}] * 7}),
            "too_many",
            "changes",
        ),
        (
            encode({**draft_base(), "commitments": [{"kind": "promise", "by": "b", "about": [], "text": "t"}]}),
            "bad_value",
            "commitments.0.about",
        ),
        (
            encode(
                {**draft_base(), "commitments": [{"kind": "promise", "by": "b", "about": ["x"], "text": "t", "to": 1}]}
            ),
            "bad_type",
            "commitments.0.to",
        ),
        (
            encode({**draft_base(), "commitments": [{"kind": "nope", "by": "b", "about": ["x"], "text": "t"}]}),
            "bad_value",
            "commitments.0.kind",
        ),
        (
            encode({**draft_base(), "commitments": [{"kind": "promise", "by": "b", "about": ["x"], "text": "t"}] * 3}),
            "too_many",
            "commitments",
        ),
        (encode({**draft_base(), "discovery": "o1"}), "unknown_handle", "discovery"),
        (" {" + '"prose":"x"}' + " trailing", "bad_json", ""),
        ('{"prose":NaN}', "bad_json", ""),
    ],
)
def test_draft_rule_table(raw, code, field):
    with pytest.raises(ReplyRefused) as caught:
        parse_draft_reply(raw, opportunity_handles=())
    assert caught.value.code == code
    if field is not None:
        assert caught.value.field == field


@pytest.mark.parametrize(
    "mutate, code, field",
    [
        (lambda x: x.update(extra=1), "unknown_field", "extra"),
        (lambda x: x.update(answers_command=True), "bad_type", "answers_command"),
        (lambda x: x.update(answers_command="maybe"), "bad_value", "answers_command"),
        (lambda x: x.update(discovery_met="maybe"), "bad_value", "discovery_met"),
        (
            lambda x: x.update(conflicts=[{"caused_by": "draft", "draft_words": "x", "fact": "f1", "uncertain": "no"}]),
            "bad_type",
            "conflicts.0.uncertain",
        ),
        (
            lambda x: x.update(
                conflicts=[{"caused_by": "other", "draft_words": "x", "fact": "f1", "uncertain": False}]
            ),
            "bad_value",
            "conflicts.0.caused_by",
        ),
    ],
)
def test_review_rule_table(mutate, code, field):
    value = review_base()
    mutate(value)
    with pytest.raises(ReplyRefused) as caught:
        parse_review_reply(encode(value), fact_handles=("f1",))
    assert (caught.value.code, caught.value.field) == (code, field)


def test_review_missing_and_unknown_handle():
    value = review_base()
    del value["conflicts"]
    refusal(parse_review_reply, value, "missing_field", "conflicts")
    value = review_base()
    value["conflicts"] = [{"caused_by": "command", "draft_words": "x", "fact": "f9", "uncertain": False}]
    with pytest.raises(ReplyRefused) as caught:
        parse_review_reply(encode(value), fact_handles=("f1",))
    assert (caught.value.code, caught.value.field) == ("unknown_handle", "conflicts.0.fact")
