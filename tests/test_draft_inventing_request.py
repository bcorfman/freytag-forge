from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.draft_additions import apply_additions
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_reply import Addition, Person
from storygame.runtime.draft_request import build_draft_payload
from storygame.runtime.draft_scorer import score_line
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]
STORY = ROOT / "data" / "stories" / "continuity-initiative"


def _state() -> RuntimeState:
    return RuntimeState.bootstrap(load_story_package(STORY))


def _addition(name: str, *, kind: str = "thing", ref: str = "new1", person: dict | None = None):
    return Addition(
        ref=ref,
        name=name,
        kind=kind,
        parent="kitchen",
        description=f"A newly noticed {name}.",
        under=False,
        fixed=False,
        role="scenery",
        points_to=None,
        person=Person(**person) if person is not None else None,
        connects_to=(),
    )


def _record(**changes) -> PieceRecord:
    values = {
        "line_index": 1,
        "piece_index": 1,
        "command": "notice something",
        "scene": "1A",
        "freytag_phase": "rising",
        "objective_id": "objective",
        "turn_before": 0,
        "turn_after": 1,
        "outcome": "committed",
    }
    values.update(changes)
    return PieceRecord(**values)


def _case(terms: list[str]):
    return {"expect": {"stops": [None], "turns_counted": 1, "model_calls": 0, "terms": terms}}


def test_the_request_says_how_to_invent():
    state = _state()
    payload = build_draft_payload(
        state, command="Look around.", projection=KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    )

    instructions = payload["instructions"]
    assert instructions[2:5] == [
        "End on something already here that the player could try.",
        "You may add people, objects and one place that fit the setting.",
        "List each one you add in the additions field.",
    ]
    assert payload["reply_format"]["additions"] == {
        "max": 4,
        "required": ["ref", "name", "kind", "parent", "description"],
        "optional": ["under", "fixed", "role", "points_to", "made_from", "connects_to"],
        "ref": "new1, new2 and so on.",
        "name": "A name nothing here has yet.",
        "kind": ["thing", "container", "supporter", "character", "group", "area"],
        "parent": "The name or ref of the place it is in, or of who or what holds it.",
        "description": "What a person would notice about it. At most 300 characters.",
        "under": "true only when it goes under its parent.",
        "fixed": "true only when it is too heavy or awkward to move or carry.",
        "role": "scenery, unless it leads somewhere (lead) or blocks the way (obstacle).",
        "points_to": (
            "For a lead: goal, or the name or ref of what it leads to. For an obstacle: "
            "the name or ref of what gets past it."
        ),
        "made_from": (
            "Only for a thing the player's action makes from things already here, such as a paper boat folded "
            "from a page; list the names of those things, which the command must name."
        ),
        "person": (
            'Required for a character only: an object with two fields, "part" (who they are here) and '
            '"motivation" (what they want). '
            "At most 200 characters each."
        ),
        "connects_to": "For a place only: the listed places it opens onto.",
    }


def test_the_request_stops_offering_people_when_the_scene_is_full():
    state = _state()
    apply_additions(
        state,
        (
            _addition("first person", kind="character", person={"part": "A visitor.", "motivation": "Wants tea."}),
            _addition("second group", kind="group", ref="new2"),
        ),
    )
    payload = build_draft_payload(
        state, command="Look around.", projection=KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    )

    assert "Add no new person or group." in payload["instructions"]
    assert payload["reply_format"]["additions"]["kind"] == ["thing", "container", "supporter", "area"]
    assert "person" not in payload["reply_format"]["additions"]


def test_invented_things_and_people_are_described():
    state = _state()
    apply_additions(
        state,
        (
            _addition("new prop"),
            _addition(
                "new character", kind="character", ref="new2", person={"part": "A clerk.", "motivation": "Wants quiet."}
            ),
        ),
    )
    payload = build_draft_payload(
        state, command="Look around.", projection=KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    )

    thing = next(row for row in payload["scene"]["things"] if row["name"] == "new prop")
    person = next(row for row in payload["scene"]["people"] if row["name"] == "new character")
    assert thing["description"] == "A newly noticed new prop."
    assert person["description"] == "A newly noticed new character."
    assert person["bio"] == "A clerk. Wants quiet."


