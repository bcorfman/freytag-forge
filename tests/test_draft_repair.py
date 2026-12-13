from __future__ import annotations

import json

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_repair import REPAIR_LINES, TRAVEL_LINES, repair_payload
from storygame.runtime.draft_request import ALWAYS_LINES, CONDITIONAL_LINES, TRIGGERS
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.engine_text import protagonist_name
from tests.test_draft_discovery import _reply as discovery_reply
from tests.test_draft_discovery import _state_with_offer
from tests.test_draft_turn import payload, reply, state_for


def _damage_reply(value):
    return json.dumps(reply(changes=[{"op": "damage", "thing": "t", "by": "b", "value": value}]))


def test_damage_retry_uses_specific_problem_for_disallowed_damage():
    result = repair_payload(
        {"instructions": ["base instruction"]},
        previous_reply=_damage_reply("gone"),
        refusals=[{"step": 1, "code": "bad_value", "fields": ["changes.0.value"]}],
    )

    assert result["repair"]["problems"] == [
        {
            "field": "changes.0.value",
            "problem": (
                "This field has a value that is not allowed. Use damage only for destroyed or incapacitated. "
                "Otherwise remove that change and keep the rest of your reply."
            ),
        }
    ]


def test_damage_retry_keeps_other_bad_value_problem():
    result = repair_payload(
        {"instructions": ["base instruction"]},
        previous_reply=_damage_reply("gone"),
        refusals=[{"step": 1, "code": "bad_value", "fields": ["changes.0.thing"]}],
    )

    assert result["repair"]["problems"] == [
        {"field": "changes.0.thing", "problem": "This field has a value that is not allowed."}
    ]


def test_damage_retry_allowed_value_does_not_use_specific_problem():
    result = repair_payload(
        {"instructions": ["base instruction"]},
        previous_reply=_damage_reply("destroyed"),
        refusals=[{"step": 1, "code": "bad_value", "fields": ["changes.0.value"]}],
    )

    assert result["repair"]["problems"] == [
        {"field": "changes.0.value", "problem": "This field has a value that is not allowed."}
    ]


def test_player_named_missing_thing_gets_the_concrete_repair():
    state = state_for()
    result = repair_payload(
        {"instructions": [], "command": "Look for a glass."},
        previous_reply="{}",
        refusals=[{"step": 7, "code": "player_named_creation", "fields": ["additions.0.name"]}],
        state=state,
        first_reply={"additions": [{"name": "a glass"}]},
    )

    problem = result["repair"]["problems"][0]["problem"]
    assert problem == f"There is no glass here. Show {protagonist_name(state.package)} look for it and not find it."


def test_unlisted_player_named_thing_gets_the_concrete_repair():
    state = state_for()

    def problem(name):
        result = repair_payload(
            {"instructions": [], "command": "Pour a glass of water at the sink."},
            previous_reply="{}",
            refusals=[{"step": 7, "code": "name_not_available", "fields": ["additions.0.name"]}],
            state=state,
            first_reply={"additions": [{"name": name}]},
        )
        return result["repair"]["problems"][0]["problem"]

    assert problem("glass").startswith("There is no glass here. Show")
    assert problem("pliers") == "That name is not available."


def test_repair_request_adds_only_problems():
    state = state_for()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "raw": "{"},
            {"kind": "draft", "piece": 1, "reply": reply()},
        ]
    )
    result = run_draft_line(state, "Inspect the back door.", fake)
    repair = fake.log[1]["payload"]
    assert repair["repair"]["previous_reply"] == "{"
    assert repair["repair"]["problems"] == [{"field": "", "problem": "The reply was not valid JSON."}]
    assert repair["command"] == "Inspect the back door."
    assert result.records[0].repair.attempted


def test_repair_keeps_the_discovery_when_no_problem_names_it():
    state = _state_with_offer()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": discovery_reply(discovery="o1")},
            {
                "kind": "review",
                "piece": 1,
                "reply": {"answers_command": "no", "changes_match": "yes", "discovery_met": "yes", "conflicts": []},
            },
            {"kind": "draft", "piece": 1, "reply": discovery_reply()},
        ]
    )

    result = run_draft_line(state, "Inspect the drawer.", fake)

    assert result.records[0].discovery.requested == "o1"
    assert result.records[0].discovery.granted is False


def test_repair_drops_the_discovery_when_a_problem_names_it():
    state = _state_with_offer()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": discovery_reply(discovery="o1")},
            {
                "kind": "review",
                "piece": 1,
                "reply": {"answers_command": "yes", "changes_match": "yes", "discovery_met": "no", "conflicts": []},
            },
            {"kind": "draft", "piece": 1, "reply": discovery_reply()},
        ]
    )

    result = run_draft_line(state, "Inspect the drawer.", fake)

    assert result.records[0].discovery is None


def test_one_repair_per_line():
    state = state_for()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "raw": "{"},
            {"kind": "draft", "piece": 1, "raw": "{"},
        ]
    )
    result = run_draft_line(state, "Inspect the back door.", fake)
    assert len(fake.log) == 2
    assert sum("repair" in call["payload"] for call in fake.log) == 1
    assert result.records[0].repair.attempted


def test_repaired_line_matches_clean_line():
    repaired_state = state_for("lighthouse-keeper")
    clean_state = state_for("lighthouse-keeper")
    repaired = run_draft_line(
        repaired_state,
        "Inspect the parlour.",
        FakeModel([{"kind": "draft", "piece": 1, "raw": "{"}, {"kind": "draft", "piece": 1, "reply": reply()}]),
    )
    clean = run_draft_line(
        clean_state,
        "Inspect the parlour.",
        FakeModel([{"kind": "draft", "piece": 1, "reply": reply()}]),
    )
    assert repaired.records[0].outcome == clean.records[0].outcome
    assert payload(repaired_state) == payload(clean_state)


def test_call_limit():
    state = state_for()
    fake = FakeModel([])
    result = run_draft_line(state, "Inspect the back door.", fake, calls_used=4)
    assert not fake.log
    assert result.records[0].stopped_by_call_limit
    assert result.records[0].fallback


def test_near_miss_hint_sent_and_recorded():
    state = state_for()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": reply(discovery="o:k_sl_1a_b_r0")},
            {
                "kind": "review",
                "piece": 1,
                "reply": {
                    "answers_command": "yes",
                    "changes_match": "yes",
                    "discovery_met": "no",
                    "conflicts": [],
                },
            },
            {"kind": "draft", "piece": 1, "reply": reply()},
        ]
    )
    result = run_draft_line(state, "Run my fingers along the underside of the drawer.", fake)
    assert any(
        line.startswith("Show one thing the player notices about ") for line in fake.log[2]["payload"]["instructions"]
    )
    assert result.records[0].cues and result.records[0].cues[-1].kind == "near_miss"


def test_every_repair_line_has_a_trigger():
    assert set(TRIGGERS) == {trigger for trigger, _line in CONDITIONAL_LINES}
    assert all(line in {candidate for _trigger, candidate in CONDITIONAL_LINES} for line in REPAIR_LINES)
    assert all(trigger for trigger, _line in TRAVEL_LINES)
    assert all(line for _trigger, line in TRAVEL_LINES)
    assert all(
        line in ALWAYS_LINES or any(line == candidate for _trigger, candidate in CONDITIONAL_LINES)
        for line in ALWAYS_LINES
    )
