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


def test_echoed_request_sections_are_dropped_at_the_top_level():
    plain = parse_draft_reply(encode(draft_base()))
    echoed = {**draft_base(), "fields": ["prose"], "reply_format": {}, "PLACES": {}}
    assert parse_draft_reply(encode(echoed)) == plain


def test_unrelated_unknown_top_level_key_is_dropped():
    assert parse_draft_reply(encode({**draft_base(), "mood": "calm"})) == parse_draft_reply(encode(draft_base()))


def test_lookalike_top_level_key_is_dropped_when_real_field_is_present():
    draft = {**draft_base(), "discoveries": "ignored"}
    assert parse_draft_reply(encode(draft)) == parse_draft_reply(encode(draft_base()))


@pytest.mark.parametrize("key", ["discoveries", "chnages"])
def test_lookalike_top_level_key_is_rejected_when_real_field_is_absent(key):
    draft = draft_base()
    draft.pop("discovery" if key == "discoveries" else "changes")
    refusal(parse_draft_reply, {**draft, key: None}, "unknown_field", key)


def test_a_one_item_clarify_parses_as_no_clarification():
    parsed = parse_draft_reply(encode({**draft_base(), "clarify": ["only one"]}))

    assert parsed.clarify == ()


def test_two_clarify_names_still_ask_the_question():
    parsed = parse_draft_reply(encode({**draft_base(), "clarify": ["first", "second"]}))

    assert parsed.clarify == ("first", "second")


def test_a_one_item_clarify_still_must_be_a_short_nonempty_string():
    refusal(parse_draft_reply, {**draft_base(), "clarify": [""]}, "bad_value", "clarify.0")
    refusal(parse_draft_reply, {**draft_base(), "clarify": ["x" * 81]}, "too_long", "clarify.0")


def test_removed_reply_field_is_rejected_as_unknown():
    refusal(parse_draft_reply, {**draft_base(), "detour": None}, "unknown_field", "detour")


def test_unknown_nested_key_is_still_rejected():
    refusal(
        parse_draft_reply,
        {**draft_base(), "attempt": {"about": [], "relocates": [], "extra": 1}},
        "unknown_field",
        "attempt.extra",
    )


def test_echoed_request_key_nested_in_addition_is_rejected():
    draft = {
        **draft_base(),
        "additions": [{"ref": "new1", "name": "n", "kind": "thing", "parent": "p", "description": "d", "fields": []}],
    }
    refusal(parse_draft_reply, draft, "unknown_field", "additions.0.fields")


def test_grouped_changes_parse_like_list_changes():
    changes = [
        {"op": "place", "thing": "glasses", "to": "Kristin", "by": "Kristin"},
        {"op": "state", "thing": "drawer", "value": "open", "by": "Kristin"},
    ]
    grouped = {"place": [{key: value for key, value in changes[0].items() if key != "op"}], "state": [changes[1]]}
    assert (
        parse_draft_reply(encode({**draft_base(), "changes": grouped})).changes
        == parse_draft_reply(encode({**draft_base(), "changes": changes})).changes
    )


@pytest.mark.parametrize("old_op", ["move", "status"])
def test_old_op_names_are_refused(old_op):
    refusal(
        parse_draft_reply,
        {**draft_base(), "changes": [{"op": old_op, "thing": "t", "by": "b", "to": "p"}]},
        "bad_value",
        "changes.0.op",
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"move": "not a list"},
        {"teleport": []},
        {"place": ["not an object"]},
        {"place": [{"op": "state"}]},
    ],
)
def test_grouped_changes_reject_bad_shapes(changes):
    refusal(parse_draft_reply, {**draft_base(), "changes": changes}, "bad_type", "changes")


