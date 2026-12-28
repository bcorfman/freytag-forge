from __future__ import annotations

from pathlib import Path

from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from tests.scene_harness import authored_handoff, scene_engine
from tests.story_words import sw, sw_frozen

ROOT = Path("data/stories/continuity-initiative")


PACKAGE = load_story_package(ROOT)
NEW_THINGS = {
    "corridor_camera": "corridor camera",
    "cart_tags": "cart tags",
    "evidence_case": "Steel data case",
    "decoy_case": "empty twin",
}


def _scene():
    return next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == "2C").metadata


def _entries() -> dict:
    return {entry.id: entry for entry in PACKAGE.knowledge.knowledge}


def _routes() -> dict:
    return {storylet.id: storylet for storylet in PACKAGE.storylet_routes.storylets}


def _engine(*, true_facts: tuple[str, ...] = (), turn_index: int = 0) -> tuple[RuntimeState, RuntimeEngine]:
    return scene_engine(PACKAGE, "2C", true_facts=true_facts, turn_index=turn_index)


def _handoff(engine: RuntimeEngine, state: RuntimeState, command: str):
    return authored_handoff(engine, state, command)


def test_the_camera_the_cart_tags_and_cases_are_declared_plainly_and_placed_in_2c():
    items = {item.id: item for item in PACKAGE.world.items}
    expected_kinds = {
        "corridor_camera": "thing",
        "cart_tags": "thing",
        "evidence_case": "supporter",
        "decoy_case": "supporter",
    }
    for item_id, name in NEW_THINGS.items():
        assert item_id in items, f"missing world item {item_id}"
        item = items[item_id]
        assert item.name == name
        assert item.fixed is {"corridor_camera": True, "cart_tags": False, "evidence_case": False}.get(item_id)
        assert item.kind == expected_kinds[item_id]
        assert item.owner == ("player" if item_id == "evidence_case" else None)
        assert item_id in _scene().item_ids and item_id in _scene().item_placements, item_id
    assert items["corridor_camera"].scoped_aliases == ("camera",)
    assert items["cart_tags"].scoped_aliases == ("tags", "tag", "cart tag")
    assert items["evidence_case"].scoped_aliases == ("case", "sealed case", "steel case")
    assert items["decoy_case"].aliases == ("decoy", "twin case", "empty case", "twin")
    placements = _scene().item_placements
    assert placements["corridor_camera"].text and placements["cart_tags"].text and placements["decoy_case"].text
    assert placements["evidence_case"].text is None
    assert placements["evidence_case"].parent == "player"
    assert placements["decoy_case"].parent == "theorist"
    assert {"corridor_watch_lifted", "held_carts_known", "case_kept", "case_handed_over", "case_swapped"} <= set(
        PACKAGE.world.facts
    )


def test_three_new_optional_storylets_share_their_beats_windows_and_conditions():
    routes = _routes()
    expected = {
        "SL-2C-F": (
            {("purge_window_missed", False)},
            "scene-2c2--the-purge-order",
        ),
        "SL-2C-G": (
            {("purge_window_missed", False), ("carts_gone", False)},
            "scene-2c3--evidence-or-rescue",
        ),
    }
    for storylet_id, (conditions, source_beat) in expected.items():
        route = routes[storylet_id]
        assert route.scene_id == "2C"
        assert len(route.realizations) == 1
        realization = route.realizations[0]
        assert (route.earliest_turn, route.target_turn, route.latest_turn) == (0, 6, 6)
        actual = {(item.fact_id, item.equals) for item in route.activation_conditions}
        assert actual == conditions
        assert realization.id == f"{storylet_id}-R1"
        assert realization.source_beats == (source_beat,)
    assert "SL-2C-H" not in routes


