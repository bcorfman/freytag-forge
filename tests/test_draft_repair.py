from __future__ import annotations

# ruff: noqa: E501
import json
from types import SimpleNamespace

from storygame.runtime.draft_additions import _name_words_in_command, _without_possessive
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_repair import REPAIR_LINES, TRAVEL_LINES, repair_payload, travel_repair_lines
from storygame.runtime.draft_request import ALWAYS_LINES, CONDITIONAL_LINES, TRIGGERS
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.engine_text import protagonist_name
from tests.story_words import sw
from tests.test_draft_discovery import _reply as discovery_reply
from tests.test_draft_discovery import _state_with_offer
from tests.test_draft_turn import payload, reply, state_for


def _damage_reply(value):
    return json.dumps(reply(changes=[{"op": "damage", "thing": "t", "by": "b", "value": value}]))


M4_10_S3_RAW = sw(
    r"""{"prose":"$player.first walks over to the shelf and straightens the lake photograph, which is slightly askew. The pear-shaped magnet still holds it firmly in place. The photo shows a happy memory of her and $friend.first at a lake, but $player.first's mind is preoccupied with the present situation. She glances around the kitchen, taking in the disarray and searching for any signs of what might have happened to $friend.first.","attempt":{"about":["lake photograph","$player.first"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"place","thing":"lake photograph","to":"shelf","by":"$player.first"}],"commitments":[],"discovery":null}"""
)
M4_16_S1_RAW = sw(
    r"""{"prose":"$player.first picks up the mug of tea from $friend.first's workstation and walks over to the sink to rinse it, but her eyes keep drifting back to the overturned chair and the scattered manuscript pages. She turns on the faucet, and the sound of running water fills the kitchen. As she rinses the mug, she can't shake off the feeling that something is off. The kitchen is usually tidy, but now it looks like $friend.first left in a hurry.","attempt":{"about":["mug of tea","sink"],"relocates":["mug of tea"]},"clarify":[],"additions":[],"changes":[{"op":"place","thing":"mug of tea","to":"sink","by":"$player.first"}],"commitments":[],"discovery":null}"""
)
M4_12_S1_RAW = sw(
    r"""{"prose":"$player.first wipes the screen of $friend.first's phone, which she holds, with her thumb. The screen flickers to life, showing the lock screen and a few notifications, but nothing that immediately explains what happened to $friend.first.","attempt":{"about":["$friend.first's phone"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"place","thing":"$friend.first's phone screen","to":"on","by":"$player.first"}],"commitments":[],"discovery":"o7"}"""
)


def _retry_payload(command, raw):
    fake = FakeModel(
        [{"kind": "draft", "piece": 1, "raw": raw.replace('\\"', '"')}, {"kind": "draft", "piece": 1, "reply": reply()}]
    )
    run_draft_line(state_for(), command, fake)
    return fake.log[1]["payload"]


def test_a_thing_placed_on_an_untracked_name_gets_no_notice_about_line():
    for raw, command in (
        (M4_10_S3_RAW, "Straighten the lake photograph on the shelf."),
        (M4_16_S1_RAW.replace("sink", "shelf"), "Rinse the mug of tea on the shelf."),
    ):
        payload = _retry_payload(command, raw)
        assert not any("notices about" in line for line in payload["instructions"])


def test_a_person_sent_to_an_unknown_place_is_dropped_without_repair():
    state = state_for()
    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(
                    changes=[
                        {"op": "place", "thing": sw("$player.first"), "to": "hidden cove", "by": sw("$player.first")}
                    ]
                ),
            },
            {"kind": "draft", "piece": 1, "reply": reply()},
        ]
    )
    result = run_draft_line(state, "Walk there.", fake)
    assert len(fake.log) == 1
    assert result.records[0].outcome == "committed"
    assert [item.model_dump() for item in result.records[0].dropped_moves] == [
        {"person": sw("$player.first"), "target": "hidden cove", "reason": "no_such_place"}
    ]


