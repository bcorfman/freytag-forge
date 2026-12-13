from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.draft_names import bind_name
from storygame.runtime.draft_request import (
    ALWAYS_LINES,
    CONDITIONAL_LINES,
    TRIGGERS,
    build_draft_payload,
)
from storygame.runtime.draft_wire import render_draft
from storygame.runtime.engine_text import protagonist_name
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.facts import Fact
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

ROOT = Path(__file__).parents[1]


def _state(root: Path, scene_id: str = "1A"):
    package = load_story_package(root)
    snapshot_path = root / "entry" / f"{scene_id}.json"
    if snapshot_path.exists():
        return state_from_snapshot(package, load_entry_snapshot(root, scene_id), root)
    return RuntimeState.bootstrap(package)


def _payload(root: Path, scene_id: str = "1A", command: str = "Inspect the room."):
    state = _state(root, scene_id)
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    return state, build_draft_payload(state, command=command, projection=projection)


def test_request_has_the_approved_sections():
    state, payload = _payload(ROOT / "data" / "stories" / "continuity-initiative")

    assert list(payload)[:6] == ["instructions", "reply_format", "command", "scene", "outline", "PLACES"]
    assert payload["instructions"]
    assert payload["command"] == "Inspect the room."
    assert payload["scene"].keys() == {"protagonist", "place", "things", "people", "custody"}
    assert payload["outline"].keys() == {"goal"}
    assert payload["reply_format"]["fields"] == [
        "prose",
        "attempt",
        "clarify",
        "additions",
        "changes",
        "commitments",
        "discovery",
    ]
    assert payload["reply_format"]["prose"] == "The story text for this command."
    assert set(payload["reply_format"]["attempt"]) == {"about", "relocates"}
    assert json.loads(json.dumps(payload)) == payload
    assert state.current_scene_id == "1A"


def test_request_uses_everyday_protagonist_name_and_binds_both_forms():
    state, payload = _payload(ROOT / "data" / "stories" / "continuity-initiative")

    assert payload["scene"]["protagonist"] == sw("$player.first")
    assert bind_name(state, sw("$player.first")).entity_id == "player"
    assert bind_name(state, sw("$player.full")).entity_id == "player"


def test_request_sends_only_lines_the_scene_needs():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    state, payload = _payload(root, command="Inspect the room.")

    assert len(payload["instructions"]) < 29
    assert all(
        line in ALWAYS_LINES
        or any(
            line == template.format(protagonist=protagonist_name(state.package), answer="answer")
            for _, template in CONDITIONAL_LINES
        )
        for line in payload["instructions"]
    )


def test_discovery_instruction_and_reply_format_follow_offered_opportunity():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    package = load_story_package(root)
    offered_state = RuntimeState.bootstrap(package)
    offered_state.active_event_ids.update({"SL-1A-E", "SL-1A-F"})
    for reveal_id in ("k_sl_1a_f_r1", "k_sl_1a_f_r3"):
        reveal = package.knowledge_indexes.by_id[reveal_id]
        for effect in reveal.establishes:
            offered_state.facts.assert_fact(
                Fact(predicate=effect.fact_id, subject="story", value=str(effect.value).lower())
            )
        offered_state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject=reveal_id, value="true"))
        offered_state.fired_event_ids.add(reveal.source.storylet_id)

    offered_projection = KnowledgeProjector().project(offered_state, PLAYER_AUDIENCE, "")
    offered_payload = build_draft_payload(offered_state, command="Inspect the drawer.", projection=offered_projection)
    discovery_lines = [line for line in offered_payload["instructions"] if "discovery" in line.casefold()]
    assert discovery_lines == [
        "Request a listed discovery only when the command fulfills its stated condition.",
        "When the command does what a listed opportunity asks for, put its handle in the discovery field.",
        "Leave protected discovery text to the game.",
    ]
    assert (
        offered_payload["reply_format"]["discovery"]
        == "Null, or the handle of the listed opportunity the command fulfills."
    )

    state = RuntimeState.bootstrap(package)
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    payload = build_draft_payload(state, command="Inspect the room.", projection=projection)
    assert all("discovery" not in line.casefold() for line in payload["instructions"])
    assert payload["reply_format"]["discovery"] is None


def test_command_narrows_the_request():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    broad = _payload(root, command="Inspect the room.")[1]
    narrow = _payload(root, command="Inspect the wooden chair.")[1]

    assert narrow["scene"] != broad["scene"]
    assert narrow["scene"]["protagonist"] == broad["scene"]["protagonist"]