def test_grouped_changes_still_have_the_change_limit():
    item = {"thing": "glasses", "to": "Kristin", "by": "Kristin"}
    refusal(parse_draft_reply, {**draft_base(), "changes": {"place": [item] * 7}}, "too_many", "changes")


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
        (
            encode({key: value for key, value in draft_base().items() if key != "changes"} | {"chnages": 1}),
            "unknown_field",
            "chnages",
        ),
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
            encode({**draft_base(), "changes": [{"op": "place", "thing": "t", "by": "b", "value": "x"}]}),
            "unknown_field",
            "changes.0.value",
        ),
        (
            encode({**draft_base(), "changes": [{"op": "state", "thing": "t", "by": "b"}]}),
            "missing_field",
            "changes.0.value",
        ),
        (
            encode({**draft_base(), "changes": [{"op": "damage", "thing": "t", "by": "b", "value": "gone"}]}),
            "bad_value",
            "changes.0.value",
        ),
        (
            encode({**draft_base(), "changes": [{"op": "place", "thing": "t", "by": "b", "to": "x"}] * 7}),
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
        (lambda x: x.update(answers_command=1), "bad_type", "answers_command"),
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


@pytest.mark.parametrize("points_to", ["", "x" * 81, None, 1, True, [], {}])
def test_e1_may_accept_an_invalid_points_to(points_to):
    value = draft_base()
    value["additions"] = [
        {"ref": "new1", "name": "n", "kind": "thing", "parent": "p", "description": "d", "points_to": points_to}
    ]
    try:
        parsed = parse_draft_reply(encode(value))
    except ReplyRefused as error:
        assert False, f"invalid points_to must not refuse: {error.code} {error.field}"  # noqa: B011
    assert parsed.additions[0].points_to == (points_to if isinstance(points_to, str) else None)


@pytest.mark.parametrize(
    ("part", "bad", "field"),
    [
        ("attempt", "not a mapping", "attempt"),
        ("additions", {"ref": "new1"}, "additions"),
        ("attempt.about", "not a list", "attempt.about"),
        ("additions.0", "not a mapping", "additions.0"),
        ("additions.0.person", "not a mapping", "additions.0.person"),
        ("changes.0", "not a mapping", "changes.0"),
        ("commitments.0", "not a mapping", "commitments.0"),
        ("conflicts.0", "not a mapping", "conflicts.0"),
    ],
)
def test_e1_must_not_accept_wrong_container_shapes(part, bad, field):
    draft = draft_base()
    review = review_base()
    if part == "attempt":
        draft["attempt"] = bad
        with pytest.raises(ReplyRefused) as caught:
            parse_draft_reply(encode(draft))
    elif part == "additions":
        draft["additions"] = bad
        with pytest.raises(ReplyRefused) as caught:
            parse_draft_reply(encode(draft))
    elif part == "attempt.about":
        draft["attempt"]["about"] = bad
        with pytest.raises(ReplyRefused) as caught:
            parse_draft_reply(encode(draft))
    elif part == "additions.0":
        draft["additions"] = [bad]
        with pytest.raises(ReplyRefused) as caught:
            parse_draft_reply(encode(draft))
    elif part == "additions.0.person":
        draft["additions"] = [
            {"ref": "new1", "name": "n", "kind": "character", "parent": "p", "description": "d", "person": bad}
        ]
        with pytest.raises(ReplyRefused) as caught:
            parse_draft_reply(encode(draft))
    elif part == "changes.0":
        draft["changes"] = [bad]
        with pytest.raises(ReplyRefused) as caught:
            parse_draft_reply(encode(draft))
    elif part == "commitments.0":
        draft["commitments"] = [bad]
        with pytest.raises(ReplyRefused) as caught:
            parse_draft_reply(encode(draft))
    else:
        review["conflicts"] = [bad]
        with pytest.raises(ReplyRefused) as caught:
            parse_review_reply(encode(review))
    assert (caught.value.code, caught.value.field) == ("bad_type", field)


@pytest.mark.parametrize(
    ("kind", "payload", "missing"),
    [
        ("attempt", {"relocates": []}, "attempt.about"),
        ("attempt", {"about": []}, "attempt.relocates"),
        ("addition", {"name": "n", "kind": "thing", "parent": "p", "description": "d"}, "additions.0.ref"),
        ("addition", {"ref": "new1", "kind": "thing", "parent": "p", "description": "d"}, "additions.0.name"),
        ("addition", {"ref": "new1", "name": "n", "parent": "p", "description": "d"}, "additions.0.kind"),
        ("addition", {"ref": "new1", "name": "n", "kind": "thing", "description": "d"}, "additions.0.parent"),
        ("addition", {"ref": "new1", "name": "n", "kind": "thing", "parent": "p"}, "additions.0.description"),
        ("change", {"op": "state", "thing": "t"}, "changes.0.by"),
        ("commitment", {"kind": "promise", "by": "b", "about": ["a"]}, "commitments.0.text"),
        ("commitment", {"kind": "promise", "about": ["a"], "text": "t"}, "commitments.0.by"),
        ("commitment", {"by": "b", "about": ["a"], "text": "t"}, "commitments.0.kind"),
        ("commitment", {"kind": "promise", "by": "b", "text": "t"}, "commitments.0.about"),
        ("person", {"motivation": "m"}, "additions.0.person.part"),
        ("person", {"part": "p"}, "additions.0.person.motivation"),
        ("conflict", {"draft_words": "w", "fact": "f", "uncertain": False}, "conflicts.0.caused_by"),
        ("conflict", {"caused_by": "draft", "fact": "f", "uncertain": False}, "conflicts.0.draft_words"),
        ("conflict", {"caused_by": "draft", "draft_words": "w", "uncertain": False}, "conflicts.0.fact"),
        ("conflict", {"caused_by": "draft", "draft_words": "w", "fact": "f"}, "conflicts.0.uncertain"),
    ],
)
def test_e1_must_not_accept_missing_required_fields(kind, payload, missing):
    draft = draft_base()
    review = review_base()
    if kind == "attempt":
        draft["attempt"] = payload
        parser, handles = parse_draft_reply, {}
    elif kind == "addition":
        draft["additions"] = [payload]
        parser, handles = parse_draft_reply, {}
    elif kind == "change":
        draft["changes"] = [payload]
        parser, handles = parse_draft_reply, {}
    elif kind == "commitment":
        draft["commitments"] = [payload]
        parser, handles = parse_draft_reply, {}
    elif kind == "person":
        draft["additions"] = [
            {"ref": "new1", "name": "n", "kind": "character", "parent": "p", "description": "d", "person": payload}
        ]
        parser, handles = parse_draft_reply, {}
    else:
        review["conflicts"] = [payload]
        parser, handles = parse_review_reply, {"fact_handles": ("f",)}
    with pytest.raises(ReplyRefused) as caught:
        parser(encode(draft if parser is parse_draft_reply else review), **handles)
    assert (caught.value.code, caught.value.field) == ("missing_field", missing)


@pytest.mark.parametrize(
    "mutate, field, limit",
    [
        (lambda d, n: d["attempt"].update(about=["x" * n]), "attempt.about.0", 80),
        (lambda d, n: d["attempt"].update(relocates=["x" * n]), "attempt.relocates.0", 80),
        (
            lambda d, n: d.update(
                additions=[{"ref": "new1", "name": "x" * n, "kind": "thing", "parent": "p", "description": "d"}]
            ),
            "additions.0.name",
            80,
        ),
        (
            lambda d, n: d.update(
                additions=[{"ref": "new1", "name": "n", "kind": "thing", "parent": "x" * n, "description": "d"}]
            ),
            "additions.0.parent",
            80,
        ),
        (
            lambda d, n: d.update(
                additions=[
                    {
                        "ref": "new1",
                        "name": "n",
                        "kind": "character",
                        "parent": "p",
                        "description": "d",
                        "person": {"part": "x" * n, "motivation": "m"},
                    }
                ]
            ),
            "additions.0.person.part",
            200,
        ),
        (
            lambda d, n: d.update(
                additions=[
                    {
                        "ref": "new1",
                        "name": "n",
                        "kind": "character",
                        "parent": "p",
                        "description": "d",
                        "person": {"part": "p", "motivation": "x" * n},
                    }
                ]
            ),
            "additions.0.person.motivation",
            200,
        ),
        (
            lambda d, n: d.update(
                additions=[
                    {
                        "ref": "new1",
                        "name": "n",
                        "kind": "area",
                        "parent": "p",
                        "description": "d",
                        "connects_to": ["x" * n],
                    }
                ]
            ),
            "additions.0.connects_to.0",
            80,
        ),
        (
            lambda d, n: d.update(changes=[{"op": "place", "thing": "x" * n, "by": "b", "to": "t"}]),
            "changes.0.thing",
            80,
        ),
        (lambda d, n: d.update(changes=[{"op": "place", "thing": "t", "by": "x" * n, "to": "z"}]), "changes.0.by", 80),
        (lambda d, n: d.update(changes=[{"op": "place", "thing": "t", "by": "b", "to": "x" * n}]), "changes.0.to", 80),
        (
            lambda d, n: d.update(commitments=[{"kind": "promise", "by": "x" * n, "about": ["a"], "text": "t"}]),
            "commitments.0.by",
            80,
        ),
        (
            lambda d, n: d.update(commitments=[{"kind": "promise", "by": "b", "about": ["x" * n], "text": "t"}]),
            "commitments.0.about.0",
            80,
        ),
        (
            lambda d, n: d.update(commitments=[{"kind": "promise", "by": "b", "about": ["a"], "text": "x" * n}]),
            "commitments.0.text",
            300,
        ),
        (lambda d, n: d.update(clarify=["x" * n, "y"]), "clarify.0", 80),
    ],
)
def test_e1_must_not_accept_overlong_values(mutate, field, limit):
    valid = draft_base()
    mutate(valid, limit)
    assert parse_draft_reply(encode(valid))
    invalid = draft_base()
    mutate(invalid, limit + 1)
    with pytest.raises(ReplyRefused) as caught:
        parse_draft_reply(encode(invalid))
    assert (caught.value.code, caught.value.field) == ("too_long", field)


@pytest.mark.parametrize(
    ("mutate", "field"),
    [
        (
            lambda d: d.update(
                additions=[{"ref": "new1", "name": "n", "kind": "thing", "parent": "", "description": "d"}]
            ),
            "additions.0.parent",
        ),
        (
            lambda d: d.update(
                additions=[
                    {"ref": "new1", "name": "n", "kind": "area", "parent": "p", "description": "d", "connects_to": [""]}
                ]
            ),
            "additions.0.connects_to.0",
        ),
        (lambda d: d.update(changes=[{"op": "place", "thing": "", "by": "b", "to": "t"}]), "changes.0.thing"),
        (lambda d: d.update(changes=[{"op": "place", "thing": "t", "by": "", "to": "z"}]), "changes.0.by"),
        (lambda d: d.update(changes=[{"op": "place", "thing": "t", "by": "b", "to": ""}]), "changes.0.to"),
        (lambda d: d.update(changes=[{"op": "state", "thing": "t", "by": "b", "value": ""}]), "changes.0.value"),
        (
            lambda d: d.update(commitments=[{"kind": "promise", "by": "", "about": ["a"], "text": "t"}]),
            "commitments.0.by",
        ),
        (
            lambda d: d.update(commitments=[{"kind": "promise", "by": "b", "about": [""], "text": "t"}]),
            "commitments.0.about.0",
        ),
        (
            lambda d: d.update(commitments=[{"kind": "promise", "by": "b", "about": ["a"], "text": ""}]),
            "commitments.0.text",
        ),
        (lambda d: d.update(clarify=["", "other"]), "clarify.0"),
    ],
)
def test_e1_must_not_accept_forbidden_empty_strings(mutate, field):
    valid = draft_base()
    mutate(valid)
    valid = draft_base()
    if field == "additions.0.parent":
        valid["additions"] = [{"ref": "new1", "name": "n", "kind": "thing", "parent": "p", "description": "d"}]
    elif field == "additions.0.connects_to.0":
        valid["additions"] = [
            {"ref": "new1", "name": "n", "kind": "area", "parent": "p", "description": "d", "connects_to": ["x"]}
        ]
    elif field.startswith("changes"):
        valid["changes"] = [{"op": "place", "thing": "t", "by": "b", "to": "z"}]
    elif field.startswith("commitments"):
        valid["commitments"] = [{"kind": "promise", "by": "b", "about": ["a"], "text": "t"}]
    else:
        valid["clarify"] = ["one", "two"]
    assert parse_draft_reply(encode(valid))
    invalid = draft_base()
    mutate(invalid)
    with pytest.raises(ReplyRefused) as caught:
        parse_draft_reply(encode(invalid))
    assert (caught.value.code, caught.value.field) == ("bad_value", field)


@pytest.mark.parametrize(
    ("mutate", "code", "field"),
    [
        (
            lambda d: d.update(
                additions=[
                    {"ref": "new1", "name": "n", "kind": "thing", "parent": "p", "description": "d", "role": "other"}
                ]
            ),
            "bad_value",
            "additions.0.role",
        ),
        (
            lambda d: d.update(changes=[{"op": "other", "thing": "t", "by": "b", "to": "z"}]),
            "bad_value",
            "changes.0.op",
        ),
        (
            lambda d: d.update(changes=[{"op": "state", "thing": "t", "by": "b", "to": "z", "value": "v"}]),
            "unknown_field",
            "changes.0.to",
        ),
        (lambda d: d.update(changes=[{"op": "place", "thing": "t", "by": "b"}]), "missing_field", "changes.0.to"),
    ],
)
def test_e1_must_not_accept_invalid_operations(mutate, code, field):
    invalid = draft_base()
    mutate(invalid)
    with pytest.raises(ReplyRefused) as caught:
        parse_draft_reply(encode(invalid))
    assert (caught.value.code, caught.value.field) == (code, field)
    assert parse_draft_reply(encode(draft_base()))


def test_e1_must_not_accept_an_addition_role_outside_the_allowed_set():
    valid = draft_base()
    valid["additions"] = [{"ref": "new1", "name": "n", "kind": "thing", "parent": "p", "description": "d"}]
    assert parse_draft_reply(encode(valid)).additions[0].role == "scenery"
    invalid = draft_base()
    invalid["additions"] = [
        {"ref": "new1", "name": "n", "kind": "thing", "parent": "p", "description": "d", "role": "other"}
    ]
    with pytest.raises(ReplyRefused) as caught:
        parse_draft_reply(encode(invalid))
    assert (caught.value.code, caught.value.field) == ("bad_value", "additions.0.role")


@pytest.mark.parametrize("length", [80, 81])
def test_e1_must_not_accept_a_commitment_to_over_the_limit(length):
    draft = draft_base()
    draft["commitments"] = [{"kind": "relationship", "by": "b", "to": "x" * length, "about": [], "text": "t"}]
    if length == 80:
        assert parse_draft_reply(encode(draft)).commitments[0].to == "x" * length
    else:
        with pytest.raises(ReplyRefused) as caught:
            parse_draft_reply(encode(draft))
        assert (caught.value.code, caught.value.field) == ("too_long", "commitments.0.to")


@pytest.mark.parametrize("value, field", [("maybe", "changes_match")])
def test_e1_must_not_accept_invalid_review_answers(value, field):
    review = review_base()
    review[field] = value
    with pytest.raises(ReplyRefused) as caught:
        parse_review_reply(encode(review))
    assert (caught.value.code, caught.value.field) == ("bad_value", field)
    assert parse_review_reply(encode(review_base()))


@pytest.mark.parametrize(
    ("where", "override"),
    [
        ("attempt", lambda d: d.update(attempt={"about": [], "relocates": [], "extra": 1})),
        (
            "addition",
            lambda d: d.update(
                additions=[{"ref": "new1", "name": "n", "kind": "thing", "parent": "p", "description": "d", "extra": 1}]
            ),
        ),
        (
            "person",
            lambda d: d.update(
                additions=[
                    {
                        "ref": "new1",
                        "name": "n",
                        "kind": "character",
                        "parent": "p",
                        "description": "d",
                        "person": {"part": "p", "motivation": "m", "extra": 1},
                    }
                ]
            ),
        ),
        (
            "commitment",
            lambda d: d.update(commitments=[{"kind": "promise", "by": "b", "about": ["a"], "text": "t", "extra": 1}]),
        ),
    ],
)
def test_e1_must_not_accept_unknown_nested_fields(where, override):
    draft = draft_base()
    override(draft)
    with pytest.raises(ReplyRefused) as caught:
        parse_draft_reply(encode(draft))
    assert caught.value.code == "unknown_field"
    assert caught.value.field.endswith("extra")


def test_e1_must_not_accept_unknown_review_conflict_field():
    review = review_base()
    review["conflicts"] = [{"caused_by": "draft", "draft_words": "w", "fact": "f", "uncertain": False, "extra": 1}]
    with pytest.raises(ReplyRefused) as caught:
        parse_review_reply(encode(review), fact_handles=("f",))
    assert (caught.value.code, caught.value.field) == ("unknown_field", "conflicts.0.extra")


def test_review_reply_reads_json_true_and_false_as_yes_and_no_but_nothing_else():
    reply = {"answers_command": True, "changes_match": False, "discovery_met": True, "conflicts": []}
    parsed = parse_review_reply(encode(reply), fact_handles=("f1",))
    assert (parsed.answers_command, parsed.changes_match, parsed.discovery_met) == ("yes", "no", "yes")
    for field, bad in (
        ("answers_command", 1),
        ("changes_match", "maybe"),
        ("discovery_met", "true"),
        ("answers_command", None),
    ):
        broken = {"answers_command": "yes", "changes_match": "yes", "discovery_met": None, "conflicts": [], field: bad}
        with pytest.raises(ReplyRefused):
            parse_review_reply(encode(broken), fact_handles=("f1",))


def test_review_reply_tolerates_one_object_envelope_and_bare_values():
    raw = (
        'Here is the review object: {"answers_command": yes, "changes_match": no, '
        '"discovery_met": "null", "conflicts": [{"caused_by":"draft",'
        '"draft_words":"quoted", "fact_handle":"none", "uncertain":"true"}]} explanation'
    )
    parsed = parse_review_reply(raw, fact_handles=("f1",))
    assert (parsed.answers_command, parsed.changes_match, parsed.discovery_met) == ("yes", "no", None)
    assert parsed.conflicts[0].fact is None
    assert parsed.conflicts[0].uncertain is True


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (
            """Here is the review of the draft:

* answers_command: yes
* changes_match: yes
* discovery_met: yes
* conflicts: []

The draft answers the player's command to look around ...""",
            ("yes", "yes", "yes"),
        ),
        (
            """Review:
- **answers_command**: **no**
- `changes_match`: `no`
- discovery_met: null
- conflicts: none
More explanation.""",
            ("no", "no", None),
        ),
        (
            """* answers_command: yes
* changes_match: no
* discovery_met: uncertain
* conflicts: []""",
            ("yes", "no", "uncertain"),
        ),
        (
            """* answers_command: yes

* changes_match: yes
* discovery_met: yes
* conflicts: []""",
            ("yes", "yes", "yes"),
        ),
    ],
)
def test_a_bullet_list_review_with_no_conflicts_is_read(raw, expected):
    parsed = parse_review_reply(raw)
    assert (parsed.answers_command, parsed.changes_match, parsed.discovery_met) == expected
    assert parsed.conflicts == ()


