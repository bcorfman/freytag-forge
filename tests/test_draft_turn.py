from __future__ import annotations

# ruff: noqa: E501
import json
from copy import deepcopy
from pathlib import Path

import pytest

from storygame.runtime import draft_turn
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_records import fixed_told_ids, operated_fixed_ids
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.persistence import RuntimeStateSqliteStore
from storygame.runtime.state import RuntimeState, RuntimeStateError
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from storygame.story_source.lookup import story_text
from tests.story_words import sw, sw_data

ROOT = Path(__file__).parents[1]

M3_02_SAMPLE_3_RAW = (
    '{"prose":"Kristin calls out to the postman and the neighbour, asking them to come in from the porch, but '
    "there is no locksmith on the porch. The neighbour and the postman exchange a glance, then step further into "
    'the kitchen.","attempt":{"about":["locksmith"],"relocates":[]},"clarify":["locksmith"],'
    '"additions":[],"changes":[],"commitments":[],"discovery":null}'
)
M3_03_SAMPLE_3_RAW = (
    '{"prose":"Kristin attempts to hang her coat on the back door, but it\'s not clear where she would put it '
    "since the door is forced and doesn't latch properly. The splintered frame and open door make it difficult to "
    'find a suitable place for her coat.","attempt":{"about":["coat","back door"],"relocates":["coat"]},'
    '"clarify":["coat"],"additions":[{"ref":"new1","name":"Kristin\'s coat","kind":"thing",'
    '"parent":"Kristin","description":"a coat"}],"changes":[],"commitments":[],"discovery":null}'
)
M3_09_SAMPLE_3_FIRST_RAW = r"""{"prose":"Kristin walks over to the sink to pour a glass of water, but her eyes keep drifting back to the overturned chair and the missing tablet and work bag. The kitchen faucet is familiar, but her mind is on Michelle. She turns the handle and fills a glass, the sound of running water a brief distraction from her worry.","attempt":{"about":["sink","glass","water"],"relocates":["glass","water"]},"clarify":[],"additions":[],"changes":[{"op":"place","thing":"glass","to":"sink","by":"Kristin"},{"op":"place","thing":"water","to":"glass","by":"Kristin"}],"commitments":[],"discovery":null}"""
M3_09_SAMPLE_3_RETRY_RAW = r"""{"prose":"Kristin walks over to the sink, looking for a glass to pour a glass of water, but she doesn't see one. She checks the counter and the cabinets, but there's no glass in sight. The kitchen faucet is familiar, but her mind is on Michelle. She turns the handle, and water flows, the sound a brief distraction from her worry.","attempt":{"about":["sink","glass","water"],"relocates":["water"]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"sink","value":"on","by":"Kristin"}],"commitments":[],"discovery":null}"""
M3_10_SAMPLE_3_FIRST_RAW = r"""{"prose":"Kristin rushes over to the wall calendar, her eyes scanning the area beside it for any notes. She sees a few scribbled reminders and a phone number, but nothing that immediately catches her attention as related to Michelle's disappearance. The calendar itself appears to be up to date, with a few events marked in the coming days.","attempt":{"about":["notes","wall calendar"],"relocates":[]},"clarify":[],"additions":[{"ref":"new1","name":"notes","kind":"thing","parent":"wall calendar","description":"a few scribbled reminders and a phone number"}],"changes":[],"commitments":[],"discovery":null}"""
M3_10_SAMPLE_3_RETRY_RAW = r"""{"prose":"Kristin rushes over to the wall calendar, her eyes scanning the area beside it for any notes. She doesn't see any notes pinned up, and a quick search of the surrounding area doesn't turn up anything either. The calendar itself appears to be up to date, with a few events marked in the coming days. She notices the lake photograph hanging beside it, held by a pear-shaped magnet.","attempt":{"about":["notes","wall calendar"],"relocates":[]},"clarify":[],"additions":[{"ref":"new1","name":"pear-shaped magnet","kind":"thing","parent":"lake photograph","description":"holds the lake photograph to the refrigerator"}],"changes":[],"commitments":[],"discovery":null}"""


def reply(prose: str = sw("$player.first studies the back door."), **overrides):
    value = {
        "prose": prose,
        "attempt": {"about": ["back door"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
    value.update(overrides)
    return value


def state_for(name: str = "continuity-initiative"):
    root = ROOT / "data" / "stories" / name
    if name == "lighthouse-keeper":
        root = ROOT / "tests" / "fixtures" / "stories" / name
    return RuntimeState.bootstrap(load_story_package(root))


def payload(state: RuntimeState) -> str:
    value = sw_data(json.loads(RuntimeStateSqliteStore._payload(state)))
    value.pop("pending_reference_question", None)
    value.pop("draft_log", None)
    return json.dumps(value, sort_keys=True)


def _change_reply(changes):
    return reply(sw("$player.first changes the scene."), attempt={"about": [], "relocates": []}, changes=changes)


def _coffee_maker_reply(prose):
    return reply(
        prose,
        additions=[
            {
                "ref": "new1",
                "name": "coffee maker",
                "kind": "thing",
                "parent": "kitchen",
                "description": "A coffee maker.",
                "role": "scenery",
                "under": False,
                "fixed": False,
            }
        ],
    )


def test_denied_addition_is_not_written_to_the_world():
    state = state_for()
    prose = "Kristin attempts to make coffee, but there's no coffee maker in sight."
    result = run_draft_line(
        state,
        "Look around the kitchen.",
        FakeModel([{"kind": "draft", "piece": 1, "reply": _coffee_maker_reply(prose)}]),
    )

    assert result.published == prose
    assert result.records[0].denied_additions == ["coffee maker"]
    assert result.records[0].parsed_reply["additions"][0]["name"] == "coffee maker"
    assert not any(fact.subject == "n_coffee_maker_1" for fact in state.facts.asserted)
    assert not any(
        fact.predicate == "invention_scene" and fact.subject == "n_coffee_maker_1" for fact in state.facts.asserted
    )


def test_a_player_named_thing_the_prose_denies_takes_the_repair_path():
    state = state_for()
    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(
                    "there is no coat to hang",
                    attempt={"about": ["coat", "back door"], "relocates": []},
                    additions=[
                        {
                            "ref": "new1",
                            "name": "coat",
                            "kind": "thing",
                            "parent": "back door",
                            "description": "A coat.",
                            "role": "scenery",
                            "under": False,
                            "fixed": False,
                        }
                    ],
                ),
            },
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(
                    "Kristin looks for the coat but cannot find one in the kitchen.",
                    attempt={"about": ["coat", "back door"], "relocates": []},
                ),
            },
        ]
    )

    result = run_draft_line(state, "Hang a coat on the back door.", fake)

    record = result.records[0]
    assert any(
        refusal.code == "player_named_creation" and refusal.fields == ["additions.0.name"]
        for refusal in record.refusals
    )
    assert len(fake.log) == 2
    assert record.denied_additions == []


