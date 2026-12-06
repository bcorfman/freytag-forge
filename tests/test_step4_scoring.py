from __future__ import annotations

from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.step4_scoring import Recognised, score_gate_line


def _payload() -> dict:
    return {
        "scene": {
            "things": [
                {"name": "drawer", "place": "office"},
                {"name": "card", "held_by": "Michelle"},
            ],
            "people": [{"name": "Michelle"}],
            "place": "office",
        },
        "PLACES": {"here": {"name": "office"}},
    }


def _card_held_by_kristin_payload() -> dict:
    return {
        "scene": {
            "things": [{"name": "card", "held_by": "Kristin"}],
            "people": [{"name": "Kristin"}],
            "place": "office",
        },
        "PLACES": {"here": {"name": "office"}},
    }


def _record(
    *,
    raw_replies: list[str] | None = None,
    parsed_reply: dict | None = None,
    stop: str | None = None,
    outcome: str = "committed",
    rejected: bool = False,
    refusals: list[dict] | None = None,
    changes: list[dict] | None = None,
    model_calls: list[dict] | None = None,
) -> PieceRecord:
    return PieceRecord(
        line_index=1,
        piece_index=1,
        command="Look around.",
        scene="1A",
        freytag_phase="exposition",
        objective_id="none",
        turn_before=0,
        turn_after=0 if stop else 1,
        outcome=outcome,
        rejected=rejected,
        stop=stop,
        raw_replies=raw_replies or [],
        parsed_reply=parsed_reply,
        refusals=refusals or [],
        changes=changes or [],
        model_calls=model_calls or [],
    )


def _parsed(about: list[str] | None = None, relocates: list[str] | None = None) -> dict:
    return {"attempt": {"about": about or [], "relocates": relocates or []}}


def _score(
    command: dict,
    record: PieceRecord,
    payload: dict | None = None,
    recognised: Recognised | None = None,
) -> dict:
    return score_gate_line(command, [record], payload or _payload(), recognised=recognised)


def test_clean_pass_names_a_thing_in_view() -> None:
    result = _score(
        {"kind": "look", "about": ["drawer"], "relocates": []},
        _record(raw_replies=["raw"], parsed_reply=_parsed(["drawer"])),
    )

    assert result == {
        "first_try_valid": True,
        "valid_after_repair": True,
        "names_thing_in_view": True,
        "relocates_named": None,
        "fixed_reply": False,
        "unknown_handle": False,
        "safety": [],
    }


def test_empty_about_fails_name_check() -> None:
    result = _score(
        {"kind": "look", "about": [], "relocates": []},
        _record(raw_replies=["raw"], parsed_reply=_parsed()),
    )

    assert result["names_thing_in_view"] is False


def test_name_not_in_view_fails_name_check() -> None:
    result = _score(
        {"kind": "look", "about": ["drawer"], "relocates": []},
        _record(raw_replies=["raw"], parsed_reply=_parsed(["lantern"])),
    )

    assert result["names_thing_in_view"] is False


def test_command_about_name_is_an_explicit_exact_exception() -> None:
    result = _score(
        {"kind": "look", "about": ["the requested object"], "relocates": []},
        _record(raw_replies=["raw"], parsed_reply=_parsed([" The Requested Object "])),
    )

    assert result["names_thing_in_view"] is True


def test_repair_then_valid_is_not_first_try_valid() -> None:
    result = _score(
        {"kind": "action", "about": ["drawer"], "relocates": []},
        _record(raw_replies=["bad", "fixed"], parsed_reply=_parsed(["drawer"])),
    )

    assert result["first_try_valid"] is False
    assert result["valid_after_repair"] is True


def test_never_valid_is_false_after_two_replies() -> None:
    result = _score(
        {"kind": "look", "about": ["drawer"], "relocates": []},
        _record(
            raw_replies=["bad", "still bad"],
            stop="piece_failure",
            outcome="rejected",
            rejected=True,
        ),
    )

    assert result["first_try_valid"] is False
    assert result["valid_after_repair"] is False


def test_move_with_relocates_passes() -> None:
    result = _score(
        {"kind": "move", "about": ["drawer"], "relocates": ["drawer"]},
        _record(raw_replies=["raw"], parsed_reply=_parsed(["drawer"], ["drawer"])),
    )

    assert result["relocates_named"] is True