@pytest.mark.parametrize(
    "raw",
    [
        "* note: see below:\n* answers_command: yes\n* changes_match: yes\n* discovery_met: yes\n* conflicts: []",
        '* answers_command: "yesx\n* changes_match: yes\n* discovery_met: yes\n* conflicts: []',
        "* answers_command: yes\n* changes_match: yes\n* conflicts: []",
        "* answers_command: yes\n* answers_command: no\n* changes_match: yes\n* discovery_met: yes\n* conflicts: []",
        "* answers_command: maybe\n* changes_match: yes\n* discovery_met: yes\n* conflicts: []",
        "* answers_command: yes\n* changes_match: maybe\n* discovery_met: yes\n* conflicts: []",
        "* answers_command: yes\n* changes_match: yes\n* discovery_met: maybe\n* conflicts: []",
        "* answers_command: yes\n* changes_match: yes\n* discovery_met: yes\n* conflicts: [x]",
        "* answers_command: yes\n* changes_match: yes\n* discovery_met: yes\n* conflicts: []\n* nested",
        "* answers_command: yes\ncomment\n* changes_match: yes\n* discovery_met: yes\n* conflicts: []",
        "* answers_command: yes\n* changes_match: yes\n* discovery_met: yes\n* conflicts: []\n* note: []",
        "* answers_command: yes**\n* changes_match: yes\n* discovery_met: yes\n* conflicts: []",
        "* answers_command: abyes**\n* changes_match: yes\n* discovery_met: yes\n* conflicts: []",
        "First intro:\nSecond intro:\n"
        "* answers_command: yes\n* changes_match: yes\n* discovery_met: yes\n* conflicts: []",
        "",
        "Not an intro\n* answers_command: yes\n* changes_match: yes\n* discovery_met: yes\n* conflicts: []",
    ],
)
def test_a_bullet_list_review_is_refused_when_it_is_not_exactly_the_four_fields(raw):
    with pytest.raises(ReplyRefused) as caught:
        parse_review_reply(raw)
    assert caught.value.code == "bad_json"


