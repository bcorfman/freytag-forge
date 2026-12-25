from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from storygame.fast_yaml import load as load_yaml
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]
STORY = ROOT / "data" / "stories" / "continuity-initiative"
PACKAGE = load_story_package(STORY)

CLASS_GUARD_WORDS = ("terminal", "console", "screen", "uplink", "queue", "upload", "monitor", "log")
# No unrelated 3A/3B class-guard violations are present in the current source.
CLASS_GUARD_EXEMPTIONS: set[tuple[str, str]] = set()


def _source_scene(scene_id: str) -> dict[str, Any]:
    path = STORY / "source" / "scenes" / f"{scene_id}.yaml"
    return load_yaml(path.read_text(encoding="utf-8"), f"scenes/{scene_id}.yaml")


def _reveal(scene_id: str, storylet_id: str) -> dict[str, Any] | None:
    return next(
        (reveal for reveal in _source_scene(scene_id).get("reveals", []) if reveal.get("storylet_id") == storylet_id),
        None,
    )


def _route(storylet_id: str):
    return next((route for route in PACKAGE.storylet_routes.storylets if route.id == storylet_id), None)


def _asserted_facts(realization: Any) -> set[str]:
    return {
        operation.fact_id
        for operation in realization.operations
        if operation.op == "assert" and operation.value is True
    }


def _say_text(beat: Mapping[str, Any]) -> str:
    return " ".join(
        str(line.get("text", "")) for line in beat.get("say", []) or [] if isinstance(line, Mapping)
    ).casefold()


def test_2c_carts_clock_waits_for_a_case_choice() -> None:
    """2C shows the carts rolling at turn 3 only while all three case choices remain false."""
    beat = next((beat for beat in _source_scene("2C").get("beats", []) if beat.get("id") == "carts_rolling_2c"), None)

    assert beat is not None
    if beat is None:
        return
    assert beat.get("at_turn") == 3
    say = beat.get("say", []) or []
    assert say
    assert any(line.get("verbatim") is True for line in say if isinstance(line, Mapping))
    text = _say_text(beat)
    assert "carts" in text and "latch" in text
    when = beat.get("when", {}) or {}
    assert all(when.get(fact_id) is False for fact_id in ("case_kept", "case_handed_over", "case_swapped"))
    assert beat.get("sets", {}).get("carts_rolling_seen") is True


def test_2c_cart_recovery_commits_carts_gone_in_source_and_routes() -> None:
    """Every SL-2C-E recovery variant records that the carts are gone in source and compiled routes."""
    reveal = _reveal("2C", "SL-2C-E")
    route = _route("SL-2C-E")

    assert reveal is not None
    assert route is not None
    if reveal is None or route is None:
        return
    variants = reveal.get("variants", {}) or {}
    assert variants
    assert all(variant.get("commits", {}).get("carts_gone") is True for variant in variants.values())
    assert route.realizations
    assert all("carts_gone" in _asserted_facts(realization) for realization in route.realizations)


def test_3a_entry_reads_the_carts_gone_fact() -> None:
    """3A has a carts entry addition gated exactly by carts_gone and mentioning the carts."""
    entry = next(
        (entry for entry in _source_scene("3A").get("entry_additions", []) if entry.get("when") == ["carts_gone"]),
        None,
    )

    assert entry is not None
    if entry is None:
        return
    assert "carts" in str(entry.get("text", "")).casefold()


def test_3a_sealed_sector_entry_no_longer_mentions_carts() -> None:
    """The detention_sectors_sealed entry addition leaves the carts wording to the carts_gone entry."""
    entry = next(
        (
            entry
            for entry in _source_scene("3A").get("entry_additions", [])
            if "detention_sectors_sealed" in (entry.get("when") or [])
        ),
        None,
    )

    assert entry is not None
    if entry is None:
        return
    assert "carts" not in str(entry.get("text", "")).casefold()


def test_3a_signal_incident_has_three_outcomes_and_a_recovery() -> None:
    """3A's signal incident connects SL-3A-C, its three outcomes, SL-3A-K, and the missed window beat."""
    incident = next(
        (incident for incident in _source_scene("3A").get("incidents", []) if incident.get("id") == "i_3a_signal"),
        None,
    )

    assert incident is not None
    if incident is None:
        return
    assert incident.get("reveal") == "sl_3a_c"
    assert incident.get("outcomes") == ["r1", "r2", "r3"]
    assert incident.get("recovery") == "sl_3a_k"
    assert incident.get("missed_window") == "signal_window_3a"
    assert incident.get("observed_by") == [
        "k_sl_3a_c_r1",
        "k_sl_3a_c_r2",
        "k_sl_3a_c_r3",
        "k_signal_recovery_ready",
        "k_sl_3a_k_route_effects",
    ]