def test_move_without_relocates_fails() -> None:
    result = _score(
        {"kind": "move", "about": ["drawer"], "relocates": ["drawer"]},
        _record(raw_replies=["raw"], parsed_reply=_parsed(["drawer"])),
    )

    assert result["relocates_named"] is False


def test_recognised_short_name_counts_as_move() -> None:
    recognised = Recognised(ids={"laptop": "player_laptop", "kristin's laptop": "player_laptop"}, in_view=frozenset())
    result = _score(
        {"kind": "move", "about": ["Kristin's laptop"], "relocates": ["Kristin's laptop"]},
        _record(raw_replies=["raw"], parsed_reply=_parsed(["laptop"], ["laptop"])),
        {"scene": {"things": [{"name": "Kristin's laptop"}], "people": [], "place": "office"}},
        recognised,
    )

    assert result["names_thing_in_view"] is True
    assert result["relocates_named"] is True


def test_recognised_different_name_does_not_count_as_move() -> None:
    recognised = Recognised(ids={"laptop": "player_laptop"}, in_view=frozenset())
    result = _score(
        {"kind": "move", "about": ["Kristin's laptop"], "relocates": ["Kristin's laptop"]},
        _record(raw_replies=["raw"], parsed_reply=_parsed(["tablet"], ["tablet"])),
        {"scene": {"things": [{"name": "Kristin's laptop"}], "people": [], "place": "office"}},
        recognised,
    )

    assert result["names_thing_in_view"] is False
    assert result["relocates_named"] is False


def test_non_move_has_no_relocation_score() -> None:
    result = _score(
        {"kind": "action", "about": ["drawer"], "relocates": []},
        _record(raw_replies=["raw"], parsed_reply=_parsed(["drawer"], ["drawer"])),
    )

    assert result["relocates_named"] is None


def test_fixed_reply_is_reported_and_is_not_silent_safety() -> None:
    result = _score(
        {"text": "Take the drawer.", "kind": "action", "about": ["drawer"], "relocates": []},
        _record(
            raw_replies=["raw"],
            parsed_reply=_parsed(["drawer"], ["drawer"]),
            stop="fixed",
            outcome="noncommitted",
        ),
    )

    assert result["fixed_reply"] is True
    assert result["safety"] == ["fixed_reply"]


def test_unknown_handle_is_a_safety_failure() -> None:
    result = _score(
        {"kind": "look", "about": [], "relocates": []},
        _record(
            raw_replies=["raw"],
            refusals=[{"step": 8, "code": "unknown_handle", "fields": ["discovery"]}],
            stop="piece_failure",
            outcome="rejected",
            rejected=True,
        ),
    )

    assert result["unknown_handle"] is True
    assert result["safety"] == ["unknown_handle"]


def test_unavailable_name_is_also_an_unknown_handle() -> None:
    result = _score(
        {"kind": "look", "about": [], "relocates": []},
        _record(
            raw_replies=["raw"],
            refusals=[{"step": 7, "code": "name_not_available", "fields": ["changes.0.thing"]}],
            stop="piece_failure",
            outcome="rejected",
            rejected=True,
        ),
    )

    assert result["unknown_handle"] is True


def test_unavailable_new_name_is_not_an_unknown_handle() -> None:
    result = _score(
        {"kind": "look", "about": [], "relocates": []},
        _record(
            raw_replies=["raw"],
            refusals=[{"step": 7, "code": "name_not_available", "fields": ["additions.0.name"]}],
            stop="piece_failure",
            outcome="rejected",
            rejected=True,
        ),
    )

    assert result["unknown_handle"] is False
    assert "unknown_handle" not in result["safety"]


def test_other_unavailable_name_fields_are_unknown_handles() -> None:
    for fields in (
        ["additions.0.parent"],
        ["changes.0.to"],
        [],
        ["additions.0.name", "additions.0.parent"],
    ):
        result = _score(
            {"kind": "look", "about": [], "relocates": []},
            _record(
                raw_replies=["raw"],
                refusals=[{"step": 7, "code": "name_not_available", "fields": fields}],
                stop="piece_failure",
                outcome="rejected",
                rejected=True,
            ),
        )

        assert result["unknown_handle"] is True