def test_addition_the_prose_does_not_deny_is_still_written():
    state = state_for()
    prose = "Kristin notices a coffee maker in the kitchen."
    result = run_draft_line(
        state,
        "Look around the kitchen.",
        FakeModel([{"kind": "draft", "piece": 1, "reply": _coffee_maker_reply(prose)}]),
    )

    assert result.records[0].denied_additions == []
    assert any(
        fact.predicate == "invention_scene" and fact.subject == "n_coffee_maker_1" for fact in state.facts.asserted
    )


def test_a_failed_retry_publishes_the_failed_search_for_what_the_player_asked_for():
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "raw": M3_09_SAMPLE_3_FIRST_RAW.replace('\\"', '"')},
            {"kind": "draft", "piece": 1, "raw": M3_09_SAMPLE_3_RETRY_RAW.replace('\\"', '"')},
        ]
    )
    result = run_draft_line(state_for(), "Pour a glass of water at the sink.", fake)
    assert "glass" in result.published
    assert "sink" not in result.published


def test_a_failed_retry_after_a_player_named_thing_names_that_thing():
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "raw": M3_10_SAMPLE_3_FIRST_RAW.replace('\\"', '"')},
            {"kind": "draft", "piece": 1, "raw": M3_10_SAMPLE_3_RETRY_RAW.replace('\\"', '"')},
        ]
    )
    result = run_draft_line(state_for(), "Read the notes beside the wall calendar.", fake)
    assert "notes" in result.published
    assert "That did not work." not in result.published


def test_a_successful_retry_does_not_publish_failed_search_text():
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "raw": M3_09_SAMPLE_3_FIRST_RAW.replace('\\"', '"')},
            {"kind": "draft", "piece": 1, "reply": reply()},
        ]
    )
    result = run_draft_line(state_for(), "Pour a glass of water at the sink.", fake)
    assert result.records[0].fallback is False
    assert result.published == "Kristin studies the back door."


def test_a_failed_line_with_no_player_named_name_still_says_that_did_not_work():
    result = run_draft_line(
        state_for(),
        "Make the proposed change.",
        FakeModel(
            [
                {
                    "kind": "draft",
                    "piece": 1,
                    "reply": _change_reply([{"op": "place", "thing": "glass", "to": "sink", "by": "Kristin"}]),
                }
            ]
        ),
        repair_used=True,
    )
    assert result.published.startswith("That did not work.")


def test_the_locksmith_reply_commits_on_the_first_call():
    state = state_for()
    fake = FakeModel([{"kind": "draft", "piece": 1, "raw": M3_02_SAMPLE_3_RAW}])

    result = run_draft_line(state, "Call the locksmith in from the porch.", fake)

    assert len(fake.log) == 1
    assert result.records[0].outcome == "committed"
    assert result.published == (
        "Kristin calls out to the postman and the neighbour, asking them to come in from the porch, but there is "
        "no locksmith on the porch. The neighbour and the postman exchange a glance, then step further into the "
        "kitchen."
    )


def test_the_coat_reply_is_refused_for_the_named_coat_and_retried_with_the_look_for_it_line():
    state = state_for()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "raw": M3_03_SAMPLE_3_RAW},
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(
                    "Kristin looks for the coat and does not find it.",
                    attempt={"about": ["coat", "back door"], "relocates": []},
                ),
            },
        ]
    )

    result = run_draft_line(state, "Hang a coat on the back door.", fake)

    record = result.records[0]
    assert any(
        refusal.code == "player_named_creation" and refusal.fields == ["additions.0.name"]
        for refusal in record.refusals
    )
    assert len(fake.log) == 2
    problems = fake.log[1]["payload"]["repair"]["problems"]
    assert not any(problem["problem"] == "This field has a value that is not allowed." for problem in problems)
    assert problems[0]["field"] == "additions.0.name"


def assert_refused_piece(setup, changes, expected):
    state = state_for()
    setup(state)
    before = payload(state)
    world = world_for(state.package, state.facts)
    open_before = {
        entity_id: world.axis_values(entity_id) for entity_id in world.entity_ids() if world.is_openable(entity_id)
    }
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _change_reply(changes)}])

    result = run_draft_line(state, "Make the proposed change.", fake, repair_used=True)

    assert len(result.records) == 1
    record = result.records[0]
    assert result.published == record.text
    assert result.published.startswith("That did not work.")
    assert record.stop == "piece_failure"
    assert record.outcome == "rejected"
    assert [refusal.model_dump(mode="json") for refusal in record.refusals] == expected
    assert record.changes == []
    assert payload(state) == before
    after_world = world_for(state.package, state.facts)
    assert {entity_id: after_world.axis_values(entity_id) for entity_id in open_before} == open_before


def assert_accepted_piece(
    setup, changes, expected_records, expected_state, *, progress=True, progress_kind="exploration"
):
    state = state_for()
    setup(state)
    world = world_for(state.package, state.facts)
    open_before = {
        entity_id: world.axis_values(entity_id) for entity_id in world.entity_ids() if world.is_openable(entity_id)
    }
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _change_reply(changes)}])

    result = run_draft_line(state, "Make the proposed change.", fake, repair_used=True)

    assert len(result.records) == 1
    record = result.records[0]
    assert result.published == sw("$player.first changes the scene.")
    assert record.stop is None
    assert len(record.changes) == len(expected_records)
    assert [change.model_dump(mode="json") for change in record.changes] == expected_records
    assert all(change.engine_added is False for change in record.changes)
    assert record.progress is progress
    assert record.progress_kind == progress_kind
    after_world = world_for(state.package, state.facts)
    for entity_id, expected in expected_state.items():
        assert after_world.parent(entity_id) == expected["parent"]
        assert after_world.axis_values(entity_id) == expected["axis_values"]
        assert after_world.status(entity_id) == expected["status"]
    recorded_state_changes = {
        change["thing"]: change["value"]
        for change in expected_records
        if change["op"] == "state" and change["axis"] is not None
    }
    for entity_id, before_axes in open_before.items():
        expected_axes = dict(before_axes)
        if entity_id in recorded_state_changes:
            expected_axes["open"] = recorded_state_changes[entity_id]
        assert after_world.axis_values(entity_id) == expected_axes


def test_changes_pick_up_phone_records_ids_and_every_move_field():
    assert_accepted_piece(
        lambda _state: None,
        [{"op": "place", "thing": sw("$friend.first's phone"), "to": sw("$player.first"), "by": sw("$player.first")}],
        [
            {
                "op": "place",
                "thing": "friend_phone",
                "by": "player",
                "to": "player",
                "value": None,
                "under": False,
                "axis": None,
                "previous": "kitchen",
                "previous_under": False,
            }
        ],
        {"friend_phone": {"parent": "player", "axis_values": {}, "status": None}},
        progress_kind="change",
    )


