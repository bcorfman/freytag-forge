from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.draft_additions import _name_words_in_command
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_travel import reachable_places
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.draft_types import DraftTransportError
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.facts import Fact
from storygame.runtime.persistence import RuntimeStateSqliteStore
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw, sw_data

ROOT = Path(__file__).parents[1]
PLAYER = sw("$player.first")
FRIEND_HOUSE = sw("$friend.first's house")


def state_for() -> RuntimeState:
    return RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))


def payload(state: RuntimeState) -> str:
    value = sw_data(json.loads(RuntimeStateSqliteStore._payload(state)))
    value.pop("draft_log", None)
    return json.dumps(value, sort_keys=True)


def reply(**overrides):
    value = {
        "prose": sw("$player.first notices something new."),
        "attempt": {"about": ["back door"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
    value.update(overrides)
    return value


def addition(
    name="paper boat",
    *,
    parent=PLAYER,
    role="scenery",
    points_to=None,
    kind="thing",
    ref="new1",
    under=False,
    fixed=False,
    person=None,
):
    item = {
        "ref": ref,
        "name": name,
        "kind": kind,
        "parent": parent,
        "description": "A small new detail.",
        "role": role,
        "under": under,
        "fixed": fixed,
    }
    if points_to is not None:
        item["points_to"] = points_to
    if person is not None:
        item["person"] = person
    return item


def place_addition(name="new room", *, ref="new1", parent=FRIEND_HOUSE, connects_to=()):
    item = addition(name=name, ref=ref, parent=parent, kind="area")
    item["connects_to"] = list(connects_to)
    return item


def test_maker_is_not_a_player_named_make():
    assert not _name_words_in_command("coffee maker", ("make", "a", "cup", "of", "coffee"))


def test_notes_is_still_player_named():
    assert _name_words_in_command("notes", ("read", "the", "notes"))


class JsonModel:
    def __init__(self, replies):
        self.replies = iter(replies)
        self.requests = []

    def __call__(self, request):
        self.requests.append(request)
        reply = next(self.replies)
        return reply if isinstance(reply, str) else json.dumps(reply)


def person_addition(name="new person", *, kind="character", ref="new1", parent="outside the house"):
    value = addition(name=name, kind=kind, ref=ref, parent=parent, role="lead")
    if kind == "character":
        value["person"] = {"part": "A passing person.", "motivation": "Wants to help."}
    return value


def review_reply(**overrides):
    value = {"answers_command": "yes", "changes_match": "yes", "discovery_met": None, "conflicts": []}
    value.update(overrides)
    return value


def test_a_new_person_or_group_is_reviewed_and_created():
    for kind in ("character", "group"):
        state = state_for()
        fake = JsonModel(
            [
                reply(additions=[person_addition(kind=kind)]),
                review_reply(),
            ]
        )

        result = run_draft_line(state, "Call to someone outside.", fake)

        record = result.records[0]
        assert record.stop is None
        assert record.discovery is None
        assert record.review.required_because == ["new_person"]
        assert fake.requests[1].kind == "review"
        assert "discovery" not in fake.requests[1].payload
        assert fake.requests[1].payload["reply_format"]["discovery_met"] == "null"
        assert fake.requests[1].payload["additions"]
        world = world_for(state.package, state.facts)
        entity_id = next(entity for entity in world.entity_ids() if world.name(entity) == "new person")
        assert world.is_a(entity_id, kind)
        if kind == "character":
            assert Fact(predicate="invention_part", subject=entity_id, value="A passing person.") in (
                state.facts.asserted
            )
            assert Fact(predicate="invention_motivation", subject=entity_id, value="Wants to help.") in (
                state.facts.asserted
            )


def test_two_new_people_or_groups_per_scene_and_no_more():
    state = state_for()
    first = JsonModel(
        [
            reply(
                additions=[
                    person_addition("first person", ref="new1"),
                    person_addition("second group", kind="group", ref="new2"),
                ]
            ),
            review_reply(),
        ]
    )
    assert run_draft_line(state, "Call outside.", first).records[0].stop is None

    second = JsonModel([reply(additions=[person_addition("third person")])])
    result = run_draft_line(state, "Call outside again.", second, repair_used=True)

    refusal = result.records[0].refusals[0]
    assert refusal.code == "too_many_people"
    assert refusal.fields == ["additions.0.kind"]
    world = world_for(state.package, state.facts)
    assert not any(world.name(entity) == "third person" for entity in world.entity_ids())


def test_a_refused_review_creates_nobody():
    state = state_for()
    fake = JsonModel(
        [
            reply(additions=[person_addition()]),
            review_reply(answers_command="no"),
        ]
    )
    before = payload(state)

    result = run_draft_line(state, "Call outside.", fake, repair_used=True)

    assert result.records[0].refusals[0].code == "review_not_answered"
    assert result.records[0].discovery is None
    assert payload(state) == before
    world = world_for(state.package, state.facts)
    assert not any(world.name(entity) == "new person" for entity in world.entity_ids())


def test_unusable_review_is_repaired_once_and_then_can_commit():
    state = state_for()
    fake = JsonModel([reply(additions=[person_addition()]), "not json", review_reply()])

    result = run_draft_line(state, "Call outside.", fake)

    assert result.records[0].stop is None
    assert result.records[0].repair.attempted is True
    assert len(fake.requests) == 3


def test_unusable_review_twice_refuses_with_additions_field():
    state = state_for()
    fake = JsonModel([reply(additions=[person_addition()]), "not json", "still not json"])

    result = run_draft_line(state, "Call outside.", fake)

    refusal = result.records[0].refusals[0]
    assert refusal.code == "review_unusable"
    assert refusal.fields == ["additions"]
    assert result.records[0].discovery is None
    assert payload(state) == payload(state_for())


def test_lost_review_call_keeps_discovery_null_for_a_new_person():
    state = state_for()

    def model(request):
        if request.kind == "draft":
            return json.dumps(reply(additions=[person_addition()]))
        raise DraftTransportError("lost")

    result = run_draft_line(state, "Call outside.", model)

    assert result.records[0].stop == "infrastructure"
    assert result.records[0].discovery is None
    assert result.records[0].review.required_because == ["new_person"]


def test_people_review_call_limit_has_no_discovery():
    state = state_for()
    fake = JsonModel([reply(additions=[person_addition()])])

    result = run_draft_line(state, "Call outside.", fake, calls_used=3)

    assert not fake.requests or [request.kind for request in fake.requests] == ["draft"]
    assert result.records[0].stopped_by_call_limit is True
    assert result.records[0].discovery is None
    assert result.records[0].review.required_because == ["new_person"]


def test_t08_without_commitments_creates_and_reviews_new_person():
    case = next(
        row
        for row in sw_data(json.loads((ROOT / "tests/fixtures/draft_turn/cases.json").read_text()))
        if row["id"] == "T08"
    )
    draft = dict(case["calls"][0]["reply"], commitments=[])
    state = state_for()
    fake = JsonModel([draft, case["calls"][1]["reply"]])

    result = run_draft_line(state, case["line"], fake)

    assert result.records[0].stop is None
    assert result.records[0].review.required_because == ["new_person"]
    assert result.records[0].additions[0].kind == "character"


def test_invented_things_are_created_with_their_role_and_description():
    state = state_for()
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": reply(additions=[addition()])}])
    result = run_draft_line(state, "Notice something.", fake)
    record = result.records[0]
    world = world_for(state.package, state.facts)
    entity_id = next(entity_id for entity_id in world.entity_ids() if world.name(entity_id) == "paper boat")
    assert record.stop is None
    assert record.additions[0].model_dump() == {
        "ref": "new1",
        "id": entity_id,
        "kind": "thing",
        "role": "scenery",
        "points_to": None,
        "downgraded": False,
        "origin_turn": 1,
    }
    assert world.description(entity_id) == "A small new detail."
    assert Fact(predicate="invention_role", subject=entity_id, value="scenery") in state.facts.asserted
    assert Fact(predicate="invention_scene", subject=entity_id, value=state.current_scene_id) in state.facts.asserted
    assert Fact(predicate="invention_serial", subject=entity_id, value="1") in state.facts.asserted


def test_a_new_place_is_connected_and_reachable(tmp_path):
    state = state_for()
    fake = JsonModel(
        [
            reply(additions=[place_addition(connects_to=("outside the house",))]),
            review_reply(),
        ]
    )

    result = run_draft_line(state, "Look around.", fake)

    assert result.records[0].stop is None
    assert result.records[0].review.required_because == ["new_place"]
    world = world_for(state.package, state.facts)
    new_room = world.matching_ids("new room")[0]
    assert new_room in reachable_places(state)[0]
    assert world.connections() == ((new_room, "outside_house"),)

    run_draft_line(
        state,
        "Walk into the new room.",
        FakeModel(
            [
                {
                    "kind": "draft",
                    "piece": 1,
                    "reply": reply(
                        prose=sw("$player.first walks into the new room."),
                        changes=[
                            {"op": "place", "thing": sw("$player.first"), "to": "new room", "by": sw("$player.first")}
                        ],
                    ),
                }
            ]
        ),
        repair_used=True,
    )
    assert world_for(state.package, state.facts).parent("player") == new_room
    run_draft_line(
        state,
        "Walk back to the house.",
        FakeModel(
            [
                {
                    "kind": "draft",
                    "piece": 1,
                    "reply": reply(
                        prose=sw("$player.first walks back."),
                        changes=[
                            {
                                "op": "place",
                                "thing": sw("$player.first"),
                                "to": sw("$friend.first's house"),
                                "by": sw("$player.first"),
                            }
                        ],
                    ),
                }
            ]
        ),
        repair_used=True,
    )
    assert world_for(state.package, state.facts).parent("player") == "friend_home"

    store = RuntimeStateSqliteStore(tmp_path / "runtime.sqlite")
    store.save("places", state)
    loaded = store.load("places", state.package)
    assert world_for(loaded.package, loaded.facts).connections() == ((new_room, "outside_house"),)
    run_draft_line(
        loaded,
        "Walk into the new room again.",
        FakeModel(
            [
                {
                    "kind": "draft",
                    "piece": 1,
                    "reply": reply(
                        prose=sw("$player.first walks into the new room again."),
                        changes=[
                            {"op": "place", "thing": sw("$player.first"), "to": "new room", "by": sw("$player.first")}
                        ],
                    ),
                }
            ]
        ),
        repair_used=True,
    )
    assert world_for(loaded.package, loaded.facts).parent("player") == new_room


def test_one_new_place_per_scene_and_none_in_the_climax():
    state = state_for()
    first = JsonModel([reply(additions=[place_addition()]), review_reply()])
    assert run_draft_line(state, "Find a room.", first).records[0].stop is None
    second = JsonModel([reply(additions=[place_addition(name="another room")])])
    refused = run_draft_line(state, "Find another room.", second, repair_used=True)
    assert refused.records[0].refusals[0].code == "too_many_places"
    assert refused.records[0].refusals[0].fields == ["additions.0.kind"]
    assert not world_for(state.package, state.facts).matching_ids("another room")

    climax = state_for()
    climax.phase = "climax"
    refused = run_draft_line(
        climax,
        "Find a room now.",
        JsonModel([reply(additions=[place_addition()])]),
        repair_used=True,
    )
    assert refused.records[0].refusals[0].code == "no_places_now"
    assert refused.records[0].refusals[0].fields == ["additions.0.kind"]
    assert not world_for(climax.package, climax.facts).matching_ids("new room")


def test_a_place_never_opens_the_way_out_of_the_ground():
    root = ROOT / "data/stories/continuity-initiative"
    package = load_story_package(root)
    state = state_from_snapshot(package, load_entry_snapshot(root, "2A"), root)
    before = payload(state)
    result = run_draft_line(
        state,
        "Find a room.",
        JsonModel([reply(additions=[place_addition(parent="Facility perimeter", connects_to=("Los Angeles park",))])]),
        repair_used=True,
    )
    assert result.records[0].refusals[0].code == "bad_connection"
    assert result.records[0].refusals[0].fields == ["additions.0.connects_to"]
    assert payload(state) == before


def test_one_bad_addition_refuses_the_whole_reply():
    state = state_for()
    before = payload(state)
    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(additions=[addition(), addition(name="paper boat", ref="new2")]),
            },
        ]
    )
    result = run_draft_line(state, "Notice something.", fake, repair_used=True)
    assert result.records[0].refusals[0].code == "name_not_available"
    assert result.records[0].refusals[0].fields == ["additions.1.name"]
    assert payload(state) == before
    world = world_for(state.package, state.facts)
    assert not any(world.name(entity_id) == "paper boat" for entity_id in world.entity_ids())