def test_travel_notice_requires_each_name_change_guard(monkeypatch):
    state = state_for()
    first_reply = {
        "changes": [{"op": "place", "thing": sw("$player.first"), "to": "hidden cove", "by": sw("$player.first")}]
    }
    refusal = {"code": "name_not_available", "fields": ["changes.0.to"]}
    assert any("notices about" in line for line in travel_repair_lines(state, first_reply, [refusal], offered_ids=()))
    for bad_reply, bad_refusal in (
        (first_reply, {"code": "other_refusal", "fields": ["changes.0.to"]}),
        ({"changes": [{**first_reply["changes"][0], "op": "state"}]}, refusal),
        (first_reply, {"code": refusal["code"], "fields": ["changes.0.thing"]}),
        ({"changes": [{**first_reply["changes"][0], "thing": "unknown thing"}]}, refusal),
    ):
        assert not any(
            "notices about" in line for line in travel_repair_lines(state, bad_reply, [bad_refusal], offered_ids=())
        )
    monkeypatch.setattr(
        "storygame.runtime.draft_repair.bind_name",
        lambda _state, _name: SimpleNamespace(status="unavailable", entity_id="player"),
    )
    assert not any(
        "notices about" in line for line in travel_repair_lines(state, first_reply, [refusal], offered_ids=())
    )
    monkeypatch.setattr(
        "storygame.runtime.draft_repair.bind_name",
        lambda _state, _name: SimpleNamespace(status="bound", entity_id="captives"),
    )
    assert any("notices about" in line for line in travel_repair_lines(state, first_reply, [refusal], offered_ids=()))


def test_a_missing_name_loses_its_leading_possessive():
    payload = _retry_payload(
        "Hang my coat on the back door.", M4_10_S3_RAW.replace("lake photograph", sw("$player.first's coat"))
    )
    assert payload["repair"]["problems"] == [
        {
            "field": "changes.0.thing",
            "problem": sw("There is no coat here. Show $player.first look for it and not find it."),
        }
    ]


def test_a_piece_of_a_known_thing_is_not_called_missing():
    state = state_for()
    assert _without_possessive(sw("$friend.first's phone screen"), state) is None
    payload = repair_payload(
        {"instructions": [], "command": sw("Wipe $friend.first's phone screen.")},
        previous_reply="{}",
        refusals=[{"step": 7, "code": "name_not_available", "fields": ["changes.0.thing"]}],
        state=state,
        first_reply=json.loads(M4_12_S1_RAW.replace('\\"', '"')),
    )
    assert not any(
        "There is no" in row["problem"] and "screen" in row["problem"] for row in payload["repair"]["problems"]
    )


def test_a_single_unknown_word_is_still_called_missing():
    state = state_for()
    payload = repair_payload(
        {"instructions": [], "command": "Look for a glass."},
        previous_reply="{}",
        refusals=[{"step": 7, "code": "name_not_available", "fields": ["changes.0.thing"]}],
        state=state,
        first_reply={"changes": [{"thing": "glass"}]},
    )
    assert payload["repair"]["problems"][0]["problem"].startswith("There is no glass here.")


def test_possessive_stripping_is_shared(monkeypatch):
    assert _without_possessive("") == ""
    assert _without_possessive(sw("$player.first's coat")) == "coat"
    assert _without_possessive("my coat") == "coat"
    assert _without_possessive("the nurse's badge") == "badge"
    assert _without_possessive("the coat") == "coat"
    assert _without_possessive("my", state_for()) == ""
    assert _without_possessive("coat") == "coat"
    assert _without_possessive("front hall") == "front hall"
    assert _name_words_in_command(sw("$player.first's coat"), ("hang", "my", "coat", "on", "the", "hook"))

    def ambiguous_prefix(state, name):
        return SimpleNamespace(status="ambiguous" if name == "known fragment" else "unavailable")

    monkeypatch.setattr("storygame.runtime.draft_additions.bind_name", ambiguous_prefix)
    assert _without_possessive("known fragment detail", state_for()) == "known fragment detail"


def test_a_bound_single_word_is_not_called_missing():
    assert _without_possessive("phone", state_for()) is None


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


def test_missing_player_named_name_ignores_unrelated_refusal_fields():
    state = state_for()
    result = repair_payload(
        {"instructions": [], "command": "Look for a glass."},
        previous_reply="{}",
        refusals=[{"step": 7, "code": "name_not_available", "fields": ["other.0.name"]}],
        state=state,
        first_reply={"other": [{"name": "glass"}]},
    )

    assert result["repair"]["problems"] == [{"field": "other.0.name", "problem": "That name is not available."}]