def test_unrecognised_command_is_not_narrowed():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    first = _payload(root, command="Inspect the room.")[1]
    second = _payload(root, command="Sing nonsense.")[1]

    first["command"] = second["command"]
    assert first == second


def test_every_line_is_always_on_or_has_a_trigger():
    assert set(TRIGGERS) == {trigger for trigger, _ in CONDITIONAL_LINES}
    assert all(line in ALWAYS_LINES for line in ALWAYS_LINES)
    assert all(trigger in TRIGGERS for trigger, _ in CONDITIONAL_LINES)


def test_hold_instructions_include_the_two_adjacent_hold_lines():
    _, payload = _payload(ROOT / "data" / "stories" / "continuity-initiative", command="Take the wooden chair.")
    lines = payload["instructions"]
    first = "When a person ends up holding a thing, report a place change of the thing to that person."
    assert (
        lines[lines.index(first) + 1] == "When a person ends up on a seat or in a vehicle, report a place change to it."
    )


def test_request_does_not_depend_on_the_command():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    first = _payload(root, command="Inspect the wooden chair.")[1]
    second = _payload(root, command="Look at the wooden chair.")[1]

    first["command"] = second["command"]
    assert first == second


def test_request_leaves_out_hidden_things_and_unshown_text():
    state, payload = _payload(ROOT / "data" / "stories" / "continuity-initiative")
    text = json.dumps(payload)
    world = world_for(state.package, state.facts)

    assert not any(item.id in text for item in state.package.world.items if world.is_hidden(item.id))
    assert all(delivery.fallback_text not in text for delivery in state.package.deliveries)
    assert all(delivery.cue_text not in text for delivery in state.package.deliveries if delivery.cue_text)
    assert all(
        candidate.earn_when not in text for candidate in state.package.knowledge.knowledge if candidate.earn_when
    )
    assert "knowledge" not in payload


def _package_with_resting_claim():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    package = load_story_package(root)
    claim = next(item for item in package.knowledge.knowledge if item.id == "k_scene_1a_entry")
    knowledge = package.knowledge.model_copy(
        update={
            "knowledge": tuple(
                claim.model_copy(update={"shown_once": True, "recalled_by": ("lake_photograph",)})
                if item.id == claim.id
                else item
                for item in package.knowledge.knowledge
            )
        }
    )
    return package.model_copy(update={"knowledge": knowledge}), claim


def test_rested_claim_is_left_out_of_known():
    package, claim = _package_with_resting_claim()
    state = RuntimeState.bootstrap(package)
    state.turn_index = 1
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "Inspect the room.")

    payload = build_draft_payload(state, command="Inspect the room.", projection=projection)

    assert claim.id in {item.id for item in projection.committed_knowledge}
    assert "known" not in payload


def test_non_rested_claim_stays_in_known():
    package, claim = _package_with_resting_claim()
    state = RuntimeState.bootstrap(package)
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "Inspect the room.")

    payload = build_draft_payload(state, command="Inspect the room.", projection=projection)

    assert claim.id in {item.id for item in projection.committed_knowledge}
    assert claim.statement in payload["known"]


def test_rested_claim_returns_to_known_when_the_command_names_a_recall_entity():
    package, claim = _package_with_resting_claim()
    state = RuntimeState.bootstrap(package)
    state.turn_index = 1
    command = "Inspect the lake photograph."
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")

    payload = build_draft_payload(state, command=command, projection=projection)

    assert claim.statement in payload["known"]


def test_1a_turn_leaves_out_the_missing_person_fact_except_for_the_lake_photograph():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    state = _state(root, "1A")
    state.turn_index = state.scene_entered_at_turn + 1
    projector = KnowledgeProjector()
    projection = projector.project(state, PLAYER_AUDIENCE, "")

    calm = build_draft_payload(state, command="Pour a glass of water at the sink.", projection=projection)
    photograph = build_draft_payload(state, command="Study the lake photograph closely.", projection=projection)

    assert "Josephine is missing." not in calm.get("known", [])
    assert "Josephine is missing." in photograph["known"]


def test_request_names_bind_back():
    for root in (
        ROOT / "data" / "stories" / "continuity-initiative",
        ROOT / "tests" / "fixtures" / "stories" / "lighthouse-keeper",
    ):
        package = load_story_package(root)
        for scene in package.scenes:
            state = _state(root, scene.metadata.scene_id)
            projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
            payload = build_draft_payload(state, command="Inspect the room.", projection=projection)
            names = [row["name"] for group in (payload["scene"]["things"], payload["scene"]["people"]) for row in group]
            places = payload["PLACES"]
            names.extend([places["here"]["name"], *(row["name"] for row in places["reachable"])])
            assert all(bind_name(state, name).status == "bound" for name in names)