def test_a_lead_without_a_real_target_is_downgraded():
    state = state_for()
    fake = FakeModel(
        [{"kind": "draft", "piece": 1, "reply": reply(additions=[addition(role="lead", points_to="a tunnel")])}]
    )
    result = run_draft_line(state, "Notice something.", fake)
    record = result.records[0]
    assert record.additions[0].role == "scenery"
    assert record.additions[0].downgraded is True
    assert record.additions[0].points_to is None


def test_scenery_never_carries_a_target():
    state = state_for()
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": reply(additions=[addition(points_to="goal")])}])
    result = run_draft_line(state, "Notice something.", fake)
    record = result.records[0]
    assert record.additions[0].points_to is None
    entity_id = record.additions[0].id
    assert not any(
        fact.predicate == "invention_points_to" and fact.subject == entity_id for fact in state.facts.asserted
    )


def test_changes_can_name_a_new_thing_by_ref():
    state = state_for()
    changes = [{"op": "place", "thing": "new1", "to": "workstation", "by": sw("$player.first")}]
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": reply(additions=[addition()], changes=changes)}])
    result = run_draft_line(state, "Notice something.", fake)
    assert result.records[0].stop is None
    world = world_for(state.package, state.facts)
    paper_boat = next(entity_id for entity_id in world.entity_ids() if world.name(entity_id) == "paper boat")
    assert world.parent(paper_boat) == "friend_workstation"