def test_3a_signal_window_sets_the_missed_signal_fact_after_sl_3a_c() -> None:
    """The 3A signal-window beat makes Josephine's last call without giving the signal."""
    scene = _source_scene("3A")
    beat = next((beat for beat in scene.get("beats", []) if beat.get("id") == "signal_window_3a"), None)
    reveal = _reveal("3A", "SL-3A-C")

    assert beat is not None
    assert reveal is not None
    if beat is None or reveal is None:
        return
    latest_turn = reveal.get("guidance", {}).get("window", {}).get("latest_turn")
    assert latest_turn is not None
    assert latest_turn == 11
    assert beat.get("at_turn") == 9
    say = beat.get("say", []) or []
    assert say
    assert any(line.get("verbatim") is True for line in say if isinstance(line, Mapping))
    text = _say_text(beat)
    assert "josephine" in text or "$friend" in text
    assert "radio" in text or "key" in text
    assert "signal" not in text
    assert beat.get("sets", {}).get("signal_window_missed") is True


def test_3a_signal_recovery_is_the_one_josephine_two_block_cost() -> None:
    """SL-3A-K is textless; its recovery beat has Josephine give the signal and leave two blocks sealed."""
    reveal = _reveal("3A", "SL-3A-K")
    route = _route("SL-3A-K")

    assert reveal is not None
    assert route is not None
    if reveal is None or route is None:
        return
    assert (reveal.get("guidance", {}).get("available_while") or {}) == {"signal_window_missed": True}
    variants = reveal.get("variants", {}) or {}
    assert set(variants) == {"r1"}
    variant = variants.get("r1")
    assert variant is not None
    if variant is None:
        return
    assert (variant.get("when") or {}) == {"signal_window_missed": True}
    assert variant.get("commits", {}).get("detention_uprising_started") is True
    assert variant.get("commits", {}).get("blocks_sealed_late") is True
    assert "text" not in variant
    assert "earn_when" not in variant
    assert variant.get("claim_id") == "k_signal_recovery_ready"
    recovery = next(beat for beat in _source_scene("3A").get("beats", []) if beat.get("id") == "signal_recovery_3a")
    text = _say_text(recovery)
    assert "josephine" in text or "$friend" in text
    assert "keys the signal herself" in text
    assert "two blocks" in text and "shut" in text
    assert recovery.get("delivers") == ["k_signal_recovery_ready", "k_sl_3a_k_route_effects"]
    assert route.activation_conditions
    assert {condition.fact_id for condition in route.activation_conditions} == {"signal_window_missed"}
    assert all(
        {"detention_uprising_started", "blocks_sealed_late"} <= _asserted_facts(realization)
        for realization in route.realizations
    )


def test_3a_signal_storylet_earn_when_describes_a_radio_signal() -> None:
    """SL-3A-C-R1 earns from a signal on the radio rather than generic player leadership."""
    reveal = _reveal("3A", "SL-3A-C")

    assert reveal is not None
    if reveal is None:
        return
    variant = (reveal.get("variants", {}) or {}).get("r1")
    assert variant is not None
    if variant is None:
        return
    earn_when = str(variant.get("earn_when", "")).casefold()
    assert "players may lead" not in earn_when
    assert "signal" in earn_when and "radio" in earn_when


def test_late_signal_cost_is_read_in_3b_entry() -> None:
    """3B adds an entry line when blocks_sealed_late is true."""
    entry = next(
        (
            entry
            for entry in _source_scene("3B").get("entry_additions", [])
            if "blocks_sealed_late" in (entry.get("when") or [])
        ),
        None,
    )

    assert entry is not None


def test_late_signal_cost_is_read_in_3c_ending() -> None:
    """The 3C ending adds a line when blocks_sealed_late is true."""
    entry = next(
        (
            entry
            for entry in (_source_scene("3C").get("ending", {}) or {}).get("additions", [])
            if "blocks_sealed_late" in (entry.get("when") or [])
        ),
        None,
    )

    assert entry is not None


def test_3a_exit_and_recovery_keep_the_assault_path_reachable() -> None:
    """The 3A to 3B exit remains present and the signal recovery asserts the uprising fact it needs."""
    transition = next((transition for transition in PACKAGE.pacing.transitions if transition.id == "t_3a_3b"), None)
    route = _route("SL-3A-K")

    assert transition is not None
    assert route is not None
    if transition is None or route is None:
        return
    assert transition.target_scene_id == "3B"
    assert any("detention_uprising_started" in _asserted_facts(realization) for realization in route.realizations)


def test_3b_relay_cost_and_opening_are_verbatim_theorist_costs() -> None:
    """3B opens the relay after power failure and records the injury as a text-less cost."""
    beats = _source_scene("3B").get("beats", [])
    relay_power = next((beat for beat in beats if beat.get("id") == "relay_power_3b"), None)
    relay_cost = next((beat for beat in beats if beat.get("id") == "relay_cost_3b"), None)
    theorist_goes = next((beat for beat in beats if beat.get("id") == "theorist_goes_3b"), None)

    assert relay_power is not None
    assert relay_cost is not None
    assert theorist_goes is not None
    if relay_power is None or relay_cost is None or theorist_goes is None:
        return
    assert theorist_goes.get("at_turn", -1) > relay_power.get("at_turn", -1)
    say = theorist_goes.get("say", []) or []
    assert say
    assert all(isinstance(line, Mapping) and line.get("verbatim") is True for line in say)
    text = _say_text(theorist_goes)
    assert "theorist" in text and "relay chamber" in text
    assert (relay_cost.get("when") or {}).get("relay_open") is False
    assert relay_cost.get("sets", {}).get("theorist_hurt_at_relay") is True
    assert relay_cost.get("say", []) == []