def test_the_scorer_checks_inventions():
    state = _state()
    applied = apply_additions(
        state,
        (
            _addition(
                "loose tile",
            ),
        ),
    )
    world = world_for(state.package, state.facts)
    entity_id = world.matching_ids("loose tile")[0]
    after = json.dumps(state.model_dump(mode="json", exclude={"package"}))
    record = _record(additions=[{**applied.records[0], "id": entity_id}])

    assert (
        score_line(
            _case(["description(loose tile)", "role(loose tile, scenery)"]),
            records=[record],
            published="",
            calls=[],
            snapshots={"after": after},
            package=state.package,
        ).verdict
        == "pass"
    )
    assert score_line(
        _case(["description(loose tile)"]),
        records=[record],
        published="",
        calls=[],
        snapshots={"after": after},
        package=None,
    ).unscored == ("description(loose tile)",)
    assert score_line(
        _case(["description(loose tile)"]),
        records=[record],
        published="",
        calls=[],
        snapshots={"after": after.replace("loose tile", "other")},
        package=state.package,
    ).failed
    assert score_line(
        _case(["role(loose tile, lead)"]),
        records=[record],
        published="",
        calls=[],
        snapshots={"after": after},
        package=state.package,
    ).failed

    downgraded = _record(additions=[{**applied.records[0], "id": entity_id, "downgraded": True}])
    assert (
        score_line(
            _case(["downgraded(loose tile)"]),
            records=[downgraded],
            published="",
            calls=[],
            snapshots={"after": after},
            package=state.package,
        ).verdict
        == "pass"
    )
    assert score_line(
        _case(["downgraded(loose tile)"]),
        records=[record],
        published="",
        calls=[],
        snapshots={"after": after},
        package=state.package,
    ).failed
    opened = _record(thread_events=[{"thread_id": "t", "event": "opened"}])
    assert score_line(_case(["no_thread(loose tile)"]), records=[record], published="", calls=[]).verdict == "pass"
    assert score_line(_case(["no_thread(loose tile)"]), records=[opened], published="", calls=[]).failed == (
        ("no_thread(loose tile)", "thread_opened"),
    )
    assert score_line(
        _case(["description(loose tile)"]),
        records=[record],
        published="",
        calls=[],
        snapshots={},
        package=state.package,
    ).unscored == ("description(loose tile)",)


def test_saved_state_comparison_ignores_set_order_but_not_membership():
    state = _state()
    payload = state.model_dump(mode="json", exclude={"package"})
    reordered = json.loads(json.dumps(payload))
    for key in ("asserted",):
        reordered["facts"][key] = list(reversed(reordered["facts"][key]))
    reordered["active_event_ids"] = list(reversed(reordered["active_event_ids"]))
    reordered["fired_event_ids"] = list(reversed(reordered["fired_event_ids"]))
    snapshots = {"after": json.dumps(payload), "reloaded": json.dumps(reordered)}
    case = {"expect": {"stops": [], "turns_counted": 0, "model_calls": 0, "terms": ["after_save_load(same_state)"]}}
    assert (
        score_line(case, records=[], published="", calls=[], snapshots=snapshots, package=state.package).verdict
        == "pass"
    )


def test_reply_format_says_clarify_is_always_present_and_names_the_exact_change_types():
    from storygame.runtime.draft_request import _reply_format

    common = {
        "side": False,
        "has_opportunities": False,
        "has_people_room": False,
        "has_places_room": False,
        "protagonist": "Kristin",
    }
    with_state = _reply_format(has_state=True, **common)
    without_state = _reply_format(has_state=False, **common)
    assert with_state["clarify"].startswith("Always include this field. Use [] unless")
    assert with_state["changes"]["op"] == "Each change has an op that is exactly one of: place, state, damage."
    assert without_state["changes"]["op"] == "Each change has an op that is exactly one of: place, damage."
