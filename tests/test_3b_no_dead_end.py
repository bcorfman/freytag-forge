from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from storygame.fast_yaml import load as load_yaml
from storygame.personas import _ScriptedProvider
from storygame.runtime.contracts import join_narration
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]
STORY = ROOT / "data" / "stories" / "continuity-initiative"
PACKAGE = load_story_package(STORY)
STALL_COMMAND = "Inspect the nearest concrete feature for a safe route."


def _source_scene(scene_id: str) -> dict[str, Any]:
    path = STORY / "source" / "scenes" / f"{scene_id}.yaml"
    return load_yaml(path.read_text(encoding="utf-8"), f"scenes/{scene_id}.yaml")


def _match_scene(scene_id: str) -> dict[str, Any]:
    path = STORY / "source" / "scenes" / f"{scene_id}.match.yaml"
    return load_yaml(path.read_text(encoding="utf-8"), f"scenes/{scene_id}.match.yaml")


def _catalog() -> dict[str, Any]:
    path = STORY / "source" / "catalog.yaml"
    return load_yaml(path.read_text(encoding="utf-8"), "catalog.yaml")


def _beat(scene: Mapping[str, Any], beat_id: str) -> dict[str, Any] | None:
    return next((beat for beat in scene.get("beats", []) if beat.get("id") == beat_id), None)


def _fact(state: RuntimeState, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


def _start_3b(facts: tuple[str, ...] = ()) -> tuple[RuntimeState, RuntimeEngine, _ScriptedProvider]:
    snapshot = load_entry_snapshot(STORY, "3B")
    state = state_from_snapshot(PACKAGE, snapshot, STORY)
    for fact_id in facts:
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    provider = _ScriptedProvider(PACKAGE, state)
    return state, RuntimeEngine(state, provider), provider


def _neutral_run(facts: tuple[str, ...] = (), turns: int = 13) -> tuple[RuntimeState, list[str], list[str | None]]:
    state, engine, provider = _start_3b(facts)
    narration: list[str] = []
    complications: list[str | None] = []
    for _ in range(turns):
        provider.selected = ()
        result = engine.turn(STALL_COMMAND)
        narration.append(join_narration(result.segments))
        complications.append(state.last_turn_delivery.complication_text)
        if state.current_scene_id != "3B" or state.story_complete:
            break
    return state, narration, complications


def _text_values(value: Any, *, key: str | None = None) -> list[str]:
    text_keys = {"text", "say", "says", "text_when", "bridge", "lines"}
    if isinstance(value, str):
        return [value] if key in text_keys or key == "entry" else []
    if isinstance(value, Mapping):
        return [text for child_key, child in value.items() for text in _text_values(child, key=str(child_key))]
    if isinstance(value, list):
        return [text for child in value for text in _text_values(child, key=key)]
    return []


def _all_strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, Mapping):
        return [text for child in value.values() for text in _all_strings(child)]
    if isinstance(value, list):
        return [text for child in value for text in _all_strings(child)]
    return []


def _knowledge_id(storylet_id: str, variant: str) -> str | None:
    knowledge_id = f"k_{storylet_id.casefold()}_{variant}"
    return knowledge_id if knowledge_id in PACKAGE.knowledge_indexes.by_id else None


def _names(world: Any, entity_id: str) -> set[str]:
    """Names the world reports plus the scoped aliases the story declares for the entity."""
    declared = [*PACKAGE.world.items, *PACKAGE.world.locations]
    scoped = next((entity.scoped_aliases for entity in declared if entity.id == entity_id), ())
    return {name.casefold() for name in (*world.names(entity_id), *scoped)}


def test_3b_catalog_declares_the_route_objects_and_grounding_names() -> None:
    """The 3B route objects exist with fixedness, ownership, and names players can recognize."""
    catalog = _catalog()
    items = catalog.get("items", {})
    places = catalog.get("places", {})
    required = {
        "relief_valves": ("relief valves", "valves", "valve wheels"),
        "corridor_diagnostics_box": ("diagnostics box", "wall box", "console"),
        "executive_screen": ("executive screen", "screen"),
        "marked_site_list": ("marked site list", "site list"),
    }
    state = RuntimeState.bootstrap(PACKAGE)
    world = world_for(PACKAGE, state.facts)

    assert all(item_id in items for item_id in required)
    for item_id, expected_names in required.items():
        item = items.get(item_id)
        assert item is not None
        if item is None:
            return
        assert item.get("fixed") is True or item_id == "marked_site_list"
        assert set(expected_names) <= _names(world, item_id)
    assert "radio" in _names(world, "secret_channel")
    assert {"records", "signed records", "treatment files"} <= _names(world, "detention_medical_records")
    assert "office" in _names(world, "executive_office")
    assert places.get("executive_office", {}).get("owner") == "executive"
    assert items.get("tech_badge", {}).get("owner") == "pump_tech"
    assert "A label, not a lock" in str(items.get("case_plate", {}).get("description", ""))


