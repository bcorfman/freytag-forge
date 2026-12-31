"""Build world, catalog, fact, and delivery models from source documents."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from storygame.story_package.models import (
    Connection,
    DisclosureGuard,
    FactDefinition,
    FactDelivery,
    Group,
    Item,
    KindDeclaration,
    Location,
    Npc,
    Passage,
    PropDeclaration,
    StoryBreak,
    WorldEffect,
    WorldSource,
)

from .c_passages import operations, predicates


def _records(section: object) -> list[tuple[str, dict[str, Any]]]:
    """Return keyed records with their IDs injected in written order."""

    if not isinstance(section, Mapping):
        return []
    return [(identifier, {"id": identifier, **dict(record)}) for identifier, record in section.items()]


def _records_without_bio(section: object, fact_ids: set[str]) -> list[tuple[str, dict[str, Any]]]:
    """Return character records without the reader-only catalog bio."""

    records = _records(section)
    for _, record in records:
        record.pop("bio", None)
        record.pop("nickname", None)
        record.pop("initials", None)
        if record.get("named_by") not in fact_ids:
            record.pop("named_by", None)
            record.pop("unnamed_label", None)
    return records


def build_world(
    story: Mapping[str, Any], catalog: Mapping[str, Any], facts: Sequence[tuple[str, Mapping[str, Any]]]
) -> WorldSource:
    """Create the immutable world source, preserving catalog order."""

    fact_ids = {fact_id for fact_id, _ in facts}
    place_records = _records(catalog.get("places"))
    place_ids = {place_id for place_id, _ in place_records}
    for place_id, record in place_records:
        closes_when = record.get("closes_when")
        if closes_when is not None and closes_when not in fact_ids:
            raise ValueError(f"place '{place_id}' closes_when names unknown fact or scene entry '{closes_when}'")
        reached_through = record.get("reached_through")
        if reached_through is not None and reached_through not in place_ids:
            raise ValueError(f"place '{place_id}' reached_through names unknown place '{reached_through}'")
    for entity_kind, records in (
        ("character", _records(catalog.get("characters"))),
        ("group", _records(catalog.get("groups"))),
    ):
        for entity_id, record in records:
            blocks_passage_when = record.get("blocks_passage_when")
            if blocks_passage_when is not None and blocks_passage_when not in fact_ids:
                raise ValueError(
                    f"{entity_kind} '{entity_id}' blocks_passage_when names unknown fact or scene entry "
                    f"'{blocks_passage_when}'"
                )
    locations = tuple(Location.model_validate(record) for _, record in place_records)
    npcs = tuple(Npc.model_validate(record) for _, record in _records_without_bio(catalog.get("characters"), fact_ids))
    groups = tuple(Group.model_validate(record) for _, record in _records(catalog.get("groups")))
    item_records = _records(catalog.get("items"))
    for _, record in item_records:
        record.pop("noun", None)
        record.pop("plural", None)
    items = tuple(Item.model_validate(record) for _, record in item_records)
    kinds = tuple(KindDeclaration.model_validate(record) for _, record in _records(catalog.get("kinds")))
    props = tuple(PropDeclaration.model_validate(record) for _, record in _records(catalog.get("props")))
    ordered_fact_ids = tuple(fact_id for fact_id, _ in facts)
    effects = {
        fact_id: tuple(WorldEffect.model_validate(effect) for effect in declaration.get("on_assert", ()))
        for fact_id, declaration in facts
        if "on_assert" in declaration
    }
    guards = tuple(_guard(identifier, record) for identifier, record in _records(catalog.get("disclosure_guards")))
    story_breaks = tuple(StoryBreak.model_validate(record) for record in catalog.get("story_breaks", ()))
    passages = tuple(Passage.model_validate(record) for record in catalog.get("passages", ()))
    names = {identifier: record["name"] for identifier, record in _records(catalog.get("names"))}
    protected_entities = catalog.get("protected_entities", [])
    if not isinstance(protected_entities, list) or not all(isinstance(item, str) for item in protected_entities):
        raise ValueError("catalog protected_entities must be a list of strings")
    if len(set(protected_entities)) != len(protected_entities):
        raise ValueError("catalog protected_entities must not contain duplicate IDs")
    allowed_entities = {
        identifier for section in ("characters", "groups", "items") for identifier in (catalog.get(section, {}) or {})
    }
    unknown_entities = [identifier for identifier in protected_entities if identifier not in allowed_entities]
    if unknown_entities:
        raise ValueError(
            "catalog protected_entities names unknown or disallowed entity IDs: "
            + ", ".join(repr(identifier) for identifier in unknown_entities)
        )
    return WorldSource(
        story_id=story["story"],
        protagonist_id=story["protagonist"],
        locations=locations,
        npcs=npcs,
        groups=groups,
        items=items,
        kinds=kinds,
        props=props,
        facts=ordered_fact_ids,
        fact_effects=effects,
        names=names,
        protected_knowledge=tuple(catalog.get("protected_knowledge", ())),
        protected_entities=tuple(protected_entities),
        disclosure_guards=guards,
        story_breaks=story_breaks,
        passages=passages,
    )


def _guard(identifier: str, record: Mapping[str, Any]) -> DisclosureGuard:
    """Convert the source spelling of a disclosure guard."""

    data = {"id": identifier, **dict(record)}
    if "unlock_claim" in data:
        data["unlock_knowledge_id"] = data.pop("unlock_claim")
    return DisclosureGuard.model_validate(data)


def build_facts(
    scene_records: Sequence[tuple[str, Mapping[str, Any]]], catalog: Mapping[str, Any]
) -> tuple[tuple[str, Mapping[str, Any]], ...]:
    """Order declared facts by scene, with each generated entry fact first."""

    result: list[tuple[str, Mapping[str, Any]]] = []
    owned: set[str] = set()
    for scene_id, scene in scene_records:
        entry_id = f"scene_{scene_id.lower()}_entry_known"
        result.append((entry_id, {"purpose": f"The safe opening frame for scene {scene_id} has been established."}))
        for fact_id, declaration in (scene.get("facts", {}) or {}).items():
            if fact_id not in owned:
                result.append((fact_id, declaration))
                owned.add(fact_id)
    for fact_id, declaration in (catalog.get("unplaced_facts", {}) or {}).items():
        if fact_id not in owned:
            result.append((fact_id, declaration))
            owned.add(fact_id)
    return tuple(result)


def build_fact_models(facts: Sequence[tuple[str, Mapping[str, Any]]]) -> tuple[FactDefinition, ...]:
    """Create knowledge fact definitions from ordered source declarations."""

    return tuple(FactDefinition(id=fact_id, purpose=declaration["purpose"]) for fact_id, declaration in facts)


def build_deliveries(
    scene_records: Sequence[tuple[str, Mapping[str, Any]]],
    facts: Sequence[tuple[str, Mapping[str, Any]]],
) -> tuple[FactDelivery, ...]:
    """Create deliveries in scene and declaration order."""

    scene_by_fact = {
        fact_id: (scene_id, declaration)
        for scene_id, scene in scene_records
        for fact_id, declaration in scene.get("facts", {}).items()
    }
    deliveries: list[FactDelivery] = []
    for fact_id, declaration in facts:
        delivery = declaration.get("delivery")
        if not isinstance(delivery, Mapping):
            continue
        scene_id, _ = scene_by_fact.get(fact_id, (delivery.get("scene"), declaration))
        data = dict(delivery)
        data["fact_id"] = fact_id
        data["scene_id"] = data.pop("scene", None) or scene_id
        data["must_convey"] = ()
        data["costs"] = operations(delivery.get("costs"))
        data["skip_cue_when"] = predicates(delivery.get("skip_cue_when"))
        data["cue_requires"] = predicates(delivery.get("cue_requires"))
        deliveries.append(FactDelivery.model_validate(data))
    return tuple(deliveries)


def build_connections(catalog: Mapping[str, Any]) -> tuple[Connection, ...]:
    """Convert catalog connection records in mapping order."""

    result: list[Connection] = []
    for _identifier, record in _records(catalog.get("connections")):
        data = dict(record)
        data["from_place_id"] = data.pop("from")
        data["to_place_id"] = data.pop("to")
        data["via_id"] = data.pop("via", None)
        data["access_fact_id"] = data.pop("access_fact", None)
        data["arrival_text"] = data.pop("arrival")
        data["consequences"] = operations(data.get("consequences"))
        result.append(Connection(**data))
    return tuple(result)