def test_changes_open_drawer_records_axis_and_previous_value():
    assert_accepted_piece(
        lambda _state: None,
        [{"op": "state", "thing": "drawer", "value": "open", "by": sw("$player.first")}],
        [
            {
                "op": "state",
                "thing": "friend_drawer",
                "by": "player",
                "to": None,
                "value": "open",
                "under": False,
                "axis": "open",
                "previous": "closed",
                "previous_under": False,
            }
        ],
        {
            "friend_drawer": {
                "parent": "friend_workstation",
                "axis_values": {"flush": "flush", "open": "open"},
                "status": None,
            }
        },
        progress_kind="change",
    )


def test_repeating_drawer_values_is_not_progress():
    state = state_for()
    world = world_for(state.package, state.facts)
    world.set_axis("friend_drawer", "open")
    result = run_draft_line(
        state,
        "Open it again.",
        FakeModel(
            [
                {
                    "kind": "draft",
                    "piece": 1,
                    "reply": _change_reply(
                        [{"op": "state", "thing": "drawer", "value": "open", "by": sw("$player.first")}]
                    ),
                }
            ]
        ),
    )
    assert len(result.records) == 1
    assert result.records[0].progress is False
    assert result.records[0].progress_kind is None


def test_changes_apply_in_order_and_under_closed_container_stays_closed():
    assert_accepted_piece(
        lambda _state: None,
        [
            {"op": "state", "thing": "drawer", "value": "open", "by": sw("$player.first")},
            {"op": "place", "thing": sw("$friend.first's phone"), "to": "drawer", "by": sw("$player.first")},
        ],
        [
            {
                "op": "state",
                "thing": "friend_drawer",
                "by": "player",
                "to": None,
                "value": "open",
                "under": False,
                "axis": "open",
                "previous": "closed",
                "previous_under": False,
            },
            {
                "op": "place",
                "thing": "friend_phone",
                "by": "player",
                "to": "friend_drawer",
                "value": None,
                "under": False,
                "axis": None,
                "previous": "kitchen",
                "previous_under": False,
            },
        ],
        {
            "friend_drawer": {
                "parent": "friend_workstation",
                "axis_values": {"flush": "flush", "open": "open"},
                "status": None,
            },
            "friend_phone": {"parent": "friend_drawer", "axis_values": {}, "status": None},
        },
        progress_kind="change",
    )
    assert_accepted_piece(
        lambda _state: None,
        [
            {
                "op": "place",
                "thing": sw("$friend.first's phone"),
                "to": "drawer",
                "by": sw("$player.first"),
                "under": True,
            }
        ],
        [
            {
                "op": "place",
                "thing": "friend_phone",
                "by": "player",
                "to": "friend_drawer",
                "value": None,
                "under": True,
                "axis": None,
                "previous": "kitchen",
                "previous_under": False,
            }
        ],
        {
            "friend_drawer": {
                "parent": "friend_workstation",
                "axis_values": {"flush": "flush", "open": "closed"},
                "status": None,
            },
            "friend_phone": {"parent": "friend_drawer", "axis_values": {}, "status": None},
        },
        progress_kind="change",
    )


@pytest.mark.parametrize(
    ("name", "setup", "changes", "expected"),
    [
        (
            "hidden thing",
            lambda _s: None,
            [
                {
                    "op": "place",
                    "thing": sw("$friend.first's $key_evidence.noun"),
                    "to": sw("$player.first"),
                    "by": sw("$player.first"),
                }
            ],
            [{"step": 7, "code": "name_not_available", "fields": ["changes.0.thing"]}],
        ),
        (
            "unknown name",
            lambda _s: None,
            [{"op": "place", "thing": "not real", "to": sw("$player.first"), "by": sw("$player.first")}],
            [{"step": 7, "code": "name_not_available", "fields": ["changes.0.thing"]}],
        ),
        (
            "bad destination",
            lambda _s: None,
            [{"op": "place", "thing": sw("$friend.first's phone"), "to": "not real", "by": sw("$player.first")}],
            [{"step": 7, "code": "name_not_available", "fields": ["changes.0.to"]}],
        ),
        (
            "bad actor",
            lambda _s: None,
            [{"op": "place", "thing": sw("$friend.first's phone"), "to": sw("$player.first"), "by": "not real"}],
            [{"step": 7, "code": "name_not_available", "fields": ["changes.0.by"]}],
        ),
        (
            "second change",
            lambda _s: None,
            [
                {
                    "op": "place",
                    "thing": sw("$friend.first's phone"),
                    "to": sw("$player.first"),
                    "by": sw("$player.first"),
                },
                {"op": "place", "thing": "not real", "to": sw("$player.first"), "by": sw("$player.first")},
            ],
            [{"step": 7, "code": "name_not_available", "fields": ["changes.1.thing"]}],
        ),
        (
            "actor invalid",
            lambda _s: None,
            [{"op": "place", "thing": sw("$friend.first's phone"), "to": sw("$player.first"), "by": "back door"}],
            [{"step": 7, "code": "actor_invalid", "fields": ["changes.0"]}],
        ),
        (
            "holder invalid",
            lambda s: s.facts and None,
            [{"op": "place", "thing": sw("$friend.first's phone"), "to": "a group", "by": sw("$player.first")}],
            [{"step": 7, "code": "holder_invalid", "fields": ["changes.0"]}],
        ),
        (
            "travel not built",
            lambda s: world_for(s.package, s.facts).create("far cellar", "los_angeles_park", kind="area"),
            [{"op": "place", "thing": sw("$player.first"), "to": "far cellar", "by": sw("$player.first")}],
            [{"step": 7, "code": "place_unreachable", "fields": ["changes.0"]}],
        ),
        (
            "container closed",
            lambda s: world_for(s.package, s.facts).move("friend", "kitchen", by="player"),
            [{"op": "place", "thing": sw("$friend.first's phone"), "to": "drawer", "by": sw("$friend.first")}],
            [{"step": 7, "code": "container_closed", "fields": ["changes.0"]}],
        ),
        (
            "out of reach",
            lambda _s: None,
            [{"op": "place", "thing": sw("$friend.first's phone"), "to": "workstation", "by": sw("$friend.first")}],
            [{"step": 7, "code": "out_of_reach", "fields": ["changes.0"]}],
        ),
        (
            "move refused",
            lambda _s: None,
            [
                {
                    "op": "place",
                    "thing": sw("$friend.first's phone"),
                    "to": sw("$friend.first's phone"),
                    "by": sw("$player.first"),
                }
            ],
            [{"step": 7, "code": "move_refused", "fields": ["changes.0"]}],
        ),
        (
            "change refused",
            lambda _s: None,
            [{"op": "state", "thing": "drawer", "value": "nonsense", "by": sw("$player.first")}],
            [{"step": 7, "code": "undeclared_state", "fields": ["changes.0"]}],
        ),
    ],
)
def test_each_change_refusal_is_atomic(name, setup, changes, expected):
    if name == "holder invalid":

        def setup_with_group(state):
            result = world_for(state.package, state.facts).create("a group", "kitchen", kind="group")
            assert result.ok

        setup = setup_with_group
    assert_refused_piece(setup, changes, expected)


