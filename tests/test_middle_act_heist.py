from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

import pytest

from storygame.fast_yaml import load as load_yaml
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]
STORY = ROOT / "data" / "stories" / "continuity-initiative"
PACKAGE = load_story_package(STORY)

REMOVED_IDS = {
    "copied_secret_system_files",
    "broadcast_uplink",
    "monitor_light",
    "player_file_read",
    "held_transfers_seen",
    "ticket_header_matched",
    "uplink_eye_seen",
    "committed_to_transmit",
    "committed_to_rescue",
    "evidence_not_transmitted",
    "evidence_ready_to_transmit",
    "SL-2B-F",
    "SL-2B-G",
    "SL-2C-H",
}

# SL-2A-B reads the physical gauge; no storylet in 2B or 2C is exempt.
CLASS_GUARD_EXEMPTIONS = {("2A", "SL-2A-B")}
CLASS_GUARD_WORDS = ("terminal", "console", "screen", "uplink", "queue", "upload", "monitor", "log")


def _scene(scene_id: str):
    return next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == scene_id)


def _source_scene(scene_id: str) -> dict[str, Any]:
    path = STORY / "source" / "scenes" / f"{scene_id}.yaml"
    return load_yaml(path.read_text(encoding="utf-8"), f"scenes/{scene_id}.yaml")


def _route(storylet_id: str):
    return next((route for route in PACKAGE.storylet_routes.storylets if route.id == storylet_id), None)


def _reveal(scene_id: str, storylet_id: str) -> dict[str, Any]:
    return next(
        (reveal for reveal in _source_scene(scene_id).get("reveals", []) if reveal.get("storylet_id") == storylet_id),
        {},
    )


def _asserted_facts(realization: Any) -> set[str]:
    return {
        operation.fact_id
        for operation in realization.operations
        if operation.op == "assert" and operation.value is True
    }


def _object_strings(value: Any, seen: set[int] | None = None) -> Iterator[str]:
    if isinstance(value, str):
        yield value
        return
    if seen is None:
        seen = set()
    if isinstance(value, (Mapping, list, tuple, set, frozenset)):
        marker = id(value)
        if marker in seen:
            return
        seen.add(marker)
        children = value.values() if isinstance(value, Mapping) else value
        for child in children:
            yield from _object_strings(child, seen)
        return
    if hasattr(value, "__dict__"):
        marker = id(value)
        if marker in seen:
            return
        seen.add(marker)
        for child in vars(value).values():
            yield from _object_strings(child, seen)


def test_heist_removed_ids_are_absent_from_the_compiled_package() -> None:
    """Retired file, uplink, monitor, and commitment IDs are absent everywhere in the compiled package."""
    compiled_ids = set(_object_strings(PACKAGE))

    assert not REMOVED_IDS & compiled_ids


def test_2b_audit_case_catalog_items_and_placements_exist() -> None:
    """2B contains the movable evidence case, fixed audit props, and the audit clerk in their intended places."""
    items = {item.id: item for item in PACKAGE.world.items}
    scene = _scene("2B").metadata
    fixed_items = {"audit_desk", "sweep_reader", "audit_photo", "case_plate", "audit_radio"}

    assert {"evidence_case", "binder_cart", *fixed_items} <= items.keys()
    assert items["evidence_case"].fixed is False
    assert not items["binder_cart"].fixed
    assert all(items[item_id].fixed is True for item_id in fixed_items)
    assert {"evidence_case", "binder_cart", *fixed_items} <= set(scene.item_ids)
    assert "audit_clerk" in scene.participant_ids
    assert "audit_clerk" in scene.character_placements
    assert scene.item_placements.get("evidence_case").parent == "audit_desk"


def test_2b_case_fact_moves_the_case_and_only_the_scrape_moves_the_plate() -> None:
    """2B declares case_taken as the custody move; only scraping the name moves anything, and only the plate."""
    facts = _source_scene("2B").get("facts", {})
    assert "case_taken" in facts
    case_moves = [operation for operation in facts["case_taken"].get("on_assert", []) if operation.get("move")]
    assert any(
        operation.get("move") == "evidence_case" and operation.get("parent") == "player" for operation in case_moves
    )
    note_moves = ["reply_note", "messenger_3a"]
    kept_moves = [operation["move"] for operation in facts["theorist_name_kept"].get("on_assert", [])]
    assert kept_moves == note_moves
    scrape_moves = [
        operation for operation in facts["theorist_name_erased"].get("on_assert", []) if operation.get("move")
    ]
    assert [operation["move"] for operation in scrape_moves] == ["case_plate", *note_moves]


def test_2b_case_storylet_has_three_routes_and_commits_case_taken() -> None:
    """The chained-case storylet offers radio, cart, and reader routes and every route takes the case."""
    route = _route("SL-2B-A")
    reveal = _reveal("2B", "SL-2B-A")
    variants = list(reveal.get("variants", {}).values())

    assert route is not None
    assert len(route.realizations) >= 3
    assert all("case_taken" in _asserted_facts(realization) for realization in route.realizations)
    assert len(variants) >= 3
    earn_when = [str(variant.get("earn_when", "")) for variant in variants[:3]]
    assert len(set(earn_when)) == 3
    assert all(word in text.casefold() for text, word in zip(earn_when, ("radio", "cart", "reader"), strict=True))