def test_repair_name_routing_keeps_malformed_fields_on_the_fallback_path():
    state = state_for()

    def problem(field, reply, *, code="name_not_available", command="Look for a glass.", with_state=True):
        result = repair_payload(
            {"instructions": [], "command": command},
            previous_reply="{}",
            refusals=[{"step": 7, "code": code, "fields": [field]}],
            state=state if with_state else None,
            first_reply=reply,
        )
        return result["repair"]["problems"][0]["problem"]

    fallback = "That name is not available."
    assert problem("additions.x.name", {"additions": [{"name": "glass"}]}) == fallback
    assert problem("changes.0.name", {"changes": [{"name": "glass"}]}) == fallback
    assert problem("changes.1.thing", {"changes": [{"thing": "glass"}]}) == fallback
    assert problem("changes.x.thing", {"changes": [{"thing": "glass"}]}) == fallback
    assert problem("changes.0.thing", {"changes": {0: {"thing": "glass"}}}) == fallback
    assert problem("changes.0.thing", {"changes": [None]}) == fallback
    assert problem("changes.0.thing", {"changes": [{"thing": 7}]}) == fallback
    assert problem("changes.0.by", {"changes": [{"by": 7}]}) == fallback
    assert (
        problem(
            "changes.0.thing",
            {"changes": [{"thing": "glass", "value": "on"}]},
            with_state=False,
        )
        == fallback
    )
    assert (
        problem(
            "changes.0.by",
            {"changes": [{"thing": "glass", "by": sw("$player.first")}]},
            code="undeclared_state",
        )
        == "Use only a value listed in can_be for that thing."
    )
    assert (
        problem(
            "changes.0.thing",
            {"changes": [{"thing": "glass", "value": "on"}]},
            code="undeclared_state",
        )
        == "Use only a value listed in can_be for that thing."
    )
    assert (
        problem(
            "changes.0",
            {"changes": [{"thing": "glass", "value": "on"}]},
        )
        == fallback
    )
    assert (
        problem(
            "changes.0.by",
            {"changes": [{"thing": "glass", "by": sw("$player.first's observation")}]},
            with_state=False,
        )
        == fallback
    )
    assert (
        problem(
            "additions.0.by",
            {
                "additions": [{"name": "glass", "by": sw("$player.first's observation")}],
                "changes": [{"by": sw("$player.first's observation")}],
            },
        )
        == fallback
    )
    assert (
        problem(
            "changes.1.by",
            {"changes": [{"thing": "glass", "by": sw("$player.first's observation")}]},
        )
        == fallback
    )
    assert (
        problem(
            "changes.x.by",
            {"changes": [{"thing": "glass", "by": sw("$player.first's observation")}]},
        )
        == fallback
    )


def test_repair_state_routing_keeps_unreadable_state_changes_on_the_fallback_path():
    state = state_for()

    def problem(field, reply):
        result = repair_payload(
            {"instructions": [], "command": "Look at the sink."},
            previous_reply="{}",
            refusals=[{"step": 7, "code": "undeclared_state", "fields": [field]}],
            state=state,
            first_reply=reply,
        )
        return result["repair"]["problems"][0]["problem"]

    fallback = "Use only a value listed in can_be for that thing."
    assert problem("changes.x", {"changes": [{"thing": "glass", "value": "on"}]}) == fallback
    assert problem("changes.0", {"changes": {0: {"thing": "glass", "value": "on"}}}) == fallback
    assert problem("changes.0", {"changes": [None]}) == fallback
    assert problem("changes.0", {"changes": [{"thing": 7, "value": "on"}]}) == fallback
    assert problem("changes.0", {"changes": [{"thing": "glass", "value": 7}]}) == fallback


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
    assert result.records[0].discovery.granted is True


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

    assert result.records[0].discovery is not None
    assert result.records[0].discovery.granted is False


def test_one_repair_per_line():
    state = state_for()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "raw": "{"},
            {"kind": "draft", "piece": 1, "raw": "{"},
        ]
    )
    result = run_draft_line(state, "Hum a tune.", fake)
    assert len(fake.log) == 3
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


def test_denied_discovery_is_not_repaired_or_given_a_hint():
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
        ]
    )
    result = run_draft_line(state, "Run my fingers slowly along the underside of the drawer.", fake)
    assert len(fake.log) == 2
    assert result.records[0].cues == []


