from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_fallback import bearing_thing
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_repair import REPAIR_LINES, TRAVEL_LINES, repair_payload, travel_repair_lines
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

ROOT = Path(__file__).parents[1]


def state_for(name="continuity-initiative"):
    root = ROOT / "data" / "stories" / name
    if name == "lighthouse-keeper":
        root = ROOT / "tests" / "fixtures" / "stories" / name
    return RuntimeState.bootstrap(load_story_package(root))


def travel_reply(change):
    return {
        "prose": sw("$player.first tries to go there."),
        "attempt": {"about": [], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [change],
        "commitments": [],
        "discovery": None,
    }


def repair_request(state, change, *, name="continuity-initiative"):
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": travel_reply(change)},
            {"kind": "draft", "piece": 1, "reply": travel_reply(change)},
        ]
    )
    run_draft_line(state, "Walk there.", fake)
    return fake.log[1]["payload"]


def test_unreachable_place_lines():
    state = state_for()
    far_cellar = world_for(state.package, state.facts).create("far cellar", "los_angeles_park", kind="area")
    assert far_cellar.ok

    payload = repair_request(
        state,
        {"op": "place", "thing": sw("$player.first"), "to": "far cellar", "by": sw("$player.first")},
    )

    assert payload["instructions"][-2] == sw("$player.first cannot get to far cellar from here now. Show the attempt.")
    assert payload["instructions"][-1].startswith("Show one thing the player notices about ")


def test_travel_mover_preserves_case_in_label():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    package = load_story_package(root)
    state = state_from_snapshot(package, load_entry_snapshot(root, "1B"), root)

    lines = travel_repair_lines(
        state,
        {
            "changes": [
                {
                    "op": "place",
                    "thing": sw("the man watching $player.first"),
                    "to": "far cellar",
                }
            ]
        },
        [{"code": "place_unreachable", "fields": ["changes.0"]}],
        offered_ids=(),
    )

    assert lines[0] == sw("The man watching $player.first cannot get to far cellar from here now. Show the attempt.")


def test_shut_way_line():
    package = load_story_package(ROOT / "data" / "stories" / "continuity-initiative")
    connection = next(item for item in package.connections if item.id == "house_to_outside")
    gated = connection.model_copy(update={"access_fact_id": "way_open"})
    package = package.model_copy(update={"connections": (gated, *package.connections[1:])})
    state = RuntimeState.bootstrap(package)

    payload = repair_request(
        state,
        {"op": "place", "thing": sw("$player.first"), "to": "outside the house", "by": sw("$player.first")},
    )

    assert payload["instructions"][-2] == "The way to outside the house is shut."
    assert payload["instructions"][-1].startswith("Show one thing the player notices about ")


def test_unknown_destination_for_person_is_dropped_without_repair():
    state = state_for()

    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": travel_reply(
                    {"op": "place", "thing": sw("$player.first"), "to": "the hidden cove", "by": sw("$player.first")}
                ),
            }
        ]
    )
    record = run_draft_line(state, "Walk there.", fake).records[0]

    assert record.outcome == "committed"
    assert record.refusals == []
    assert [move.model_dump() for move in record.dropped_moves] == [
        {"person": sw("$player.first"), "target": "the hidden cove", "reason": "no_such_place"}
    ]
    assert len(fake.log) == 1


def test_repair_payload_ignores_non_list_travel_changes():
    state = state_for()

    payload = repair_payload(
        {"instructions": ["base instruction"]},
        previous_reply="{}",
        refusals=[
            {"step": 1, "code": "place_unreachable", "fields": ["changes.0"]},
            {"step": 1, "code": "bad_json", "fields": ["prose"]},
        ],
        state=state,
        first_reply={"changes": {"place": [{"to": "far cellar"}]}},
        offered_ids=(),
    )

    assert payload["instructions"][-2:] == list(REPAIR_LINES)
    assert payload["repair"]["problems"] == [
        {"field": "changes.0", "problem": "That place cannot be reached from here now."},
        {"field": "prose", "problem": "The reply was not valid JSON."},
    ]


def test_thing_skips_used_goal_things():
    state = state_for()
    offered = tuple(item.id for item in state.package.knowledge.knowledge if item.reach_entity_ids)
    first = bearing_thing(state, offered)
    assert first is not None
    record = run_draft_line(
        state,
        "Walk there.",
        FakeModel(
            [
                {
                    "kind": "draft",
                    "piece": 1,
                    "reply": travel_reply(
                        {
                            "op": "place",
                            "thing": sw("$player.first"),
                            "to": "outside the house",
                            "by": sw("$player.first"),
                        }
                    ),
                }
            ]
        ),
        repair_used=True,
    ).records[0]
    record_data = record.model_dump(mode="python")
    record_data["cues"] = [{"kind": "goal", "entity_id": first}]
    record = PieceRecord.model_validate(record_data)
    payload = repair_payload(
        {"instructions": []},
        previous_reply="{}",
        refusals=[{"step": 7, "code": "way_shut", "fields": ["changes.0"]}],
        state=state,
        first_reply={"changes": [{"op": "place", "thing": sw("$player.first"), "to": "outside the house"}]},
        offered_ids=offered,
        earlier=(),
        record=record,
    )

    assert payload["instructions"][-1].startswith("Show one thing the player notices about ")
    assert first not in payload["instructions"][-1]


def test_travel_lines_have_triggers():
    assert {trigger for trigger, _line in TRAVEL_LINES} == {
        "travel_unreachable",
        "travel_shut",
        "travel_thing",
    }
    assert all(trigger and line for trigger, line in TRAVEL_LINES)