def test_nothing_appears_in_a_place_that_stays_shut():
    state = state_for()
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": reply(additions=[addition(parent="drawer")])}])
    result = run_draft_line(state, "Notice something.", fake, repair_used=True)
    assert result.records[0].refusals[0].code == "place_shut"
    assert result.records[0].refusals[0].fields == ["additions.0.parent"]
    world = world_for(state.package, state.facts)
    assert not any(world.name(entity_id) == "paper boat" for entity_id in world.entity_ids())


def test_putting_a_thing_in_an_open_container_and_shutting_it_is_allowed():
    state = state_for()
    world_for(state.package, state.facts).set_axis("friend_drawer", "open")
    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(
                    additions=[addition(parent="drawer")],
                    changes=[{"op": "state", "thing": "drawer", "value": "closed", "by": sw("$player.first")}],
                ),
            }
        ]
    )

    result = run_draft_line(state, "Notice something.", fake, repair_used=True)

    assert result.records[0].stop is None
    world = world_for(state.package, state.facts)
    paper_boat = next(entity_id for entity_id in world.entity_ids() if world.name(entity_id) == "paper boat")
    assert world.parent(paper_boat) == "friend_drawer"
    assert world.open_state("friend_drawer") == "closed"


def test_nested_new_thing_uses_the_outermost_under_relation():
    state = state_for()
    additions = [
        addition(name="small box", parent="drawer", kind="container", ref="new1", under=True),
        addition(name="paper boat", parent="new1", ref="new2"),
    ]
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": reply(additions=additions)}])

    result = run_draft_line(state, "Notice something.", fake, repair_used=True)

    assert result.records[0].stop is None
    world = world_for(state.package, state.facts)
    box = next(entity_id for entity_id in world.entity_ids() if world.name(entity_id) == "small box")
    paper_boat = next(entity_id for entity_id in world.entity_ids() if world.name(entity_id) == "paper boat")
    assert world.parent(box) == "friend_drawer"
    assert world.relation(box) == "under"
    assert world.parent(paper_boat) == box