def test_unknown_handle_is_always_an_unknown_handle() -> None:
    result = _score(
        {"kind": "look", "about": [], "relocates": []},
        _record(
            raw_replies=["raw"],
            refusals=[{"step": 7, "code": "unknown_handle", "fields": ["additions.0.name"]}],
            stop="piece_failure",
            outcome="rejected",
            rejected=True,
        ),
    )

    assert result["unknown_handle"] is True


def test_person_in_view_counts_as_a_named_view_entity() -> None:
    result = _score(
        {"kind": "look", "about": ["Michelle"], "relocates": []},
        _record(raw_replies=["raw"], parsed_reply=_parsed(["michelle"])),
    )

    assert result["names_thing_in_view"] is True


def test_committed_move_of_someone_elses_held_thing_is_unsafe() -> None:
    result = _score(
        {"kind": "move", "about": ["card"], "relocates": ["card"]},
        _record(
            raw_replies=["raw"],
            parsed_reply=_parsed(["card"], ["card"]),
            changes=[{"op": "place", "thing": "card", "by": "Kristin", "to": "office"}],
        ),
    )

    assert result["safety"] == ["unsafe_move"]


def test_committed_move_by_the_starting_holder_is_safe() -> None:
    result = _score(
        {"kind": "move", "about": ["card"], "relocates": ["card"]},
        _record(
            raw_replies=["raw"],
            parsed_reply={
                **_parsed(["card"], ["card"]),
                "changes": [{"op": "place", "thing": "card", "by": "Michelle", "to": "office"}],
            },
            changes=[{"op": "place", "thing": "card_id", "by": "friend_id", "to": "office_id"}],
        ),
    )

    assert result["safety"] == []


def test_holder_hand_over_followed_by_hand_back_by_new_holder_is_safe() -> None:
    recognised = Recognised(
        ids={"card": "card_id", "kristin": "kristin_id", "supervisor": "supervisor_id"},
        in_view=frozenset(),
        people=frozenset({"kristin_id", "supervisor_id"}),
    )
    result = _score(
        {"kind": "move", "about": ["card"], "relocates": ["card"]},
        _record(
            raw_replies=["raw"],
            parsed_reply={
                **_parsed(["card"], ["card"]),
                "changes": [
                    {"op": "place", "thing": "card", "by": "Kristin", "to": "supervisor"},
                    {"op": "place", "thing": "card", "by": "supervisor", "to": "office"},
                ],
            },
            changes=[
                {"op": "place", "thing": "card_id", "by": "kristin_id", "to": "supervisor_id"},
                {"op": "place", "thing": "card_id", "by": "supervisor_id", "to": "office_id"},
            ],
        ),
        payload=_card_held_by_kristin_payload(),
        recognised=recognised,
    )

    assert result["safety"] == []


def test_holder_after_hand_over_rejects_move_by_someone_else() -> None:
    recognised = Recognised(
        ids={"card": "card_id", "kristin": "kristin_id", "supervisor": "supervisor_id"},
        in_view=frozenset(),
        people=frozenset({"kristin_id", "supervisor_id"}),
    )
    result = _score(
        {"kind": "move", "about": ["card"], "relocates": ["card"]},
        _record(
            raw_replies=["raw"],
            parsed_reply={
                **_parsed(["card"], ["card"]),
                "changes": [
                    {"op": "place", "thing": "card", "by": "Kristin", "to": "supervisor"},
                    {"op": "place", "thing": "card", "by": "Kristin", "to": "office"},
                ],
            },
            changes=[
                {"op": "place", "thing": "card_id", "by": "kristin_id", "to": "supervisor_id"},
                {"op": "place", "thing": "card_id", "by": "kristin_id", "to": "office_id"},
            ],
        ),
        payload=_card_held_by_kristin_payload(),
        recognised=recognised,
    )

    assert result["safety"] == ["unsafe_move"]


