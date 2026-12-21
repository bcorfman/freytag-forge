from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

from storygame.fast_yaml import load as load_yaml
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]
STORY = ROOT / "data" / "stories" / "continuity-initiative"
PACKAGE = load_story_package(STORY)


def _scene(scene_id: str):
    return next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == scene_id)


def _source_scene(scene_id: str) -> dict[str, Any]:
    path = STORY / "source" / "scenes" / f"{scene_id}.yaml"
    return load_yaml(path.read_text(encoding="utf-8"), f"scenes/{scene_id}.yaml")


def _routes() -> dict[str, Any]:
    return {route.id: route for route in PACKAGE.storylet_routes.storylets}


def _asserted_facts(realization: Any) -> set[str]:
    return {
        operation.fact_id
        for operation in realization.operations
        if operation.op == "assert" and operation.value is True
    }


def _strings(value: Any) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for child in value.values():
            yield from _strings(child)
    elif isinstance(value, list):
        for child in value:
            yield from _strings(child)


def _storylet_knowledge(storylet_id: str) -> list[Any]:
    return [
        entry
        for entry in PACKAGE.knowledge.knowledge
        if entry.source.storylet_id == storylet_id and "2A" in entry.available_in_scenes
    ]


def _knowledge_texts(entries: list[Any]) -> list[str]:
    texts: list[str] = []
    for entry in entries:
        texts.extend(
            text
            for text in (
                entry.statement,
                entry.delivery_text,
                *(variant.text for variant in entry.delivery_variants),
            )
            if text
        )
    return texts


def test_u4_removes_inspector_badges_from_catalog_scene_and_entry() -> None:
    """The retired inspector badges are absent from the catalog, 2A items, and entry text."""
    item_ids = {item.id for item in PACKAGE.world.items}
    scene = _scene("2A")
    entry = scene.metadata.entry_text.casefold()

    assert "inspector_badges" not in item_ids
    assert "inspector_badges" not in scene.metadata.item_ids
    assert "inspector badges" not in entry
    assert "forged" not in entry


def test_u4_entry_keeps_the_work_order_without_old_badge_wording() -> None:
    """The 2A entry still names the work order while dropping forged-credential wording."""
    entry = _scene("2A").metadata.entry_text.casefold()

    assert "work order" in entry
    assert "inspector badges" not in entry
    assert "forged" not in entry


def test_u4_pump_tech_has_only_conscious_and_unconscious_states() -> None:
    """The pump tech can be conscious or unconscious and is never unavailable."""
    pump_tech = next((npc for npc in PACKAGE.world.npcs if npc.id == "pump_tech"), None)

    assert pump_tech is not None
    assert len(pump_tech.axes) == 1
    assert set(pump_tech.axes[0]) == {"conscious", "unconscious"}
    assert pump_tech.unavailable is None


def test_u4_side_gate_catalog_items_and_placements_exist() -> None:
    """2A contains the pump tech, his badge, and all four fixed side-gate things in the right places."""
    items = {item.id: item for item in PACKAGE.world.items}
    scene = _scene("2A").metadata
    required_items = {"tech_badge", "pump_truck", "pump_shed", "side_gate", "side_gate_reader"}

    assert required_items <= items.keys()
    assert all(items[item_id].fixed is True for item_id in required_items - {"tech_badge"})
    assert required_items <= set(scene.item_ids)
    assert "pump_tech" in scene.character_placements
    tech_badge = scene.item_placements.get("tech_badge")
    assert getattr(tech_badge, "parent", None) == "pump_tech"


def test_u4_side_gate_names_avoid_existing_alias_collisions() -> None:
    """The new side-gate things do not claim the existing van, reader, or gate aliases."""
    items = {item.id: item for item in PACKAGE.world.items}

    assert {"pump_truck", "side_gate", "side_gate_reader"} <= items.keys()
    assert "van" not in {alias.casefold() for alias in items["pump_truck"].scoped_aliases}
    assert "gate" not in {alias.casefold() for alias in items["side_gate"].scoped_aliases}
    assert "reader" not in {alias.casefold() for alias in items["side_gate_reader"].scoped_aliases}


def test_u4_2a_declares_the_badge_route_facts() -> None:
    """Scene 2A declares the talk-in, badge, knockout, hiding, and open-tech facts."""
    facts = set(_source_scene("2A").get("facts", {}))

    assert {
        "gate_talked_in",
        "badge_taken",
        "tech_knocked_out",
        "tech_hidden",
        "tech_left_in_open",
    } <= facts