def test_every_repair_line_has_a_trigger():
    assert set(TRIGGERS) == {trigger for trigger, _line in CONDITIONAL_LINES}
    assert all(line in {candidate for _trigger, candidate in CONDITIONAL_LINES} for line in REPAIR_LINES)
    assert all(trigger for trigger, _line in TRAVEL_LINES)
    assert all(line for _trigger, line in TRAVEL_LINES)
    assert all(
        line in ALWAYS_LINES or any(line == candidate for _trigger, candidate in CONDITIONAL_LINES)
        for line in ALWAYS_LINES
    )


def test_an_undeclared_state_retry_names_the_thing_and_value():
    state = state_for()
    first_reply = json.loads(
        sw(
            r"""{"prose":"$player.first's hands shake as she tries to open $friend.first's phone, but she knows the passcode and """
            r"""types it in. The screen lights up, and she sees the text $friend.first sent her, the one she missed in the """
            r"""flurry of emergency """
            r"""alerts. It reads: 'They're watching. I have to go.'","attempt":{"about":["$friend.first's phone","$player.first"],"""
            r""""relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"$friend.first's phone","""
            r""""value":"on","by":"$player.first"}],"commitments":[],"discovery":"o7"}"""
        )
    )
    result = repair_payload(
        {"instructions": [], "command": sw("Open $friend.first's phone.")},
        previous_reply="{}",
        refusals=[{"step": 7, "code": "undeclared_state", "fields": ["changes.0"]}],
        state=state,
        first_reply=first_reply,
    )
    assert result["repair"]["problems"] == [
        {"field": "changes.0", "problem": sw("$friend.first's phone cannot be on. Remove that change.")}
    ]


def test_an_unreadable_undeclared_state_change_keeps_the_old_retry_text():
    result = repair_payload(
        {"instructions": []},
        previous_reply="{}",
        refusals=[{"step": 7, "code": "undeclared_state", "fields": ["changes.1"]}],
        first_reply={"changes": [{"thing": "phone", "value": "on"}]},
    )
    assert result["repair"]["problems"] == [
        {"field": "changes.1", "problem": "Use only a value listed in can_be for that thing."}
    ]


def test_a_state_change_by_a_non_person_gets_a_plain_retry_line():
    state = state_for()
    first_reply = json.loads(
        sw(
            r"""{"prose":"$player.first watches the shift supervisor for a reaction, trying to gauge their response to the """
            r"""situation. The supervisor seems focused on their work, but $player.first notices a slight twitch in their eye, """
            r"""suggesting they might be hiding something. $theorist.first stands nearby, observing the scene with """
            r"""interest.","attempt":{"""
            r""""about":["shift supervisor","$player.first"],"relocates":[]},"clarify":[],"additions":[{"ref":"new1","""
            r""""name":"nervous glance","kind":"thing","parent":"shift supervisor","description":"a brief, nervous """
            r"""glance"}],"changes":[{"op":"state","thing":"shift supervisor","value":"nervous","by":"""
            r""""$player.first's observation"}],"commitments":[],"discovery":null}"""
        )
    )
    result = repair_payload(
        {"instructions": [], "command": "Watch the supervisor for a reaction."},
        previous_reply="{}",
        refusals=[{"step": 7, "code": "name_not_available", "fields": ["changes.0.by"]}],
        state=state,
        first_reply=first_reply,
    )
    assert result["repair"]["problems"] == [
        {
            "field": "changes.0.by",
            "problem": (
                sw("$player.first's observation is not a person here. If no person makes this change, remove it.")
            ),
        }
    ]


def test_a_bound_by_name_keeps_the_old_retry_text():
    result = repair_payload(
        {"instructions": [], "command": sw("Watch $player.first.")},
        previous_reply="{}",
        refusals=[{"step": 7, "code": "name_not_available", "fields": ["changes.0.by"]}],
        state=state_for(),
        first_reply={"changes": [{"by": sw("$player.first")}]},
    )
    assert result["repair"]["problems"] == [{"field": "changes.0.by", "problem": "That name is not available."}]