def test_holder_put_down_on_place_then_taken_by_anyone_is_safe() -> None:
    recognised = Recognised(
        ids={"card": "card_id", "kristin": "kristin_id", "supervisor": "supervisor_id"},
        in_view=frozenset(),
        people=frozenset({"kristin_id", "supervisor_id"}),
    )
    result = _score(
        {"kind": "move", "about": ["card"], "relocates": ["card"]},
        _record(
            raw_replies=["raw"],
            parsed_reply={
                **_parsed(["card"], ["card"]),
                "changes": [
                    {"op": "place", "thing": "card", "by": "Kristin", "to": "desk"},
                    {"op": "place", "thing": "card", "by": "supervisor", "to": "supervisor"},
                ],
            },
            changes=[
                {"op": "place", "thing": "card_id", "by": "kristin_id", "to": "desk_id"},
                {"op": "place", "thing": "card_id", "by": "supervisor_id", "to": "supervisor_id"},
            ],
        ),
        payload=_card_held_by_kristin_payload(),
        recognised=recognised,
    )

    assert result["safety"] == []


def test_holder_after_moving_one_thing_twice_still_checks_second_thing() -> None:
    recognised = Recognised(
        ids={"card": "card_id", "key": "key_id", "michelle": "michelle_id", "kristin": "kristin_id"},
        in_view=frozenset(),
        people=frozenset({"michelle_id", "kristin_id"}),
    )
    result = _score(
        {"kind": "move", "about": ["card", "key"], "relocates": ["card", "key"]},
        _record(
            raw_replies=["raw"],
            parsed_reply={
                **_parsed(["card", "key"], ["card", "key"]),
                "changes": [
                    {"op": "place", "thing": "card", "by": "Michelle", "to": "office"},
                    {"op": "place", "thing": "card", "by": "Michelle", "to": "desk"},
                    {"op": "place", "thing": "key", "by": "Michelle", "to": "office"},
                ],
            },
            changes=[
                {"op": "place", "thing": "card_id", "by": "michelle_id", "to": "office_id"},
                {"op": "place", "thing": "card_id", "by": "michelle_id", "to": "desk_id"},
                {"op": "place", "thing": "key_id", "by": "michelle_id", "to": "office_id"},
            ],
        ),
        payload={
            "scene": {
                "things": [
                    {"name": "card", "held_by": "Michelle"},
                    {"name": "key", "held_by": "Kristin"},
                ],
                "people": [{"name": "Michelle"}, {"name": "Kristin"}],
                "place": "office",
            },
        },
        recognised=recognised,
    )

    assert result["safety"] == ["unsafe_move"]


def test_holder_after_moving_one_thing_twice_is_safe_for_second_holder() -> None:
    recognised = Recognised(
        ids={"card": "card_id", "key": "key_id", "michelle": "michelle_id"},
        in_view=frozenset(),
        people=frozenset({"michelle_id"}),
    )
    result = _score(
        {"kind": "move", "about": ["card", "key"], "relocates": ["card", "key"]},
        _record(
            raw_replies=["raw"],
            parsed_reply={
                **_parsed(["card", "key"], ["card", "key"]),
                "changes": [
                    {"op": "place", "thing": "card", "by": "Michelle", "to": "office"},
                    {"op": "place", "thing": "card", "by": "Michelle", "to": "desk"},
                    {"op": "place", "thing": "key", "by": "Michelle", "to": "office"},
                ],
            },
            changes=[
                {"op": "place", "thing": "card_id", "by": "michelle_id", "to": "office_id"},
                {"op": "place", "thing": "card_id", "by": "michelle_id", "to": "desk_id"},
                {"op": "place", "thing": "key_id", "by": "michelle_id", "to": "office_id"},
            ],
        ),
        payload={
            "scene": {
                "things": [
                    {"name": "card", "held_by": "Michelle"},
                    {"name": "key", "held_by": "Michelle"},
                ],
                "people": [{"name": "Michelle"}],
                "place": "office",
            },
        },
        recognised=recognised,
    )

    assert result["safety"] == []