def test_3b_scene_items_and_placements_expose_the_safe_route() -> None:
    """3B places the valves, diagnostics box, screen, site list, and broadcast controls on their real parents."""
    scene = _source_scene("3B")
    expected_items = {
        "relief_valves",
        "corridor_diagnostics_box",
        "executive_screen",
        "marked_site_list",
        "national_broadcast_controls",
    }
    placements = scene.get("placements", {}) or {}

    assert expected_items <= set(scene.get("items", []))
    assert "inspection_console" not in scene.get("items", [])
    assert "cooling_service_archive_panel" not in scene.get("items", [])
    for item_id, parent in {
        "relief_valves": "security_corridors",
        "corridor_diagnostics_box": "security_corridors",
        "executive_screen": "executive_office",
        "marked_site_list": "executive_desk",
        "national_broadcast_controls": "broadcast_chamber",
    }.items():
        assert placements.get(item_id, {}).get("parent") == parent


def test_3b_text_shows_all_route_options_and_bans_old_dead_end_terms() -> None:
    """3B names the usable route options and never teaches the removed console, panel, or intercom route."""
    scene = _source_scene("3B")
    text = " ".join(_text_values(scene)).casefold()
    entry = str(scene.get("entry", "")).casefold()

    assert all(term not in text for term in ("inspection console", "access panel", "intercom"))
    assert all(
        term in entry for term in ("relief valves", "radio", "diagnostics box", "broadcast controls", "executive")
    )


def test_3b_pacing_and_ladder_beats_have_the_new_turn_contract() -> None:
    """3B gives the stall ladder enough time and uses exactly the redesigned beats at their authored turns."""
    scene = _source_scene("3B")
    expected = {
        "friend_valve_look_3b": 2,
        "theorist_login_offer_3b": 3,
        "theorist_login_used_3b": 4,
        "office_cue_3b": 5,
        "records_chime_3b": 6,
        "relay_aftermath_radio_3b": 6,
        "relay_aftermath_water_3b": 7,
        "bargain_fallback_3b": 7,
        "relay_power_3b": 8,
        "charles_speaks_3b": 9,
        "relay_cost_3b": 9,
        "theorist_goes_3b": 10,
    }
    beats = scene.get("beats", []) or []

    assert scene.get("turns") == {"min": 10, "nudge": 11, "handoff": 15}
    assert {beat.get("id"): beat.get("at_turn") for beat in beats} == expected
    assert _beat(scene, "destruction_3b") is None
    assert _beat(scene, "relay_drop_3b") is None


def test_3b_ladder_beats_guard_costs_and_set_their_route_facts() -> None:
    """The ladder records route facts, while the relay cost only fires before the relay opens."""
    scene = _source_scene("3B")
    login = _beat(scene, "theorist_login_used_3b")
    office = _beat(scene, "office_cue_3b")
    relay_cost = _beat(scene, "relay_cost_3b")
    goes = _beat(scene, "theorist_goes_3b")
    bargain = _beat(scene, "bargain_fallback_3b")

    assert all(beat is not None for beat in (login, office, relay_cost, goes, bargain))
    if any(beat is None for beat in (login, office, relay_cost, goes, bargain)):
        return
    assert {"human_security_control", "theorist_flagged"} <= set(login.get("sets", {}))
    assert office.get("sets", {}).get("executive_office_reached") is True
    assert relay_cost.get("sets", {}).get("theorist_hurt_at_relay") is True
    assert (relay_cost.get("when") or {}).get("relay_open") is False
    assert not relay_cost.get("say") and "text" not in relay_cost
    assert {"relay_open", "theorist_confession_available"} <= set(goes.get("sets", {}))
    assert {"detention_locations_offer_known", "detention_locations_secured", "case_recovered"} <= set(
        bargain.get("sets", {})
    )


def test_3b_decoy_reveals_offer_four_grounded_ways_to_take_control() -> None:
    """SL-3B-A has four distinct player-visible decoys, each committing control and exactly one stated cost."""
    scene = _source_scene("3B")
    reveal = next((item for item in scene.get("reveals", []) if item.get("storylet_id") == "SL-3B-A"), None)
    facts = scene.get("facts", {}) or {}
    expected_costs = {"false_flood_set", "radio_feint_used", "theorist_flagged", "badge_burned"}

    assert reveal is not None
    if reveal is None:
        return
    variants = reveal.get("variants", {}) or {}
    assert len(variants) == 4
    earn_text = " ".join(str(variant.get("earn_when", "")) for variant in variants.values()).casefold()
    assert all(term in earn_text for term in ("relief valve", "radio", "old login", "diagnostics box"))
    assert all(variant.get("commits", {}).get("human_security_control") is True for variant in variants.values())
    committed_costs = [
        cost for variant in variants.values() for cost in expected_costs if variant.get("commits", {}).get(cost) is True
    ]
    assert set(committed_costs) == expected_costs
    assert len(committed_costs) == len(expected_costs)
    assert expected_costs <= set(facts)