def test_2b_reader_case_route_requires_badge_taken() -> None:
    """The case route using the sweep reader is available only after the badge was taken."""
    reveal = _reveal("2B", "SL-2B-A")
    reader_variants = [
        variant
        for variant in reveal.get("variants", {}).values()
        if "reader" in str(variant.get("earn_when", "")).casefold()
    ]

    assert reader_variants
    assert any("badge_taken" in (variant.get("when") or {}) for variant in reader_variants)


def test_2b_badge_checks_storylet_requires_badge_not_a_file_read() -> None:
    """The badge-check storylet requires badge_taken and no longer requires reading a record or file."""
    route = _route("SL-2B-E")
    assert route is not None
    fact_ids = {condition.fact_id for condition in route.activation_conditions}
    assert "badge_taken" in fact_ids
    assert not any(
        fact_id == "case_taken" or any(word in fact_id for word in ("file", "record", "read")) for fact_id in fact_ids
    )


def test_2b_plate_storylet_keeps_or_erases_name_without_record_language() -> None:
    """The plate storylet keeps both name outcomes and describes plate and photo without record or terminal words."""
    reveal = _reveal("2B", "SL-2B-B")
    variants = list(reveal.get("variants", {}).values())
    by_fact = {fact_id: variant for variant in variants for fact_id in (variant.get("commits") or {})}

    assert {"theorist_name_kept", "theorist_name_erased"} <= by_fact.keys()
    for fact_id in ("theorist_name_kept", "theorist_name_erased"):
        text = str(by_fact[fact_id].get("text", "")).casefold()
        assert "plate" in text and "photo" in text
        assert "record" not in text and "terminal" not in text


def test_2b_note_storylet_uses_note_language_without_terminal_or_typing() -> None:
    """The friend-note storylet mentions a note and avoids terminal and typing language in its route text."""
    reveal = _reveal("2B", "SL-2B-C")
    variants = list(reveal.get("variants", {}).values())
    assert variants
    for variant in variants:
        text = str(variant.get("text", "")).casefold()
        earn_when = str(variant.get("earn_when", "")).casefold()
        assert "note" in text
        assert "terminal" not in text and "type" not in text
        assert "terminal" not in earn_when and "type" not in earn_when


def test_2b_sweep_recovery_commits_walk_and_opens_2c_entry() -> None:
    """The sweep recovery lets the player walk and that fact changes the 2C entry."""
    scene_2b = _source_scene("2B")
    facts = scene_2b.get("facts", {})
    recovery = next(
        (variant for variant in _reveal("2B", "SL-2B-D").get("variants", {}).values() if not variant.get("earn_when")),
    )

    assert "sweep_let_them_walk" in facts
    assert recovery
    assert recovery.get("commits", {}).get("sweep_let_them_walk") is True
    assert any(
        "sweep_let_them_walk" in (entry.get("when") or []) for entry in _source_scene("2C").get("entry_additions", [])
    )


def test_2b_loop_voice_beat_uses_case_taken_not_file_read() -> None:
    """The 2B loop-voice beat is gated by taking the case rather than reading a file."""
    beat = next(
        (beat for beat in _source_scene("2B").get("beats", []) if beat.get("id") == "loop_voice_signed_2b"),
        None,
    )

    assert beat is not None
    when = beat.get("when", {})
    assert when.get("case_taken") is True
    assert not any(fact_id in when for fact_id in REMOVED_IDS if fact_id not in {"SL-2B-F", "SL-2B-G", "SL-2C-H"})


def test_2c_cart_captives_storylet_drops_transfer_read_requirement() -> None:
    """The 2C cart-captives route no longer requires held transfers and does not earn through tags or reading."""
    route = _route("SL-2C-G")
    reveal = _reveal("2C", "SL-2C-G")
    assert route is not None
    assert "held_transfers_seen" not in {condition.fact_id for condition in route.activation_conditions}
    variants = list(reveal.get("variants", {}).values())
    assert variants
    for variant in variants:
        earn_when = str(variant.get("earn_when", "")).casefold()
        assert "tags" not in earn_when and "read" not in earn_when


def test_2b_decision_case_beat_names_all_three_case_routes() -> None:
    """The 2B turn-two decision beat names the clerk, radio, cart, and reader options verbatim."""
    beat = next((beat for beat in _source_scene("2B").get("beats", []) if beat.get("id") == "decision_case_2b"), None)

    assert beat is not None
    assert beat.get("at_turn") == 2
    say = beat.get("say", [])
    assert say and all(line.get("verbatim") is True for line in say)
    text = " ".join(str(line.get("text", "")) for line in say).casefold()
    assert all(word in text for word in ("clerk", "radio", "cart", "reader"))