def test_request_lists_seats_and_places():
    state, payload = _payload(ROOT / "data" / "stories" / "continuity-initiative")
    workstation_chair = next(row for row in payload["scene"]["things"] if row["name"] == "wooden chair")

    assert workstation_chair["seats"] == [{"taken_by": None}]
    assert payload["PLACES"]["here"]["name"] == world_for(state.package, state.facts).name(
        world_for(state.package, state.facts).area(state.package.world.protagonist_id)
    )
    assert isinstance(payload["PLACES"]["reachable"], list)
    assert isinstance(payload["PLACES"]["shut"], list)
    assert isinstance(payload["PLACES"]["WITH"], list)

    for row in payload["scene"]["things"] + payload["scene"]["people"]:
        assert "relation" not in row
        assert all(set(condition) == {"now", "can_be"} for condition in row.get("conditions", []))


def test_request_describes_carrying_and_nested_things_without_relations():
    _, payload = _payload(ROOT / "data" / "stories" / "continuity-initiative", "1B")

    memory_card = next(
        row for row in payload["scene"]["things"] if row["name"] == sw("$friend.first's $key_evidence.noun")
    )
    laptop = next(row for row in payload["scene"]["things"] if row["name"] == sw("$player.first's laptop"))

    assert memory_card == {
        "name": sw("$friend.first's $key_evidence.noun"),
        "held_by": sw("$player.first"),
    }
    assert laptop["place"] == "center console"
    assert "held_by" not in laptop
    assert all("relation" not in row for group in payload["scene"].values() if isinstance(group, list) for row in group)


def test_request_omits_placed_for_held_things_but_keeps_phone_placement():
    _, held_payload = _payload(ROOT / "data" / "stories" / "continuity-initiative", "1B")
    memory_card = next(
        row for row in held_payload["scene"]["things"] if row["name"] == sw("$friend.first's $key_evidence.noun")
    )

    _, phone_payload = _payload(ROOT / "data" / "stories" / "continuity-initiative")
    phone = next(row for row in phone_payload["scene"]["things"] if row["name"] == "Josephine's phone")

    assert memory_card["held_by"] == sw("$player.first")
    assert "placed" not in memory_card
    assert phone["placed"] == "on the kitchen floor"


def test_request_omits_pressure_when_only_punctuation_and_spacing_differ():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    state, payload = _payload(root)
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    projection = projection.model_copy(update={"pressure": sw("  FIND evidence of $friend.first's disappearance!!!  ")})

    rebuilt = build_draft_payload(state, command="Inspect the room.", projection=projection)

    assert rebuilt["outline"] == payload["outline"]


def test_request_includes_placed_authored_phone_placement():
    _state, payload = _payload(ROOT / "data" / "stories" / "continuity-initiative")

    phone = next(row for row in payload["scene"]["things"] if row["name"] == "Josephine's phone")

    assert phone["placed"] == "on the kitchen floor"


def test_friend_phone_row_carries_the_passcode():
    _state, payload = _payload(ROOT / "data" / "stories" / "continuity-initiative")

    phone = next(row for row in payload["scene"]["things"] if row["name"] == "Josephine's phone")

    assert "known its passcode for years" in phone["description"]


def test_request_omits_placed_for_things_without_authored_placement():
    state, payload = _payload(ROOT / "data" / "stories" / "continuity-initiative")
    world = world_for(state.package, state.facts)

    for row in payload["scene"]["things"]:
        entity_id = world.resolve(row["name"])
        if world.place_text(entity_id) is None:
            assert "placed" not in row


def test_request_omits_placed_authored_phone_placement_after_wk_moved():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    state = _state(root)
    state.facts.assert_fact(Fact(predicate="wk_moved", subject="friend_phone", value="true"))
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    payload = build_draft_payload(state, command="Inspect the room.", projection=projection)

    phone = next(row for row in payload["scene"]["things"] if row["name"] == "Josephine's phone")

    assert "placed" not in phone


def test_request_never_includes_placed_for_people():
    _state, payload = _payload(ROOT / "data" / "stories" / "continuity-initiative")

    assert all("placed" not in row for row in payload["scene"]["people"])


def test_rendered_request_includes_placed_phone_text():
    _state, payload = _payload(ROOT / "data" / "stories" / "continuity-initiative")

    _system, user = render_draft(payload)

    assert "- Josephine's phone. Place: Josephine's kitchen. It is on the kitchen floor." in user