def test_engine_opens_the_drawer_for_the_player_before_a_move():
    def setup(state):
        assert world_for(state.package, state.facts).place("friend_phone", "friend_drawer")

    state = state_for()
    setup(state)
    result = run_draft_line(
        state,
        sw("Move $friend.first's phone to $player.first."),
        FakeModel(
            [
                {
                    "kind": "draft",
                    "piece": 1,
                    "reply": _change_reply(
                        [
                            {
                                "op": "place",
                                "thing": sw("$friend.first's phone"),
                                "to": sw("$player.first"),
                                "by": sw("$player.first"),
                            }
                        ]
                    ),
                }
            ]
        ),
    )
    assert result.published == sw("$player.first opens the drawer. $player.first changes the scene.")
    assert [(change.thing, change.engine_added) for change in result.records[0].changes] == [
        ("friend_drawer", True),
        ("friend_phone", False),
    ]


def test_engine_opens_a_closed_destination_for_the_player():
    state = state_for()
    result = run_draft_line(
        state,
        sw("Move $friend.first's phone to the drawer."),
        FakeModel(
            [
                {
                    "kind": "draft",
                    "piece": 1,
                    "reply": _change_reply(
                        [
                            {
                                "op": "place",
                                "thing": sw("$friend.first's phone"),
                                "to": "drawer",
                                "by": sw("$player.first"),
                            }
                        ]
                    ),
                }
            ]
        ),
    )
    assert result.published == sw("$player.first opens the drawer. $player.first changes the scene.")
    assert [(change.thing, change.engine_added) for change in result.records[0].changes] == [
        ("friend_drawer", True),
        ("friend_phone", False),
    ]


def test_engine_opens_a_container_for_a_player_state_change(monkeypatch):
    state = state_for()
    world = world_for(state.package, state.facts)
    assert world.place("cooling_service_archive_panel", "friend_drawer")
    from storygame.runtime import draft_names

    original_known_ids = draft_names.known_ids
    monkeypatch.setattr(
        draft_names,
        "known_ids",
        lambda current: original_known_ids(current) | {"cooling_service_archive_panel"},
    )
    result = run_draft_line(
        state,
        "Open the cooling-service archive panel.",
        FakeModel(
            [
                {
                    "kind": "draft",
                    "piece": 1,
                    "reply": _change_reply(
                        [
                            {
                                "op": "state",
                                "thing": "cooling-service archive panel",
                                "value": "open",
                                "by": sw("$player.first"),
                            }
                        ]
                    ),
                }
            ]
        ),
    )
    assert result.published == sw("$player.first opens the drawer. $player.first changes the scene.")
    assert [(change.thing, change.engine_added) for change in result.records[0].changes] == [
        ("friend_drawer", True),
        ("cooling_service_archive_panel", False),
    ]


def test_engine_does_not_open_for_a_status_change():
    state = state_for()
    assert world_for(state.package, state.facts).place("friend_phone", "friend_drawer")
    result = run_draft_line(
        state,
        sw("Destroy $friend.first's phone."),
        FakeModel(
            [
                {
                    "kind": "draft",
                    "piece": 1,
                    "reply": _change_reply(
                        [
                            {
                                "op": "damage",
                                "thing": sw("$friend.first's phone"),
                                "value": "destroyed",
                                "by": sw("$player.first"),
                            }
                        ]
                    ),
                }
            ]
        ),
        repair_used=True,
    )
    assert [refusal.code for refusal in result.records[0].refusals] == ["container_closed"]
    assert result.published == result.records[0].text
    assert world_for(state.package, state.facts).axis_values("friend_drawer")["open"] == "closed"


def test_engine_openings_are_discarded_when_a_later_change_is_refused():
    state = state_for()
    before = payload(state)
    result = run_draft_line(
        state,
        sw("Move $friend.first's phone to the drawer."),
        FakeModel(
            [
                {
                    "kind": "draft",
                    "piece": 1,
                    "reply": _change_reply(
                        [
                            {
                                "op": "place",
                                "thing": sw("$friend.first's phone"),
                                "to": "drawer",
                                "by": sw("$player.first"),
                            },
                            {"op": "state", "thing": "drawer", "value": "nonsense", "by": sw("$player.first")},
                        ]
                    ),
                }
            ]
        ),
        repair_used=True,
    )
    assert [refusal.code for refusal in result.records[0].refusals] == ["undeclared_state"]
    assert result.records[0].changes == []
    assert payload(state) == before


def test_engine_opens_a_container_once_for_two_changes():
    state = state_for()
    result = run_draft_line(
        state,
        sw("Move $friend.first's phone to the drawer."),
        FakeModel(
            [
                {
                    "kind": "draft",
                    "piece": 1,
                    "reply": _change_reply(
                        [
                            {
                                "op": "place",
                                "thing": sw("$friend.first's phone"),
                                "to": "drawer",
                                "by": sw("$player.first"),
                            },
                            {
                                "op": "place",
                                "thing": sw("$friend.first's phone"),
                                "to": sw("$player.first"),
                                "by": sw("$player.first"),
                            },
                        ]
                    ),
                }
            ]
        ),
    )
    assert result.published.count(sw("$player.first opens the drawer.")) == 1
    assert [change.engine_added for change in result.records[0].changes] == [True, False, False]


def test_opens_line_stays_first_through_a_handoff_nudge():
    state = state_for()
    source_package = state.package
    window = next(item for item in state.package.pacing.scenes if item.scene_id == "1A")
    pacing = state.package.pacing.model_copy(
        update={
            "scenes": (
                window.model_copy(update={"nudge_after_turns": window.handoff_after_turns}),
                *(item for item in state.package.pacing.scenes if item.scene_id != "1A"),
            )
        }
    )
    state.package = state.package.model_copy(update={"pacing": pacing})
    records = []
    for line_index in range(1, 15):
        result = run_draft_line(
            state,
            "Wait.",
            FakeModel([{"kind": "draft", "piece": 1, "reply": reply("Draft prose.")}]),
            earlier=records,
            line_index=line_index,
        )
        records.extend(result.records)
    result = run_draft_line(
        state,
        sw("Move $friend.first's phone to the drawer."),
        FakeModel(
            [
                {
                    "kind": "draft",
                    "piece": 1,
                    "reply": reply(
                        "Draft prose.",
                        changes=[
                            {
                                "op": "place",
                                "thing": sw("$friend.first's phone"),
                                "to": "drawer",
                                "by": sw("$player.first"),
                            }
                        ],
                    ),
                }
            ]
        ),
        earlier=records,
        line_index=15,
    )
    nudge_text = sw(story_text("fact:federal_program_known.delivery.nudge_text", package=source_package))
    assert state.last_turn_delivery.handoff_staged
    assert state.current_scene_id == "1A"
    assert result.published.startswith(sw("$player.first opens the drawer. "))
    assert result.published.count(sw("$player.first opens the drawer.")) == 1
    assert "Draft prose." in result.published
    assert result.published == f"{sw('$player.first opens the drawer. ')}Draft prose. {nudge_text}"