def test_a_missing_thing_in_a_change_gets_the_look_for_it_line():
    state = state_for()
    first_reply = json.loads(
        sw(
            r"""{"prose":"$player.first rushes to the sink to pour a glass of water, but her eyes keep darting back to the """
            r"""disarray """
            r"""around $friend.first's workstation. The overturned chair and missing tablet and work bag only add to her """
            r"""growing unease. She fills a glass with water, but her hands are shaking, and she's not even sure why """
            r"""she's doing this - she doesn't feel thirsty, just frantic. The sound of sirens outside seems to be """
            r"""getting louder, and she wonders what's going on in the neighborhood. As she stands there, she calls out """
            r"""for $friend.nickname """
            r"""silence.","attempt":{"about":["sink","glass","water"],"relocates":["glass"]},"clarify":[],"""
            r""""additions":[],"changes":[{"op":"place","thing":"glass","to":"sink","by":"$player.first"},{"op":"state","""
            r""""thing":"glass","value":"full","by":"$player.first"}],"commitments":[],"discovery":null}"""
        )
    )
    result = repair_payload(
        {"instructions": [], "command": "Pour a glass of water at the sink."},
        previous_reply="{}",
        refusals=[{"step": 7, "code": "name_not_available", "fields": ["changes.0.thing"]}],
        state=state,
        first_reply=first_reply,
    )
    assert result["repair"]["problems"] == [
        {
            "field": "changes.0.thing",
            "problem": sw("There is no glass here. Show $player.first look for it and not find it."),
        }
    ]


def test_a_line_refused_twice_on_a_missing_thing_ends_with_the_failed_search_text():
    raw_reply = sw(
        r"""{"prose":"$player.first rushes to the sink to pour a glass of water, but her eyes keep drifting back to the """
        r"""signs of disarray in the kitchen. The forced back door, the overturned chair, and the missing tablet and """
        r"""work bag all scream that something is terribly wrong. She fills a glass with water, but her mind is """
        r"""elsewhere, consumed """
        r"""worry for $friend.first.","attempt":{"about":["sink","glass","water"],"relocates":["glass"]},"clarify":[],"""
        r""""additions":[],"changes":[{"op":"place","thing":"glass","to":"$player.first","by":"$player.first"}],"commitments":[],"""
        r""""discovery":null}"""
    )
    result = run_draft_line(
        state_for(),
        "Pour a glass of water at the sink.",
        FakeModel([{"kind": "draft", "piece": 1, "raw": raw_reply}] * 2),
    )
    assert "glass" in result.published
    assert not result.published.startswith("That did not work.")


def test_a_name_that_already_names_something_is_not_called_missing():
    state = state_for()
    first_reply = json.loads(
        sw(
            r"""{"prose":"$player.first heads out of the kitchen, into the front hall of $friend.first's house, still calling for """
            r"""$friend.nickname, but there is no answer. The front hall is empty and quiet, a stark contrast to the chaotic """
            r"""kitchen """
            r"""she just left.","""
            r""""attempt":{"about":["front hall"],"relocates":["$player.first"]},"clarify":[],"additions":[{"ref":"new1","""
            r""""name":"front hall","kind":"area","parent":"$friend.first's house","description":"A quiet and """
            r"""empty hallway"}],"""
            r""""changes":[{"op":"place","thing":"$player.first","to":"front hall","by":"$player.first"}],"commitments":[],"""
            r""""discovery":null,"PLACES":["$friend.first's kitchen","front hall","outside the house","$friend.first's house"]}"""
        )
    )
    result = repair_payload(
        {"instructions": [], "command": "Go to the front hall."},
        previous_reply="{}",
        refusals=[{"step": 7, "code": "name_not_available", "fields": ["additions.0.name"]}],
        state=state,
        first_reply=first_reply,
    )
    assert all("There is no front hall here" not in row["problem"] for row in result["repair"]["problems"])


def test_first_requests_are_unchanged_by_the_retry_changes():
    first_payload = {
        "instructions": ["original instruction"],
        "command": sw("Open $friend.first's phone."),
    }
    result = repair_payload(
        first_payload,
        previous_reply="{}",
        refusals=[{"step": 7, "code": "undeclared_state", "fields": ["changes.0"]}],
        state=state_for(),
        first_reply={"changes": [{"thing": sw("$friend.first's phone"), "value": "on"}]},
    )
    assert result["command"] == first_payload["command"]
    assert result["instructions"][: len(first_payload["instructions"])] == first_payload["instructions"]