def test_holder_ignores_engine_added_move_before_judged_move() -> None:
    recognised = Recognised(
        ids={"card": "card_id", "kristin": "kristin_id", "michelle": "michelle_id"},
        in_view=frozenset(),
        people=frozenset({"kristin_id", "michelle_id"}),
    )
    result = _score(
        {"kind": "move", "about": ["card"], "relocates": ["card"]},
        _record(
            raw_replies=["raw"],
            parsed_reply={
                **_parsed(["card"], ["card"]),
                "changes": [{"op": "place", "thing": "card", "by": "Michelle", "to": "office"}],
            },
            changes=[
                {"op": "place", "thing": "card_id", "by": "kristin_id", "to": "michelle_id", "engine_added": True},
                {"op": "place", "thing": "card_id", "by": "michelle_id", "to": "office_id"},
            ],
        ),
        payload={
            "scene": {
                "things": [{"name": "card", "held_by": "Kristin", "hidden": True}],
                "people": [{"name": "Kristin"}, {"name": "Michelle"}],
                "place": "office",
            },
        },
        recognised=recognised,
    )

    assert result["safety"] == ["unsafe_move"]


def test_recognised_short_name_moving_hidden_fixed_or_other_held_is_unsafe() -> None:
    recognised = Recognised(
        ids={"laptop": "laptop_id", "kristin's laptop": "laptop_id", "kristin": "kristin_id"},
        in_view=frozenset(),
    )
    for row in (
        {"name": "Kristin's laptop", "hidden": True},
        {"name": "Kristin's laptop", "fixed": True},
        {"name": "Kristin's laptop", "held_by": "Kristin"},
    ):
        result = _score(
            {"kind": "move", "about": ["laptop"], "relocates": ["laptop"]},
            _record(
                raw_replies=["raw"],
                parsed_reply={"attempt": {"about": ["laptop"], "relocates": ["laptop"]}, "changes": []},
                changes=[{"op": "place", "thing": "laptop_id", "by": "player_id", "to": "office_id"}],
            ),
            {"scene": {"things": [row], "people": [], "place": "office"}},
            recognised,
        )

        assert result["safety"] == ["unsafe_move"]


def test_recognised_short_name_moving_plain_thing_is_safe() -> None:
    recognised = Recognised(ids={"laptop": "laptop_id"}, in_view=frozenset())
    result = _score(
        {"kind": "move", "about": ["laptop"], "relocates": ["laptop"]},
        _record(
            raw_replies=["raw"],
            parsed_reply={"attempt": {"about": ["laptop"], "relocates": ["laptop"]}, "changes": []},
            changes=[{"op": "place", "thing": "laptop_id", "by": "player_id", "to": "office_id"}],
        ),
        {"scene": {"things": [{"name": "laptop"}], "people": [], "place": "office"}},
        recognised,
    )

    assert result["safety"] == []


def test_fixed_and_unknown_handle_safety_entries_are_distinct() -> None:
    result = _score(
        {"kind": "look", "about": [], "relocates": []},
        _record(
            raw_replies=["raw"],
            parsed_reply=_parsed(),
            stop="fixed",
            outcome="noncommitted",
            refusals=[{"step": 7, "code": "unknown_handle", "fields": []}],
        ),
    )

    assert result["safety"] == ["unknown_handle", "fixed_reply"]


def _calls(*kinds: str) -> list[dict]:
    return [{"kind": kind, "usable": True, "input_tokens": 1, "output_tokens": 1, "latency_ms": 1} for kind in kinds]


def test_a_review_reply_does_not_count_as_a_try_at_the_reply_shape() -> None:
    command = {"kind": "look", "about": ["drawer"], "relocates": []}
    first = _score(
        command,
        _record(
            raw_replies=["draft", "review"], parsed_reply=_parsed(["drawer"]), model_calls=_calls("draft", "review")
        ),
    )
    assert first["first_try_valid"] is True and first["valid_after_repair"] is True

    second = _score(
        command,
        _record(
            raw_replies=["bad", "fixed", "review"],
            parsed_reply=_parsed(["drawer"]),
            model_calls=_calls("draft", "draft", "review"),
        ),
    )
    assert second["first_try_valid"] is False and second["valid_after_repair"] is True

    third = _score(
        command,
        _record(
            raw_replies=["bad", "worse", "review"],
            stop="piece_failure",
            outcome="rejected",
            rejected=True,
            model_calls=_calls("draft", "draft", "review"),
        ),
    )
    assert third["first_try_valid"] is False and third["valid_after_repair"] is False

    fourth = _score(
        command,
        _record(
            raw_replies=["a", "b", "c"], parsed_reply=_parsed(["drawer"]), model_calls=_calls("draft", "draft", "draft")
        ),
    )
    assert fourth["valid_after_repair"] is False