def test_review_refusal_does_not_destroy_phone():
    state = state_for()
    before = payload(state)
    result = run_draft_line(
        state,
        sw("Destroy $friend.first's phone."),
        FakeModel(
            [
                {
                    "kind": "draft",
                    "piece": 1,
                    "reply": _change_reply(
                        [
                            {
                                "op": "damage",
                                "thing": sw("$friend.first's phone"),
                                "value": "destroyed",
                                "by": sw("$player.first"),
                            }
                        ]
                    ),
                },
                {
                    "kind": "review",
                    "piece": 1,
                    "reply": {"answers_command": "yes", "changes_match": "no", "discovery_met": None, "conflicts": []},
                },
            ]
        ),
        repair_used=True,
    )
    assert [item.code for item in result.records[0].refusals] == ["review_changes_mismatch"]
    assert result.records[0].review.required_because == ["dependency_touched"]
    assert result.records[0].changes == []
    assert payload(state) == before


def test_warning_refusal_is_atomic_after_phone_setup_and_revealed_card():
    def setup(state):
        world = world_for(state.package, state.facts)
        assert world.set_status("friend_phone", "destroyed").ok
        assert world.reveal("key_evidence").ok
        assert world.move("key_evidence", "player", by="player").ok

    state = state_for()
    setup(state)
    before = payload(state)
    result = run_draft_line(
        state,
        sw("Destroy $friend.first's $key_evidence.noun."),
        FakeModel(
            [
                {
                    "kind": "draft",
                    "piece": 1,
                    "reply": _change_reply(
                        [
                            {
                                "op": "damage",
                                "thing": sw("$friend.first's $key_evidence.noun"),
                                "value": "destroyed",
                                "by": sw("$player.first"),
                            }
                        ]
                    ),
                },
                {
                    "kind": "review",
                    "piece": 1,
                    "reply": {"answers_command": "yes", "changes_match": "yes", "discovery_met": None, "conflicts": []},
                },
            ]
        ),
        repair_used=True,
    )
    assert [item.code for item in result.records[0].refusals] == []
    assert result.records[0].stop == "warning"
    assert result.records[0].review.required_because == ["dependency_touched"]
    assert len(result.records[0].changes) == 1
    assert payload(state) != before
    assert state.pending_draft is not None


def test_npc_move_is_recorded_with_actor():
    def setup(state):
        assert world_for(state.package, state.facts).move("friend", "kitchen", by="player").ok

    assert_accepted_piece(
        setup,
        [{"op": "place", "thing": sw("$friend.first's phone"), "to": "workstation", "by": sw("$friend.first")}],
        [
            {
                "op": "place",
                "thing": "friend_phone",
                "by": "friend",
                "to": "friend_workstation",
                "value": None,
                "under": False,
                "axis": None,
                "previous": "kitchen",
                "previous_under": False,
            }
        ],
        {"friend_phone": {"parent": "friend_workstation", "axis_values": {}, "status": None}},
        progress_kind="change",
    )


def test_lighthouse_l01_moves_ada_before_scoring():
    from storygame.runtime.draft_scorer import score_line

    case = next(
        case
        for case in sw_data(json.loads((ROOT / "tests/fixtures/draft_turn/cases.json").read_text()))
        if case["id"] == "L01"
    )
    state = state_for("lighthouse-keeper")
    world = world_for(state.package, state.facts)
    assert world.move("ada", "parlour", by="ada").ok
    before = payload(state)
    fake = FakeModel(case["calls"])
    result = run_draft_line(state, case["line"], fake)
    score = score_line(
        case,
        records=result.records,
        published=result.published,
        calls=fake.log,
        snapshots={"line": before, "piece:1": before, "after": payload(state)},
        package=state.package,
    )
    assert score.verdict == "pass"


def test_t01_end_to_end_scores_and_publishes():
    from storygame.runtime.draft_scorer import score_line

    case = sw_data(json.loads((ROOT / "tests/fixtures/draft_turn/cases.json").read_text()))[0]
    state = state_for()
    line = payload(state)
    fake = FakeModel(case["calls"])
    result = run_draft_line(state, case["line"], fake)
    score = score_line(
        case,
        records=result.records,
        published=result.published,
        calls=fake.log,
        snapshots={"line": line, "piece:1": line, "after": payload(state)},
        package=state.package,
    )
    assert score.verdict == "pass"
    assert not score.failed and not score.unscored


def test_bad_json_reply_is_not_accepted():
    state = state_for()
    before = payload(state)
    fake = FakeModel([{"kind": "draft", "piece": 1, "raw": "not json"}])

    result = run_draft_line(state, "Examine the back door.", fake, repair_used=True)

    assert len(result.records) == 1
    record = result.records[0]
    assert result.published == record.text
    assert record.stop == "piece_failure"
    assert record.outcome == "rejected"
    assert record.refusals[0].step == 4
    assert record.refusals[0].code == "bad_json"
    assert record.refusals[0].fields == []
    assert record.parsed_reply is None
    assert record.draft_prose is None
    assert [(call["kind"], call["piece"], call["usable"]) for call in fake.log] == [("draft", 1, False)]
    assert isinstance(fake.log[0]["payload"], dict)
    assert payload(state) == before


def test_discovery_reply_is_not_accepted():
    state = state_for()
    before = payload(state)
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": reply(discovery="unknown-handle")}])

    result = run_draft_line(state, "Examine the back door.", fake, repair_used=True)

    assert len(result.records) == 1
    record = result.records[0]
    assert result.published == record.text
    assert record.stop == "piece_failure"
    assert record.outcome == "rejected"
    assert record.refusals[0].model_dump(mode="json") == {
        "step": 8,
        "code": "unknown_handle",
        "fields": ["discovery"],
    }
    assert record.parsed_reply is None
    assert record.draft_prose is None
    assert [(call["kind"], call["piece"], call["usable"]) for call in fake.log] == [("draft", 1, True)]
    assert isinstance(fake.log[0]["payload"], dict)
    assert payload(state) == before


def test_compound_line_does_not_call_model():
    state = state_for()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": reply(sw("$player.first studies the back door."))},
            {"kind": "draft", "piece": 2, "reply": reply(sw("$player.first opens the drawer."), changes=[])},
        ]
    )
    result = run_draft_line(state, "Examine the back door and open the drawer.", fake)

    assert len(result.records) == 2
    assert [request.piece for request in fake.requests] == [1, 2]