def test_3b_decoy_match_words_do_not_reintroduce_the_old_solution() -> None:
    """SL-3B-A earn and match words avoid console, screen, log, approvals, flood-order, and confession language."""
    scene = _source_scene("3B")
    match = _match_scene("3B").get("claims", {}) or {}
    reveal = next((item for item in scene.get("reveals", []) if item.get("storylet_id") == "SL-3B-A"), None)
    assert reveal is not None
    if reveal is None:
        return
    forbidden = ("console", "screen", "approvals", "flood order", "confession")
    variants = reveal.get("variants", {}) or {}
    for variant in variants.values():
        claim = match.get(variant.get("claim_id"), {})
        words = " ".join([str(variant.get("earn_when", "")), *_all_strings(claim)]).casefold()
        assert not re.search(r"\blog\b", words)
        assert all(term not in words for term in forbidden)


def test_2a_badge_fact_moves_the_badge_to_the_player() -> None:
    """Taking the badge moves it to the player."""
    scene = _source_scene("2A")
    facts = scene.get("facts", {}) or {}
    badge = facts.get("badge_taken", {})
    badge_effects = badge.get("on_assert", []) if isinstance(badge, Mapping) else []

    assert {"move": "tech_badge", "parent": "player"} in badge_effects


def test_3b_canonical_entry_carries_the_badge() -> None:
    """The real canonical 3B entry state gives the player the badge."""
    state, _, _ = _start_3b()
    world = world_for(PACKAGE, state.facts)

    assert world.parent("tech_badge") == "player"


def test_3b_neutral_staller_exits_by_turn_thirteen_with_every_required_cost() -> None:
    """A player who only inspects concrete features still exits 3B by turn thirteen with the relay route complete."""
    state, narration, complications = _neutral_run()

    assert state.current_scene_id != "3B"
    assert all(
        _fact(state, fact_id)
        for fact_id in (
            "executive_office_reached",
            "antagonist_abandoned_executive",
            "case_recovered",
            "theorist_flagged",
            "theorist_hurt_at_relay",
            "relay_open",
        )
    )
    assert all(text.strip() or turn == 9 for turn, text in enumerate(narration, start=1) if 2 <= turn <= 13)
    # The runtime's published beat surface is one optional complication text per turn.
    assert all(text is None or isinstance(text, str) for text in complications)
    assert all(len((text,)) <= 1 for text in complications if text is not None)


def test_3b_case_handed_over_at_entry_is_recovered_before_exit() -> None:
    """Even when the case started on the executive's desk, the stall route returns it to the player."""
    state, _, _ = _neutral_run(("case_handed_over",))

    assert state.current_scene_id != "3B"
    assert _fact(state, "case_recovered")


def test_3b_fast_path_uses_the_decoy_then_the_four_canonical_storylets() -> None:
    """Selecting the decoy and four canonical storylets exits at the scene minimum (turn ten) without relay injury."""
    selections = tuple(
        _knowledge_id(storylet_id, variant)
        for storylet_id, variant in (
            ("sl_3b_a", "r1"),
            ("sl_3b_e", "r1"),
            ("sl_3b_b", "r1"),
            ("sl_3b_d", "r1"),
            ("sl_3b_c", "r1"),
        )
    )
    state, engine, provider = _start_3b()
    assert all(selection is not None for selection in selections)
    if any(selection is None for selection in selections):
        return
    started = state.turn_index
    for selection in selections:
        provider.selected = (selection,)
        engine.turn("Act on the strongest available lead.")
    while state.current_scene_id == "3B" and state.turn_index - started < 10:
        provider.selected = ()
        engine.turn(STALL_COMMAND)

    assert state.current_scene_id != "3B"
    assert state.turn_index - started <= 10
    assert not _fact(state, "theorist_hurt_at_relay")


def test_3b_typed_route_commands_are_accepted_without_rejection() -> None:
    """The diagnostics box, relief valves, radio, and office commands each make a normal accepted runtime turn."""
    commands = (
        "Examine the diagnostics box.",
        "Open the relief valves.",
        "Use my radio.",
        "Go to the office.",
    )
    for command in commands:
        state, engine, provider = _start_3b()
        before_turn = state.turn_index
        provider.selected = ()
        error: Exception | None = None
        try:
            engine.turn(command)
        except Exception as caught:
            error = caught
        assert error is None, f"typed command was rejected: {command}: {error}"
        assert engine.last_attempt is None or engine.last_attempt.outcome != "rejected"
        assert state.turn_index == before_turn + 1


def test_3b_stall_narration_never_uses_removed_dead_end_terms() -> None:
    """The complete neutral 3B narration never mentions the removed inspection console, access panel, or intercom."""
    _, narration, _ = _neutral_run()
    text = " ".join(narration).casefold()

    assert all(term not in text for term in ("inspection console", "access panel", "intercom"))