def test_2c_case_facts_are_declared() -> None:
    """2C declares the three case outcomes, cart departure, decoy, route, and existing sealed-sector facts."""
    facts = set(_source_scene("2C").get("facts", {}))

    assert {
        "case_kept",
        "case_handed_over",
        "case_swapped",
        "carts_gone",
        "executive_expects_decoy",
        "route_plan_ready",
        "detention_sectors_sealed",
    } <= facts


def test_2c_case_choice_has_exactly_three_branches_and_shared_plan() -> None:
    """The 2C case choice has keep, hand-over, and swap branches, all reaching the combined plan."""
    variants = list(_reveal("2C", "SL-2C-D").get("variants", {}).values())
    branch_facts = [set(variant.get("commits", {})) for variant in variants]

    assert len(variants) == 3
    assert all({"route_plan_ready", "combined_broadcast_rescue_plan_known"} <= facts for facts in branch_facts)
    assert any({"case_kept", "detention_sectors_sealed", "carts_gone"} <= facts for facts in branch_facts)
    assert any("case_handed_over" in facts and "carts_gone" not in facts for facts in branch_facts)
    assert any(
        {"case_swapped", "executive_expects_decoy"} <= facts and "carts_gone" not in facts for facts in branch_facts
    )


def test_2c_combined_plan_bridge_requires_route_plan() -> None:
    """The combined-plan bridge requires route_plan_ready and no retired transmission fact."""
    bridge = next(
        (bridge for bridge in PACKAGE.storylet_routes.bridge_events if bridge.id == "bridge_2c_combined_plan"),
        None,
    )

    assert bridge is not None
    required = set(bridge.activation.all_facts_true)
    assert "route_plan_ready" in required
    assert "evidence_ready_to_transmit" not in required


def test_2c_hand_over_moves_case_to_executive_only() -> None:
    """Handing over the case moves evidence_case to the executive, while keeping and swapping do not move it."""
    facts = _source_scene("2C").get("facts", {})
    handed_over = facts.get("case_handed_over")
    assert handed_over is not None
    moves = [operation for operation in handed_over.get("on_assert", []) if operation.get("move")]
    assert any(
        operation.get("move") == "evidence_case" and operation.get("parent") == "executive" for operation in moves
    )
    assert not any(operation.get("move") for operation in facts.get("case_kept", {}).get("on_assert", []))
    swapped_moves = [
        operation for operation in facts.get("case_swapped", {}).get("on_assert", []) if operation.get("move")
    ]
    assert [(operation["move"], operation["parent"]) for operation in swapped_moves] == [
        ("decoy_case", "executive"),
        ("evidence_case", "player"),
    ]


def test_2c_decision_case_beat_names_hand_swap_refuse_and_latch() -> None:
    """The 2C turn-two-or-three decision beat names hand-over, swap or decoy, refuse or keep, and latch options."""
    beat = next(
        (
            beat
            for beat in _source_scene("2C").get("beats", [])
            if beat.get("id") == "decision_case_2c" and beat.get("at_turn") in {2, 3}
        ),
        None,
    )

    assert beat is not None
    say = beat.get("say", [])
    assert say and all(line.get("verbatim") is True for line in say)
    text = " ".join(str(line.get("text", "")) for line in say).casefold()
    assert "hand" in text
    assert "decoy" in text or "swap" in text
    assert "refuse" in text or "keep" in text
    assert "latch" in text


def test_2c_choice_text_and_entry_avoid_transmission_device_words() -> None:
    """The 2C entry and all case-choice variant text avoid uplink, transmit, and upload wording."""
    texts = [str(_source_scene("2C").get("entry", ""))]
    texts.extend(str(variant.get("text", "")) for variant in _reveal("2C", "SL-2C-D").get("variants", {}).values())
    combined = " ".join(texts)

    assert not re.search(r"\b(?:uplink|transmit|upload)\b", combined, re.IGNORECASE)


@pytest.mark.parametrize("scene_id", ("2A", "2B", "2C"))
def test_middle_act_storylets_avoid_screen_language(scene_id: str) -> None:
    """Middle-act storylet earn conditions and intents use physical actions instead of screen-device nouns."""
    violations: list[str] = []
    for reveal in _source_scene(scene_id).get("reveals", []):
        storylet_id = reveal.get("storylet_id")
        if (scene_id, storylet_id) in CLASS_GUARD_EXEMPTIONS:
            continue
        for variant_name, variant in reveal.get("variants", {}).items():
            for field in ("earn_when", "intent"):
                text = str(variant.get(field, ""))
                if any(re.search(rf"\b{re.escape(word)}\b", text, re.IGNORECASE) for word in CLASS_GUARD_WORDS):
                    violations.append(f"{storylet_id}/{variant_name}/{field}: {text}")

    assert not violations, "screen-language violations: " + "; ".join(violations)


def test_2a_alarm_storylet_asks_supervisor_about_alarm_without_log() -> None:
    """SL-2A-F asks the supervisor about the alarm and no longer calls it a log."""
    variants = list(_reveal("2A", "SL-2A-F").get("variants", {}).values())
    assert variants
    earn_when = " ".join(str(variant.get("earn_when", "")) for variant in variants).casefold()
    assert "supervisor" in earn_when and "alarm" in earn_when
    assert "log" not in earn_when