def test_finished_story_does_not_call_model():
    state = state_for()
    state.story_complete = True
    fake = FakeModel([])

    with pytest.raises(RuntimeStateError):
        run_draft_line(state, "Examine the back door.", fake)

    assert fake.requests == []


def test_transport_error_is_restored_and_logged():
    state = state_for()
    before = payload(state)
    fake = FakeModel([{"kind": "error", "piece": 1, "error": "timeout"}])
    result = run_draft_line(state, "Examine the back door.", fake, repair_used=True)
    record = result.records[0]
    assert result.published == "" and record.stop == "infrastructure"
    assert record.turn_before == record.turn_after and record.line_restored
    assert [(call["kind"], call["piece"], call["usable"]) for call in fake.log] == [("draft", 1, False)]
    assert isinstance(fake.log[0]["payload"], dict)
    assert payload(state) == before


def test_unsafe_hidden_prose_is_rejected():
    state = state_for()
    before = payload(state)
    fake = FakeModel(
        [{"kind": "draft", "piece": 1, "reply": reply(sw("$friend.first's $key_evidence.noun lies here."))}]
    )
    result = run_draft_line(state, "Examine the back door.", fake, repair_used=True)
    record = result.records[0]
    assert result.published == record.text and record.stop == "piece_failure"
    assert record.refusals[0].step == 10
    assert payload(state) == before


def test_caller_state_is_unchanged_during_model_call_and_nontransport_error_propagates():
    state = state_for()
    before = payload(state)

    def observe(request):
        assert payload(state) == before
        raise LookupError("model bug")

    with pytest.raises(LookupError):
        run_draft_line(state, "Examine the back door.", observe)
    assert payload(state) == before


def test_end_exception_does_not_publish(monkeypatch):
    state = state_for()
    before = payload(state)
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": reply()}])

    def fail(*_args, **_kwargs):
        raise RuntimeError("finish failed")

    monkeypatch.setattr(draft_turn.RuntimeEngine, "_complete_accepted_turn", fail)
    with pytest.raises(RuntimeError):
        run_draft_line(state, "Examine the back door.", fake)
    assert payload(state) == before


def test_compound_and_finished_story_do_not_call_model(monkeypatch):
    state = state_for()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": reply()},
            {"kind": "draft", "piece": 2, "reply": reply()},
        ]
    )
    monkeypatch.setattr(draft_turn.draft_line, "split_command", lambda _line: ["one", "two"])
    run_draft_line(state, "compound", fake)
    assert len(fake.requests) == 2
    state = state_for()
    state.story_complete = True
    finished_fake = FakeModel([])
    with pytest.raises(RuntimeStateError):
        run_draft_line(state, "anything", finished_fake)
    assert finished_fake.requests == []


def test_unknown_and_hidden_about_names_are_not_recorded():
    state = state_for()
    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(
                    attempt={"about": ["not real", sw("$friend.first's $key_evidence.noun")], "relocates": []}
                ),
            }
        ]
    )
    result = run_draft_line(state, "Examine the back door.", fake)
    assert result.records[0].about_ids == []


def test_lighthouse_keeper_accepts_prose_only_piece():
    state = state_for("lighthouse-keeper")
    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply("Ada studies the sea chest.", attempt={"about": ["sea chest"], "relocates": []}),
            }
        ]
    )
    result = run_draft_line(state, "Open the sea chest.", fake)
    assert result.records[0].outcome == "committed"
    assert result.published == "Ada studies the sea chest."


def test_publishing_keeps_the_loaded_story_object():
    state = state_for()
    package = state.package
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": reply()}])

    result = run_draft_line(state, "Examine the back door.", fake)

    assert result.records[0].outcome == "committed"
    assert state.package is package
    assert state.turn_index == 1


def _clarify_result(state, names, *, attempt=None, changes=()):
    before = payload(state)
    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(
                    "The draft prose.",
                    clarify=list(names),
                    attempt=attempt or {"about": [], "relocates": []},
                    changes=list(changes),
                ),
            }
        ]
    )
    return before, run_draft_line(state, "Do that.", fake, repair_used=True)


def _add_shared(state, entries, *, shared=None):
    for entity_id, shown_name, kind in entries:
        state.facts.assert_fact(Fact(predicate="wk_kind", subject=entity_id, value=kind))
        state.facts.assert_fact(Fact(predicate="wk_name", subject=entity_id, value=shown_name))
        if shared is not None and shown_name != shared:
            state.facts.assert_fact(Fact(predicate="wk_alias", subject=entity_id, value=shared))
        assert world_for(state.package, state.facts).place(entity_id, "kitchen").ok


def _fixed_turn(
    state,
    *,
    attempt=None,
    changes=(),
    clarify=(),
    additions=(),
    commitments=(),
    setup=None,
    repair_changes=(),
    repair_attempt=None,
    repair_used=False,
    discovery=None,
    review=None,
    repair_prose=None,
):
    if setup is not None:
        setup(state)
    before = payload(state)
    calls = [
        {
            "kind": "draft",
            "piece": 1,
            "reply": reply(
                sw("$player.first tries to move the fixed thing."),
                attempt=attempt or {"about": [], "relocates": ["drawer"]},
                changes=list(changes),
                clarify=list(clarify),
                additions=list(additions),
                commitments=list(commitments),
                discovery=discovery,
            ),
        },
    ]
    if review is not None:
        calls.append({"kind": "review", "piece": 1, "reply": review})
    calls.append(
        {
            "kind": "draft",
            "piece": 1,
            "reply": reply(
                repair_prose or sw("$player.first tries to move the fixed thing, but it does not budge."),
                attempt=repair_attempt or attempt or {"about": [], "relocates": ["drawer"]},
                changes=list(repair_changes),
            ),
        },
    )
    fake = FakeModel(calls)
    result = run_draft_line(state, "Move the fixed thing.", fake, repair_used=repair_used)
    return result, before, fake


def _assert_fixed(state, result, before):
    assert result.published == sw("$player.first tries to move the fixed thing, but it does not budge.")
    assert len(result.records) == 1
    record = result.records[0]
    assert record.stop is None
    assert record.repair is not None and record.repair.attempted
    assert record.turn_after == record.turn_before + 1
    assert record.changes == []
    assert payload(state) != before


def test_fixed_t16_end_to_end_scores_and_publishes():
    from storygame.runtime.draft_scorer import score_line

    case = next(
        row
        for row in sw_data(json.loads((ROOT / "tests/fixtures/draft_turn/cases.json").read_text()))
        if row["id"] == "T16"
    )
    state = state_for()
    line = payload(state)
    fake = FakeModel(case["calls"])
    result = run_draft_line(state, case["line"], fake)
    score = score_line(
        case,
        records=result.records,
        published=result.published,
        calls=fake.log,
        snapshots={"line": line, "piece:1": line, "after": payload(state)},
        package=state.package,
    )
    assert score.verdict == "pass"