def test_the_new_reveals_are_quiet_short_and_exact():
    entries = _entries()
    routes = _routes()
    expected = {
        "k_sl_2c_f_r1": (
            "SL-2C-F",
            "corridor_watch_lifted",
            {("purge_window_missed", False)},
            (
                ["look at", "watch", "check", "examine", "study", "look up at", "glance at"],
                ["corridor camera", "camera", "lens"],
            ),
            ["corridor_camera"],
            ("player", "theorist", "corridor_camera"),
            ("camera", sw("$theorist.first.lower"), "sweep"),
        ),
        "k_sl_2c_g_r1": (
            "SL-2C-G",
            "held_carts_known",
            {("purge_window_missed", False), ("carts_gone", False)},
            (
                ["ask", "talk to", "speak to", "question", "whisper to", "listen to", "check on"],
                ["captives", "people in the carts", "woman in the cart", "prisoners", "carts", "cart"],
            ),
            ["cart_tags"],
            ("player", "transfer_carts", "cart_tags"),
            ("held", "release", "transfer"),
        ),
    }
    forbidden = ("friend", "uprising", "broadcast", "phase two", "route", "emergency")
    for entry_id, (storylet_id, fact_id, required, evidence, reach_entity_ids, entity_ids, phrases) in expected.items():
        entry = entries[entry_id]
        assert entry.audience.kind == "public" and entry.audience.player_visible is True
        assert entry.available_in_scenes == ("2C",)
        assert entry.voiceable is False and entry.relevance.priority == -1
        assert {(item.fact_id, item.equals) for item in entry.requires} == required
        assert [list(group) for group in entry.action_evidence] == [*evidence]
        assert entry.reach_entity_ids == tuple(reach_entity_ids)
        assert entry.entity_ids == entity_ids
        assert entry.must_convey
        assert (
            len(entry.statement)
            == {
                "k_sl_2c_f_r1": len(sw("The corridor camera lets go of $theorist.first and returns to its sweep.")),
                "k_sl_2c_g_r1": len(
                    sw("The captives in the carts were held for a week and were told tonight's transfer is a release.")
                ),
            }[entry_id]
        )
        assert not any(word in entry.delivery_text.casefold() for word in forbidden)
        phrases = tuple(
            sw_frozen("$theorist.first") if phrase == sw("$theorist.first.lower") else phrase for phrase in phrases
        )
        assert all(phrase.casefold() in entry.delivery_text.casefold() for phrase in phrases)
        assert {(operation.fact_id, operation.value) for operation in entry.establishes} == {(fact_id, True)}
        realization = routes[storylet_id].realizations[0]
        assert realization.protected_knowledge_boundaries == ("secret_system_phase_two",)


def test_the_cart_captives_can_be_asked_before_the_choice():
    command = "Ask the captives in the carts what they were told."
    state, engine = _engine()
    handoff = _handoff(engine, state, command)
    assert handoff is not None and handoff.candidate.id == "k_sl_2c_g_r1"
    state, engine = _engine()
    handoff = _handoff(engine, state, command)
    assert handoff is not None and handoff.candidate.id == "k_sl_2c_g_r1"
    state, engine = _engine(true_facts=("purge_window_missed",))
    handoff = _handoff(engine, state, command)
    assert handoff is None or handoff.candidate.id != "k_sl_2c_g_r1"


def test_the_camera_lets_go_before_and_after_a_case_choice_but_not_after_the_purge_is_missed():
    command = "Look at the camera."
    for facts in ((), ("case_kept",), ("case_handed_over",)):
        state, engine = _engine(true_facts=facts)
        handoff = _handoff(engine, state, command)
        assert handoff is not None and handoff.candidate.id == "k_sl_2c_f_r1", facts
    state, engine = _engine(true_facts=("purge_window_missed",))
    handoff = _handoff(engine, state, command)
    assert handoff is None or handoff.candidate.id != "k_sl_2c_f_r1"


def test_the_case_choice_is_available_without_executive_offer_scene_and_has_three_routes():
    commands = {
        "k_sl_2c_d_r3": sw("Refuse $executive.first's price and keep the case."),
        "k_sl_2c_d_r4": sw("Hand $executive.first the data case."),
        "k_sl_2c_d_r5": sw("Let $theorist.first swap the empty twin for the real case."),
    }
    for expected_id, command in commands.items():
        state, engine = _engine()
        handoff = _handoff(engine, state, command)
        assert handoff is not None and handoff.candidate.id == expected_id


def test_friend_second_message_travels_as_a_folded_route_ticket():
    entries = _entries()
    for entry_id in ("k_sl_2c_d_r3", "k_sl_2c_d_r4", "k_sl_2c_d_r5"):
        entry = entries[entry_id]
        text = entry.delivery_text.casefold()
        assert "folded ticket" in text and "holding block" in text and "secured office" in text, entry_id
        assert "maintenance ticket" not in text and "sensor fault" not in text and "archive" not in text, entry_id
        assert sw_frozen("$friend.first").casefold() in text
        assert [list(group) for group in entry.must_convey][-2:] == [
            [sw_frozen("$executive.first's secured office"), sw_frozen("$executive.first's office")],
            ["broadcast", "open the detention cells", "combined plan"],
        ]
    pacing = {event.id: event for event in PACKAGE.pacing.events}
    first = pacing["purge_window_2c"].realizations[0].text.casefold()
    assert "carts lurch" in first and "sensor fault" not in first
    nudge = pacing["purge_nudge_2c"].realizations[0].text.casefold()
    assert "maintenance worker" in nudge and "folded ticket" in nudge and "sensor fault" not in nudge