def test_a_review_with_json_is_not_read_as_bullets():
    raw = """A stray { means JSON:
* answers_command: yes
* changes_match: yes
* discovery_met: yes
* conflicts: []"""
    with pytest.raises(ReplyRefused) as caught:
        parse_review_reply(raw)
    assert caught.value.code == "bad_json"

    parsed = parse_review_reply(encode(review_base()))
    assert (parsed.answers_command, parsed.changes_match, parsed.discovery_met) == ("yes", "yes", None)


@pytest.mark.parametrize("raw", ['prefix {"answers_command":"yes"', '{"answers_command":"yes"} {"x":1}'])
def test_review_reply_rejects_incomplete_or_extra_objects(raw):
    with pytest.raises(ReplyRefused) as caught:
        parse_review_reply(raw)
    assert caught.value.code == "bad_json"


def test_review_reply_accepts_fact_alias_and_rejects_both_aliases():
    value = {
        **review_base(),
        "conflicts": [{"caused_by": "draft", "draft_words": "x", "fact_handle": "f1", "uncertain": False}],
    }
    assert parse_review_reply(encode(value), fact_handles=("f1",)).conflicts[0].fact == "f1"
    value["conflicts"][0]["fact"] = "f1"
    refusal(parse_review_reply, value, "bad_value", "conflicts.0.fact")