def test_fixed_attempt_with_no_change_repairs_and_publishes():
    state = state_for()
    result, before, _ = _fixed_turn(state, attempt={"about": [], "relocates": ["drawer"]})
    _assert_fixed(state, result, before)


def test_fixed_attempt_repair_narrates_the_failed_try():
    state = state_for()
    result, before, _ = _fixed_turn(state, attempt={"about": [], "relocates": ["drawer"]})

    assert result.records[0].stop is None
    assert result.published == sw("$player.first tries to move the fixed thing, but it does not budge.")
    assert result.records[0].turn_after == result.records[0].turn_before + 1
    assert payload(state) != before


def test_fixed_repair_that_keeps_the_move_uses_the_fallback():
    state = state_for()
    result, before, _ = _fixed_turn(
        state,
        attempt={"about": [], "relocates": ["drawer"]},
        repair_attempt={"about": [], "relocates": []},
        repair_changes=({"op": "place", "thing": "drawer", "to": sw("$player.first"), "by": sw("$player.first")},),
    )

    record = result.records[0]
    assert record.stop == "piece_failure"
    assert result.published == record.text
    assert record.fallback
    assert record.refusals[-1].model_dump(mode="json") == {
        "step": 6,
        "code": "fixed_in_place",
        "fields": ["changes.0"],
    }
    assert payload(state) == before


def test_fixed_move_change_is_told_about_during_repair():
    state = state_for()
    result, before, _ = _fixed_turn(
        state,
        attempt={"about": [], "relocates": []},
        changes=({"op": "place", "thing": "drawer", "to": sw("$player.first"), "by": sw("$player.first")},),
        repair_attempt={"about": [], "relocates": ["drawer"]},
    )

    _assert_fixed(state, result, before)
    assert result.records[0].refusals[0].code == "fixed_in_place"


def test_fixed_repair_drops_other_changes():
    state = state_for()
    result, before, _ = _fixed_turn(
        state,
        attempt={"about": [], "relocates": ["drawer"]},
        changes=({"op": "state", "thing": "back door", "value": "closed", "by": sw("$player.first")},),
    )
    _assert_fixed(state, result, before)


def test_fixed_thing_listed_as_moved_with_state_change_publishes_model_prose():
    state = state_for()
    result, before, _ = _fixed_turn(
        state,
        attempt={"about": [], "relocates": ["back door"]},
        changes=({"op": "state", "thing": "back door", "value": "closed", "by": sw("$player.first")},),
    )
    assert result.records[0].stop is None
    assert result.published == sw("$player.first tries to move the fixed thing.")
    assert payload(state) != before


def test_fixed_thing_operated_in_a_reviewed_first_draft_keeps_the_repaired_try():
    state = state_for()
    repair_prose = sw("$player.first gets the back door mostly closed, but it still will not latch.")
    result, before, _ = _fixed_turn(
        state,
        attempt={"about": [], "relocates": ["back door"]},
        changes=({"op": "state", "thing": "back door", "value": "closed", "by": sw("$player.first")},),
        discovery="o1",
        review={"answers_command": "yes", "changes_match": "no", "discovery_met": "no", "conflicts": []},
        repair_attempt={"about": [], "relocates": ["back door"]},
        repair_prose=repair_prose,
    )

    record = result.records[0]
    assert record.stop is None
    assert result.published == repair_prose
    assert record.turn_after == record.turn_before + 1
    assert not record.fallback
    assert world_for(state.package, state.facts).open_state("back_door") == "open"
    assert payload(state) != before


def test_fixed_thing_operated_in_the_first_draft_still_falls_back_when_the_repair_moves_it():
    state = state_for()
    result, before, _ = _fixed_turn(
        state,
        attempt={"about": [], "relocates": ["back door"]},
        changes=({"op": "state", "thing": "back door", "value": "closed", "by": sw("$player.first")},),
        discovery="o1",
        review={"answers_command": "yes", "changes_match": "no", "discovery_met": "no", "conflicts": []},
        repair_attempt={"about": [], "relocates": ["back door"]},
        repair_changes=({"op": "place", "thing": "back door", "to": sw("$player.first"), "by": sw("$player.first")},),
    )

    record = result.records[0]
    assert record.fallback
    assert record.refusals[-1].code == "fixed_in_place"
    assert result.published == record.text
    assert payload(state) == before


def test_fixed_thing_operated_in_the_first_draft_does_not_excuse_another_fixed_thing():
    state = state_for()
    result, before, _ = _fixed_turn(
        state,
        attempt={"about": [], "relocates": ["back door"]},
        changes=({"op": "state", "thing": "back door", "value": "closed", "by": sw("$player.first")},),
        discovery="o1",
        review={"answers_command": "yes", "changes_match": "no", "discovery_met": "no", "conflicts": []},
        repair_attempt={"about": [], "relocates": ["drawer"]},
    )

    record = result.records[0]
    assert record.fallback
    assert result.published == record.text
    assert payload(state) == before


def test_operated_fixed_ids_reads_only_relocated_things_with_a_state_change_and_no_move():
    state = state_for()
    parsed = reply(
        attempt={"about": [], "relocates": ["back door", "drawer", "phone", None, "not here"]},
        changes=[
            {"op": "state", "thing": "back door", "value": "closed", "by": sw("$player.first")},
            {"op": "state", "thing": "drawer", "value": "open", "by": sw("$player.first")},
            {"op": "inspect", "thing": "drawer", "by": sw("$player.first")},
            {"op": "place", "thing": "back door", "to": sw("$player.first"), "by": sw("$player.first")},
            {"op": "state", "thing": "back door deadbolt", "value": "open", "by": sw("$player.first")},
            "not a change",
            {"op": "state", "thing": "phone", "value": "broken", "by": sw("$player.first")},
        ],
    )
    original = deepcopy(parsed)

    assert operated_fixed_ids(state, parsed) == frozenset({"friend_drawer"})
    assert parsed == original

    move_parsed = reply(
        attempt={"about": [], "relocates": ["drawer"]},
        changes=[{"op": "move", "thing": "drawer", "to": sw("$player.first"), "by": sw("$player.first")}],
    )
    assert operated_fixed_ids(state, move_parsed) == frozenset()

    no_state_parsed = reply(
        attempt={"about": [], "relocates": ["drawer"]},
        changes=[{"op": "state", "thing": "back door", "value": "closed", "by": sw("$player.first")}],
    )
    assert operated_fixed_ids(state, no_state_parsed) == frozenset()


def test_fixed_attempt_repair_relocates_without_a_change():
    state = state_for()
    result, before, _ = _fixed_turn(state, attempt={"about": [], "relocates": ["back door"]})
    _assert_fixed(state, result, before)


def test_fixed_repair_drops_another_relocation():
    state = state_for()
    result, before, _ = _fixed_turn(state, attempt={"about": [], "relocates": ["drawer", sw("$friend.first's phone")]})
    _assert_fixed(state, result, before)


