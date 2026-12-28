from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from storygame.runtime.draft_history import record_to_log, records_from_log
from storygame.runtime.draft_names import bind_name
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_request import (
    ALWAYS_LINES,
    CONDITIONAL_LINES,
    TRIGGERS,
    build_draft_payload,
    instruction_lines,
)
from storygame.runtime.draft_screenplay import BRIEFING_LINES
from storygame.runtime.draft_wire import render_draft
from storygame.runtime.engine_text import protagonist_name
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.facts import Fact
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from storygame.story_package.models import scene_entry_texts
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

    assert list(payload)[:5] == ["instructions", "reply_format", "command", "scene", "PLACES"]
    assert payload["instructions"]
    assert payload["command"] == "Inspect the room."
    assert payload["scene"].keys() == {"protagonist", "place", "things", "people", "custody"}
    assert "outline" not in payload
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
    assert set(payload["reply_format"]["attempt"]) == {"about", "relocates", "makes"}
    assert json.loads(json.dumps(payload)) == payload
    assert state.current_scene_id == "1A"


def test_damage_format_says_when_damage_is_meant():
    _, payload = _payload(ROOT / "data" / "stories" / "continuity-initiative")
    reply_format, _ = render_draft(payload)

    assert (
        "Use damage only when a thing is destroyed or can no longer be used. "
        "Describe tearing, bending or marking in the prose only."
    ) in reply_format


def test_request_uses_everyday_protagonist_name_and_binds_both_forms():
    state, payload = _payload(ROOT / "data" / "stories" / "continuity-initiative")

    assert payload["scene"]["protagonist"] == sw("$player.first")
    assert bind_name(state, sw("$player.first")).entity_id == "player"
    assert bind_name(state, sw("$player.full")).entity_id == "player"


def test_request_sends_only_lines_the_scene_needs():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    state, payload = _payload(root, command="Inspect the room.")

    assert len(payload["instructions"]) < 29
    briefing_lines = {line for lines in BRIEFING_LINES.values() for line in lines}
    assert all(
        line in briefing_lines
        or line in ALWAYS_LINES
        or any(
            line == template.format(protagonist=protagonist_name(state.package), answer="answer")
            for _, template in CONDITIONAL_LINES
        )
        for line in payload["instructions"]
    )


def test_outline_instruction_keeps_following_lines_in_position():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    state, payload = _payload(root, "2A")
    assert payload["instructions"][:4] == [*ALWAYS_LINES[:2], ALWAYS_LINES[2], ALWAYS_LINES[3]]
    assert payload["instructions"][3] == ALWAYS_LINES[3]
    assert state.current_scene_id == "2A"


def test_outline_instruction_is_selected_without_shifting_later_lines():
    protagonist = sw("$player.first")
    without_outline = instruction_lines(protagonist, {"outline": False})
    without_outline_default = instruction_lines(protagonist, {})
    with_outline = instruction_lines(protagonist, {"outline": True})

    assert without_outline[:3] == [ALWAYS_LINES[0], ALWAYS_LINES[1], ALWAYS_LINES[3]]
    assert without_outline_default == without_outline
    assert with_outline[:4] == [ALWAYS_LINES[0], ALWAYS_LINES[1], ALWAYS_LINES[2], ALWAYS_LINES[3]]
    assert ALWAYS_LINES[2] not in without_outline
    assert with_outline.count(ALWAYS_LINES[2]) == 1
    assert with_outline.count(ALWAYS_LINES[3]) == 1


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
        BRIEFING_LINES["not_known_yet_opportunity"][0],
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

    assert sw("$friend.first is missing.") not in calm.get("known", [])
    assert sw("$friend.first is missing.") in photograph["known"]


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
    phone = next(row for row in phone_payload["scene"]["things"] if row["name"] == sw("$friend.first's phone"))

    assert memory_card["held_by"] == sw("$player.first")
    assert "placed" not in memory_card
    assert phone["placed"] == "on the kitchen floor"


def test_request_omits_pressure_when_only_punctuation_and_spacing_differ():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    state, payload = _payload(root)
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    projection = projection.model_copy(update={"pressure": sw("  FIND evidence of $friend.first's disappearance!!!  ")})

    rebuilt = build_draft_payload(state, command="Inspect the room.", projection=projection)

    assert rebuilt.get("outline") == payload.get("outline")


def test_outline_left_out_when_pressure_matches_objective():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    _state, payload = _payload(root, "1A")
    system, user = render_draft(payload) if "outline" in payload else ("", "")

    assert "outline" not in payload
    assert "Outline goal" not in user
    assert "Pressure" not in user
    assert "Use the scene outline" not in system
    assert payload["instructions"][:3] == [*ALWAYS_LINES[:2], ALWAYS_LINES[3]]


def test_scene_with_its_own_pressure_keeps_the_pressure_line():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    _state, payload = _payload(root, "2A")
    system, user = render_draft(payload)

    assert set(payload["outline"]) == {"pressure"}
    assert "- Pressure:" in user
    assert "Use the scene outline" in system


def test_empty_pressure_does_not_create_an_outline_entry():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    state, _payload_value = _payload(root, "1A")
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "").model_copy(update={"pressure": ""})

    payload = build_draft_payload(state, command="Inspect the room.", projection=projection)

    assert "outline" not in payload


def test_off_route_keeps_none_now_goal():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    state, _payload_value = _payload(root, "1A")
    state.facts.assert_fact(Fact(predicate="off_route", subject="story", value="true"))
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")

    payload = build_draft_payload(state, command="Inspect the room.", projection=projection)

    assert payload["outline"] == {"goal": "None now. The planned story can no longer finish."}