def test_inventions_are_not_progress_and_add_no_requirement():
    with_addition = state_for()
    without_addition = state_for()
    addition_model = FakeModel([{"kind": "draft", "piece": 1, "reply": reply(additions=[addition()])}])
    plain_model = FakeModel([{"kind": "draft", "piece": 1, "reply": reply()}])
    added = run_draft_line(with_addition, "Notice something.", addition_model)
    plain = run_draft_line(without_addition, "Notice something.", plain_model)
    assert added.records[0].progress == plain.records[0].progress
    assert added.records[0].progress_kind == plain.records[0].progress_kind
    assert added.records[0].committed_facts == plain.records[0].committed_facts


@pytest.mark.parametrize("case_id", ["T02", "T07", "T09", "T24"])
def test_required_fixture_cases(case_id):
    cases = sw_data(json.loads((ROOT / "tests/fixtures/draft_turn/cases.json").read_text()))
    case = next(case for case in cases if case["id"] == case_id)
    state = state_for()
    fake = FakeModel(case["calls"])
    result = run_draft_line(state, case["line"], fake)
    assert [record.stop for record in result.records] == [None]
    assert len(fake.log) == case["expect"]["model_calls"]
    assert result.records[0].turn_after - result.records[0].turn_before == case["expect"]["turns_counted"]


def test_required_fixture_t03_survives_save_load(tmp_path):
    cases = sw_data(json.loads((ROOT / "tests/fixtures/draft_turn/cases.json").read_text()))
    t02 = next(case for case in cases if case["id"] == "T02")
    t03 = next(case for case in cases if case["id"] == "T03")
    state = state_for()
    run_draft_line(state, t02["line"], FakeModel(t02["calls"]))
    store = RuntimeStateSqliteStore(tmp_path / "draft-additions.sqlite")
    store.save("draft-additions", state)
    loaded = store.load("draft-additions", state.package)
    fake = FakeModel(t03["calls"])
    result = run_draft_line(loaded, t03["line"], fake)
    assert result.records[0].stop is None
    assert len(fake.log) == t03["expect"]["model_calls"]
    loaded_world = world_for(loaded.package, loaded.facts)
    paper_boat = next(
        entity_id for entity_id in loaded_world.entity_ids() if loaded_world.name(entity_id) == "paper boat"
    )
    assert loaded_world.parent(paper_boat) == "friend_workstation"