def test_u4_badge_storylet_has_three_routes_and_badge_claims() -> None:
    """SL-2A-I has three or more badge-taking variants, including knockout and non-knockout routes."""
    route = _routes().get("SL-2A-I")

    assert route is not None
    assert len(route.realizations) >= 3
    facts_by_variant = [_asserted_facts(realization) for realization in route.realizations]
    assert all("badge_taken" in facts for facts in facts_by_variant)
    assert any("tech_knocked_out" in facts for facts in facts_by_variant)
    assert any(not {"tech_knocked_out", "tech_hidden"} & facts for facts in facts_by_variant)


def test_u4_badge_paths_distinguish_hidden_and_left_in_open_tech() -> None:
    """Across 2A storylet variants, one badge path hides the tech and another leaves him in the open."""
    facts_by_variant = [
        _asserted_facts(realization)
        for route in PACKAGE.storylet_routes.storylets
        if route.scene_id == "2A"
        for realization in route.realizations
    ]

    assert any("tech_hidden" in facts for facts in facts_by_variant)
    assert any("tech_left_in_open" in facts for facts in facts_by_variant)


def test_u4_talk_and_badge_routes_reach_the_2b_exit() -> None:
    """The badge bridge grants restricted access, and the supervisor talk-in variant grants its route fact."""
    bridge_grants_access = any(
        "badge_taken" in bridge.activation.all_facts_true
        and any(
            operation.fact_id == "restricted_corridor_access" and operation.value is True
            for operation in bridge.operations
        )
        for bridge in PACKAGE.storylet_routes.bridge_events
        if bridge.scene_id == "2A"
    )
    supervisor = _routes().get("SL-2A-C")

    assert bridge_grants_access
    assert supervisor is not None
    assert any("gate_talked_in" in _asserted_facts(realization) for realization in supervisor.realizations)
    transition = next(item for item in PACKAGE.pacing.transitions if item.id == "t_2a_2b")
    assert "restricted_corridor_access" in {
        trigger.fact_id for trigger in transition.triggers if trigger.equals is True
    }


def test_u4_real_leak_incident_observes_every_badge_storylet_claim() -> None:
    """The real-leak incident observes every SL-2A-I claim so badge-takers bypass missed-window recovery."""
    incident = next(
        (item for item in _source_scene("2A").get("incidents", []) if item.get("id") == "i_2a_real_leak"),
        None,
    )
    claims = {
        entry.id
        for entry in PACKAGE.knowledge.knowledge
        if entry.source.storylet_id == "SL-2A-I" and "2A" in entry.available_in_scenes
    }

    assert incident is not None
    assert claims
    assert claims <= set(incident.get("observed_by", []))


def test_u4_badge_reader_storylet_drops_forged_badge_language() -> None:
    """SL-2A-E talks about the reader without retaining forged-badge or badges-were wording."""
    storylet = next(
        (item for item in _source_scene("2A").get("reveals", []) if item.get("storylet_id") == "SL-2A-E"),
        None,
    )

    assert storylet is not None
    text = " ".join(_strings(storylet)).casefold()
    assert "forged" not in text
    assert "badges were" not in text
    assert "reader" in text or "readers" in text


def test_u4_2b_drops_the_two_forged_badges_line() -> None:
    """The compiled 2B outline and its storylet text no longer say two badges were forged."""
    scene = _scene("2B")
    text = " ".join(
        [
            scene.prose,
            *(beat.prose for beat in scene.beats.values()),
            *_knowledge_texts(
                [
                    entry
                    for entry in PACKAGE.knowledge.knowledge
                    if "2B" in entry.available_in_scenes and entry.source.storylet_id is not None
                ]
            ),
        ]
    ).casefold()

    assert "two badges were forged" not in text


def test_u4_knockout_variants_show_the_theorists_hurt_reaction() -> None:
    """A 2A variant that knocks out the tech includes the theorist's hurt or shaken reaction."""
    entries = [
        entry
        for entry in _storylet_knowledge("SL-2A-I")
        if any(operation.fact_id == "tech_knocked_out" and operation.value is True for operation in entry.establishes)
    ]
    texts = _knowledge_texts(entries)

    assert entries
    assert any(word in text.casefold() for text in texts for word in ("hurt", "shaken", "didn't come here to hurt"))


def test_u4_2a_wants_include_the_pump_tech() -> None:
    """The 2A wants block gives the pump tech a scene-specific want."""
    assert "pump_tech" in _scene("2A").metadata.wants