def _record(
    *,
    scene: str,
    line_index: int,
    piece_index: int,
    text: str,
    turn_before: int = 0,
    outcome: Literal["committed", "rejected"] = "committed",
) -> PieceRecord:
    return PieceRecord(
        line_index=line_index,
        piece_index=piece_index,
        command="Inspect the room.",
        scene=scene,
        freytag_phase="exposition",
        objective_id="objective",
        turn_before=turn_before,
        turn_after=turn_before + 1 if outcome == "committed" else turn_before,
        outcome=outcome,
        stop="piece_failure" if outcome == "rejected" else None,
        rejected=outcome == "rejected",
        text=text,
    )


def test_just_shown_is_the_entry_text_only_on_the_first_turn_of_the_scene():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    state, _payload_value = _payload(root, "1A")
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    first = build_draft_payload(state, command="Inspect the room.", projection=projection)
    state.turn_index = state.scene_entered_at_turn + 1
    state.draft_log = (record_to_log(_record(scene="1A", line_index=1, piece_index=1, text="A prior reply.")),)

    second = build_draft_payload(
        state,
        command="Inspect the room.",
        projection=projection,
        earlier=records_from_log(state.draft_log),
        line_index=2,
    )

    assert "just_shown" not in first
    assert "just_shown" not in second


def test_scripted_opening_scene_sends_no_just_shown_on_its_first_turn():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    state, payload = _payload(root, "1A", command="Inspect the room.")

    assert "just_shown" not in payload
    _system, user = render_draft(payload)
    assert "Just shown" not in user
    assert all(text not in user for text in ("Not knowing", "too frantic", sw("calls for $friend.nickname")))


def test_scene_without_a_scripted_opening_still_sends_its_entry_text_on_the_first_turn():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    state, _payload_value = _payload(root, "2A")
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    scene = next(item for item in state.package.scenes if item.metadata.scene_id == "2A")
    true_facts = {fact.predicate for fact in state.facts.asserted if str(fact.value).lower() == "true"}
    entry_text = "\n\n".join(scene_entry_texts(scene.metadata, true_facts)).strip()

    payload = build_draft_payload(state, command="Inspect the room.", projection=projection)

    assert payload["just_shown"] == entry_text


def test_first_turn_photograph_command_still_recalls_missing():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    state, _payload_value = _payload(root, "1A", command="Study the lake photograph closely.")
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "Study the lake photograph closely.")

    payload = build_draft_payload(
        state,
        command="Study the lake photograph closely.",
        projection=projection,
    )

    assert sw("$friend.first is missing.") in payload["known"]


def test_just_shown_never_carries_an_earlier_turn_prose():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    state, _payload_value = _payload(root, "1A")
    state.turn_index = state.scene_entered_at_turn + 1
    state.draft_log = (record_to_log(_record(scene="1A", line_index=1, piece_index=1, text="An earlier turn.")),)
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")

    payload = build_draft_payload(
        state,
        command="Inspect the room.",
        projection=projection,
        earlier=records_from_log(state.draft_log),
        line_index=2,
    )

    assert "just_shown" not in payload


def test_just_shown_ignores_prose_from_an_earlier_scene():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    state, _payload_value = _payload(root, "2A")
    state.turn_index = state.scene_entered_at_turn + 1
    state.draft_log = (record_to_log(_record(scene="1A", line_index=2, piece_index=1, text="The old scene reply.")),)
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")

    payload = build_draft_payload(
        state,
        command="Inspect the room.",
        projection=projection,
        earlier=records_from_log(state.draft_log),
        line_index=2,
    )

    assert payload["just_shown"]
    assert "The old scene reply." not in payload["just_shown"]


def test_just_shown_ignores_a_noncommitted_piece():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    state, _payload_value = _payload(root, "1A")
    state.draft_log = (
        record_to_log(
            _record(scene="1A", line_index=2, piece_index=1, text="An uncommitted reply.", outcome="rejected")
        ),
    )
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")

    payload = build_draft_payload(
        state,
        command="Inspect the room.",
        projection=projection,
        earlier=records_from_log(state.draft_log),
        line_index=2,
    )

    assert "just_shown" not in payload


def test_compound_second_piece_still_gets_the_first_piece():
    root = ROOT / "data" / "stories" / "continuity-initiative"
    state, _payload_value = _payload(root, "1A")
    state.turn_index = state.scene_entered_at_turn + 1
    earlier = (_record(scene="1A", line_index=2, piece_index=1, text="The first piece."),)
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")

    payload = build_draft_payload(
        state, command="Inspect the room.", projection=projection, earlier=earlier, line_index=2
    )

    assert payload["just_shown"] == "The first piece."


def test_request_includes_placed_authored_phone_placement():
    _state, payload = _payload(ROOT / "data" / "stories" / "continuity-initiative")

    phone = next(row for row in payload["scene"]["things"] if row["name"] == sw("$friend.first's phone"))

    assert phone["placed"] == "on the kitchen floor"


def test_friend_phone_row_carries_the_passcode():
    _state, payload = _payload(ROOT / "data" / "stories" / "continuity-initiative")

    phone = next(row for row in payload["scene"]["things"] if row["name"] == sw("$friend.first's phone"))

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

    phone = next(row for row in payload["scene"]["things"] if row["name"] == sw("$friend.first's phone"))

    assert "placed" not in phone


def test_request_never_includes_placed_for_people():
    _state, payload = _payload(ROOT / "data" / "stories" / "continuity-initiative")

    assert all("placed" not in row for row in payload["scene"]["people"])


def test_rendered_request_includes_placed_phone_text():
    _state, payload = _payload(ROOT / "data" / "stories" / "continuity-initiative")

    _system, user = render_draft(payload)

    assert sw("- $friend.first's phone. Place: $friend.first's kitchen. It is on the kitchen floor.") in user