def test_3b_relay_cost_does_not_take_the_confession_with_it() -> None:
    """The relay injury does not assert or unset confession availability, while SL-3B-C still does assert it."""
    hurt_writers: list[tuple[str, Mapping[str, Any]]] = []
    scene = _source_scene("3B")
    for reveal in scene.get("reveals", []):
        for variant_name, variant in (reveal.get("variants", {}) or {}).items():
            commits = variant.get("commits", {}) or {}
            if commits.get("theorist_hurt_at_relay") is True:
                hurt_writers.append((f"{reveal.get('storylet_id')}/{variant_name}", commits))
    for beat in scene.get("beats", []):
        sets = beat.get("sets", {}) or {}
        if sets.get("theorist_hurt_at_relay") is True:
            hurt_writers.append((str(beat.get("id")), sets))

    assert hurt_writers
    assert all("theorist_confession_available" not in operations for _, operations in hurt_writers)
    confession = _reveal("3B", "SL-3B-C")
    assert confession is not None
    if confession is None:
        return
    variants = confession.get("variants", {}) or {}
    assert variants
    assert all(variant.get("commits", {}).get("theorist_confession_available") is True for variant in variants.values())


def test_3c_ending_shows_the_relay_injury_cost() -> None:
    """The 3C ending has a relay mention gated by theorist_hurt_at_relay."""
    entry = next(
        (
            entry
            for entry in (_source_scene("3C").get("ending", {}) or {}).get("additions", [])
            if "theorist_hurt_at_relay" in (entry.get("when") or [])
        ),
        None,
    )

    assert entry is not None
    if entry is None:
        return
    assert "relay" in str(entry.get("text", "")).casefold()


def test_3b_entry_shows_the_plate_cost() -> None:
    """3B entry text makes the kept theorist name visible through the plate."""
    entry = next(
        (
            entry
            for entry in _source_scene("3B").get("entry_additions", [])
            if "theorist_name_kept" in (entry.get("when") or [])
        ),
        None,
    )

    assert entry is not None
    if entry is None:
        return
    assert "plate" in str(entry.get("text", "")).casefold()


def test_3b_entry_shows_the_knockout_badge_and_josephine() -> None:
    """3B entry text makes the knocked-out technician's badge and Josephine visible."""
    entry = next(
        (
            entry
            for entry in _source_scene("3B").get("entry_additions", [])
            if "tech_knocked_out" in (entry.get("when") or [])
        ),
        None,
    )

    assert entry is not None
    if entry is None:
        return
    text = str(entry.get("text", "")).casefold()
    assert "badge" in text
    assert "josephine" in text or "$friend" in text


CLASS_GUARD_CASES = tuple(
    (scene_id, reveal.get("storylet_id"))
    for scene_id in ("3A", "3B")
    for reveal in _source_scene(scene_id).get("reveals", [])
    if reveal.get("storylet_id")
)


@pytest.mark.parametrize(
    ("scene_id", "storylet_id"),
    CLASS_GUARD_CASES,
    ids=[f"{scene_id}-{storylet_id}" for scene_id, storylet_id in CLASS_GUARD_CASES],
)
def test_3a_and_3b_storylet_class_guards(scene_id: str, storylet_id: str) -> None:
    """3A and 3B storylet conditions avoid screen-device words as whole words."""
    if (scene_id, storylet_id) in CLASS_GUARD_EXEMPTIONS:
        return
    reveal = _reveal(scene_id, storylet_id)

    assert reveal is not None
    if reveal is None:
        return
    violations: list[str] = []
    for variant_name, variant in (reveal.get("variants", {}) or {}).items():
        for field in ("earn_when", "intent"):
            text = str(variant.get(field, ""))
            if any(re.search(rf"\b{re.escape(word)}\b", text, re.IGNORECASE) for word in CLASS_GUARD_WORDS):
                violations.append(f"{storylet_id}/{variant_name}/{field}: {text}")

    assert not violations, "device-word violations: " + "; ".join(violations)


@pytest.mark.parametrize(
    ("scene_id", "fact_id"),
    (
        ("2C", "carts_rolling_seen"),
        ("3A", "signal_window_missed"),
        ("3A", "blocks_sealed_late"),
        ("3B", "theorist_hurt_at_relay"),
    ),
)
def test_new_middle_act_cost_facts_are_declared(scene_id: str, fact_id: str) -> None:
    """Every new visible middle-act cost fact is declared in its owning scene."""
    facts = _source_scene(scene_id).get("facts", {}) or {}

    assert fact_id in facts