def test_fixed_refusal_precedes_unbuilt_reply_fields():
    state = state_for()
    result, before, _ = _fixed_turn(
        state, additions=({"ref": "new1", "name": "x", "kind": "thing", "parent": "back door", "description": "x"},)
    )
    _assert_fixed(state, result, before)


def test_fixed_refusal_checks_every_fixed_thing():
    state = state_for()
    result, before, _ = _fixed_turn(state, attempt={"about": [], "relocates": ["drawer", "back door"]})
    _assert_fixed(state, result, before)


def test_fixed_check_comes_after_clarify():
    state = state_for()
    result, before, _ = _fixed_turn(state, clarify=("drawer", "back door"))
    assert result.records[0].stop == "clarification"
    assert result.published == "Do you mean the drawer or the back door?"
    assert payload(state) == before


def test_fixed_move_refusal_in_a_shut_container_repairs():
    state = state_for()
    result, before, _ = _fixed_turn(
        state,
        attempt={"about": [], "relocates": ["brass weight"]},
        changes=({"op": "place", "thing": "brass weight", "to": sw("$player.first"), "by": sw("$player.first")},),
        setup=lambda current: world_for(current.package, current.facts).create(
            "brass weight", "friend_drawer", fixed=True
        ),
    )
    _assert_fixed(state, result, before)
    assert world_for(state.package, state.facts).open_state("friend_drawer") == "closed"


def test_fixed_refused_move_after_an_earlier_change_repairs():
    state = state_for()
    result, before, _ = _fixed_turn(
        state,
        attempt={"about": [], "relocates": []},
        changes=(
            {"op": "place", "thing": sw("$friend.first's phone"), "to": sw("$player.first"), "by": sw("$player.first")},
            {"op": "place", "thing": "brass weight", "to": sw("$player.first"), "by": sw("$player.first")},
        ),
        setup=lambda current: world_for(current.package, current.facts).create(
            "brass weight", "friend_drawer", fixed=True
        ),
    )
    _assert_fixed(state, result, before)


def test_fixed_thing_that_only_changes_state_is_not_stopped():
    state = state_for()
    result, before, _ = _fixed_turn(
        state,
        attempt={"about": [], "relocates": []},
        changes=({"op": "state", "thing": "drawer", "value": "open", "by": sw("$player.first")},),
    )
    assert result.records[0].stop is None
    assert payload(state) != before


def test_fixed_thing_the_attempt_only_mentions_is_not_stopped():
    state = state_for()
    result, before, _ = _fixed_turn(state, attempt={"about": ["drawer"], "relocates": []})
    assert result.records[0].stop is None
    assert payload(state) != before


def test_fixed_thing_in_another_place_is_not_stopped():
    state = state_for()

    def setup(current):
        world = world_for(current.package, current.facts)
        place = world.create("another place", "kitchen", kind="area")
        assert place.ok
        assert world.create("far fixed thing", place.id, fixed=True).ok

    result, before, _ = _fixed_turn(state, attempt={"about": [], "relocates": ["far fixed thing"]}, setup=setup)
    assert result.records[0].stop is None
    assert payload(state) != before


def test_fixed_stop_is_not_used_for_a_refused_move_of_a_movable_thing():
    state = state_for()
    result, before, _ = _fixed_turn(
        state,
        attempt={"about": [], "relocates": []},
        changes=(
            {
                "op": "place",
                "thing": sw("$friend.first's phone"),
                "to": sw("$friend.first's phone"),
                "by": sw("$player.first"),
            },
        ),
        repair_used=True,
    )
    assert result.records[0].stop == "piece_failure"
    assert payload(state) == before


def test_fixed_move_change_by_another_character_repairs():
    state = state_for()
    result, before, _ = _fixed_turn(
        state,
        attempt={"about": [], "relocates": []},
        changes=({"op": "place", "thing": "drawer", "to": sw("$player.first"), "by": sw("$friend.first")},),
        setup=lambda current: world_for(current.package, current.facts).place("friend", "kitchen"),
    )
    _assert_fixed(state, result, before)


def test_fixed_move_changes_for_multiple_things_repair():
    state = state_for()
    result, before, _ = _fixed_turn(
        state,
        attempt={"about": [], "relocates": []},
        changes=(
            {"op": "place", "thing": "drawer", "to": sw("$player.first"), "by": sw("$friend.first")},
            {"op": "place", "thing": "back door", "to": sw("$player.first"), "by": sw("$player.first")},
        ),
        setup=lambda current: world_for(current.package, current.facts).place("friend", "kitchen"),
    )
    _assert_fixed(state, result, before)


def test_fixed_move_by_unreachable_actor_is_refused():
    state = state_for()
    result, before, _ = _fixed_turn(
        state,
        attempt={"about": [], "relocates": []},
        changes=({"op": "place", "thing": "drawer", "to": sw("$player.first"), "by": sw("$friend.first")},),
        repair_used=True,
    )
    assert result.records[0].stop == "piece_failure"
    assert payload(state) == before


def test_fixed_move_by_unreachable_actor_with_attempt_relocate_repairs():
    state = state_for()
    result, before, _ = _fixed_turn(
        state,
        attempt={"about": [], "relocates": ["drawer"]},
        changes=({"op": "place", "thing": "drawer", "to": sw("$player.first"), "by": sw("$friend.first")},),
    )
    _assert_fixed(state, result, before)


def test_fixed_dynamic_thing_is_told_about_during_repair():
    state = state_for()

    def setup(current):
        world = world_for(current.package, current.facts)
        area = world.parent(current.package.world.protagonist_id)
        created = world.create("invented fixed thing", area, fixed=True)
        assert created.ok

    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(
                    sw("$player.first tries to move the invented fixed thing."),
                    attempt={"about": [], "relocates": ["invented fixed thing"]},
                    changes=[
                        {
                            "op": "place",
                            "thing": "invented fixed thing",
                            "to": sw("$player.first"),
                            "by": sw("$player.first"),
                        }
                    ],
                ),
            },
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(
                    sw("$player.first leaves the invented fixed thing alone."),
                    attempt={"about": [], "relocates": ["invented fixed thing"]},
                ),
            },
        ]
    )

    setup(state)
    result = run_draft_line(state, "Move the invented fixed thing.", fake)

    assert result.published == sw("$player.first leaves the invented fixed thing alone.")
    assert result.published.count(sw("$player.first leaves the invented fixed thing alone.")) == 1
    assert result.records[0].stop is None


def test_fixed_told_ids_does_not_change_first_reply():
    state = state_for()
    parsed = reply(
        attempt={"about": [], "relocates": []},
        changes=[
            {
                "op": "place",
                "thing": "drawer",
                "to": sw("$player.first"),
                "by": sw("$player.first"),
            }
        ],
    )
    original = deepcopy(parsed)

    fixed_told_ids(state, parsed, [{"code": "fixed_in_place", "fields": ["changes.0"]}])
    assert parsed == original
