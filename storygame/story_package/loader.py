"""Strict loaders and cross-reference validation for Markdown story packages."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable, Mapping
from copy import deepcopy
from functools import cache
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError
from worldkeeper import BASE_KINDS, MemoryBackend, SchemaError, World, WorldSchema

from storygame import fast_yaml
from storygame.story_package.models import (
    Character,
    Connection,
    Entity,
    FactDelivery,
    Incident,
    ItemPlacement,
    KnowledgeCatalog,
    KnowledgeIndexes,
    PacingSource,
    RouteOperation,
    Scene,
    SceneBeat,
    SceneMetadata,
    Storylet,
    StoryletRoutesSource,
    StoryPackage,
    WorldSource,
    entity_surface_forms,
    normalize_term,
    term_lookup_forms,
)
from storygame.story_package.obligations import required_storylet_ids
from storygame.story_package.scene_fields import PER_CHARACTER_FIELDS
from storygame.story_package.world_schema import world_source_schema_data


class StoryPackageError(ValueError):
    """A source package is malformed or internally inconsistent."""


_SCENE = re.compile(r"^## Scene ([1-9][A-Z]) .*$", re.MULTILINE)
_GENRE = re.compile(r"^\*\*Genre:\*\*\s*(?P<genre>.+?)\s*$", re.MULTILINE)
_PRINCIPAL_CHARACTERS = re.compile(
    r"^## Principal Characters\s*$(?P<body>.*?)(?=^#{1,2} (?!# )|\Z)", re.MULTILINE | re.DOTALL
)
_CHARACTER = re.compile(r"^### (?P<name>.+?)\s*$\s*\n(?P<bio>[^\n]+)", re.MULTILINE)
_SCENE_BEAT = re.compile(r"^### (?P<heading>Scene (?P<id>[1-9][A-Z]\.[1-9])\s+[—-]\s+(?P<title>.+))$", re.MULTILINE)
_DETAILS = re.compile(r"^\*\*Details:\*\*\s*(?P<items>.+?)\s*$", re.MULTILINE)
_STORYLET = re.compile(r"^### (SL-([1-9][A-Z])-[A-Z]) — (.+)$", re.MULTILINE)
_SECTION = re.compile(r"^\*\*([^*]+)\*\*\s*(.*?)(?=^\*\*|^---\s*$|\Z)", re.MULTILINE | re.DOTALL)
_REQUIRED_STORYLET_SECTIONS = {
    "Source beats:",
    "Allowed scene:",
    "Available when",
    "Participants / items",
    "Dramatic purpose",
    "Possible realizations",
    "Effects",
    "Completion",
    "Abort",
    "Protected boundary",
    "Pacing window",
}

_STORY_PACKAGE_CACHE: dict[tuple[Path, str], StoryPackage] = {}
_OWNERSHIP_SCENE_ID = re.compile(r"^[1-9][A-Z]$")


@cache
def _parse_yaml(text: str) -> object:
    return fast_yaml.load(text)


def _yaml(path: Path) -> dict[str, Any]:
    try:
        value = deepcopy(_parse_yaml(path.read_text(encoding="utf-8")))
    except (OSError, yaml.YAMLError) as exc:
        raise StoryPackageError(f"cannot read YAML '{path}': {exc}") from exc
    if not isinstance(value, dict):
        raise StoryPackageError(f"YAML '{path}' must be a mapping")
    return value


def _validate_scene_placements(world_source: WorldSource, scenes: tuple[Scene, ...], schema: WorldSchema) -> None:
    entity_ids = {
        entity.id
        for group in (world_source.locations, world_source.npcs, world_source.groups, world_source.items)
        for entity in group
    }
    npc_ids = {npc.id for npc in world_source.npcs}
    group_ids = {group.id for group in world_source.groups}
    for item in world_source.items:
        if not schema.kind_is(item.kind, "thing"):
            raise StoryPackageError(f"item '{item.id}' kind '{item.kind}' does not descend from thing")
    for scene in scenes:
        backend = MemoryBackend()
        world = World(schema, backend)
        world.seed()
        invalid_companions = set(scene.metadata.companions) - set(scene.metadata.participant_ids)
        if invalid_companions:
            raise StoryPackageError(
                f"scene {scene.metadata.scene_id} companions must be listed in participant_ids: "
                f"{sorted(invalid_companions)}"
            )
        for companion_id in scene.metadata.companions:
            if companion_id not in npc_ids:
                raise StoryPackageError(f"scene {scene.metadata.scene_id} companion '{companion_id}' must name an NPC")
            if companion_id == world_source.protagonist_id:
                raise StoryPackageError(f"scene {scene.metadata.scene_id} protagonist cannot be a companion")
        invalid_character_placements = set(scene.metadata.character_placements) - (
            set(scene.metadata.participant_ids) | group_ids
        )
        if invalid_character_placements:
            raise StoryPackageError(
                f"scene {scene.metadata.scene_id} character_placements must name participants: "
                f"{sorted(invalid_character_placements)}"
            )
        for character_id, placement in scene.metadata.character_placements.items():
            if character_id in group_ids:
                if placement.parent not in entity_ids:
                    raise StoryPackageError(
                        f"scene {scene.metadata.scene_id} placement for group '{character_id}' has unknown parent "
                        f"'{placement.parent}'"
                    )
                result = world.place(character_id, placement.parent, text=placement.text)
                if not result.ok:
                    raise StoryPackageError(
                        f"scene {scene.metadata.scene_id} placement for group '{character_id}' was refused: "
                        f"{result.reason}"
                    )
                continue
            if character_id not in npc_ids:
                raise StoryPackageError(
                    f"scene {scene.metadata.scene_id} character placement '{character_id}' must name an NPC"
                )
            if placement.parent not in entity_ids:
                raise StoryPackageError(
                    f"scene {scene.metadata.scene_id} placement for '{character_id}' has unknown parent "
                    f"'{placement.parent}'"
                )
            result = world.place(character_id, placement.parent, text=placement.text)
            if not result.ok:
                raise StoryPackageError(
                    f"scene {scene.metadata.scene_id} placement for '{character_id}' was refused: {result.reason}"
                )
        for item_id, placement in scene.metadata.item_placements.items():
            if not isinstance(placement, ItemPlacement) or placement.parent is None:
                continue
            if placement.parent not in entity_ids:
                raise StoryPackageError(
                    f"scene {scene.metadata.scene_id} placement for '{item_id}' has unknown parent '{placement.parent}'"
                )
            item = next((item for item in world_source.items if item.id == item_id), None)
            if item is None:
                raise StoryPackageError(
                    f"scene {scene.metadata.scene_id} placement references unknown item '{item_id}'"
                )
            if item.hidden and placement.text is not None:
                raise StoryPackageError(f"hidden item '{item_id}' cannot have placement text")
            result = world.place(
                item_id,
                placement.parent,
                text=placement.text,
                under=placement.under,
                part_of=placement.part_of,
            )
            if not result.ok:
                raise StoryPackageError(
                    f"scene {scene.metadata.scene_id} placement for '{item_id}' was refused: {result.reason}"
                )


def _validate_incidental_declarations(world_source: WorldSource, scenes: tuple[Scene, ...]) -> None:
    props = world_source.props
    prop_ids = [prop.id for prop in props]
    if len(prop_ids) != len(set(prop_ids)):
        duplicate = next(prop_id for prop_id in prop_ids if prop_ids.count(prop_id) > 1)
        raise StoryPackageError(f"duplicate prop '{duplicate}'")
    locations = {location.id for location in world_source.locations}
    entity_ids = {entity.id for group in (world_source.locations, world_source.items) for entity in group}
    authored_forms = {
        form
        for entity in (*world_source.locations, *world_source.npcs, *world_source.groups, *world_source.items)
        for value in (entity.name, *entity.aliases)
        for form in term_lookup_forms(value)
    }
    for prop in props:
        unknown_parents = set(prop.parents) - entity_ids
        if unknown_parents:
            raise StoryPackageError(f"prop '{prop.id}' has unknown parent '{next(iter(unknown_parents))}'")
        if set(term_lookup_forms(prop.name)) & authored_forms:
            raise StoryPackageError(f"prop name '{prop.name}' clashes with an authored name")
    location_by_id = {location.id: location for location in world_source.locations}
    descendants = {location_id: {location_id} for location_id in locations}
    for location in world_source.locations:
        current = location.parent
        while current is not None:
            descendants.setdefault(current, set()).add(location.id)
            current = location_by_id[current].parent if current in location_by_id else None
    prop_by_id = {prop.id: prop for prop in props}
    for scene in scenes:
        unknown = set(scene.metadata.prop_pool) - prop_by_id.keys()
        if unknown:
            raise StoryPackageError(f"scene {scene.metadata.scene_id} has unknown prop '{next(iter(unknown))}'")
        available_parents = set(scene.metadata.item_ids) | descendants.get(scene.metadata.location_id, set())
        for prop_id in scene.metadata.prop_pool:
            if not set(prop_by_id[prop_id].parents) & available_parents:
                raise StoryPackageError(f"prop '{prop_id}' is not available in scene {scene.metadata.scene_id}")


def _parse_scenes(text: str) -> tuple[Scene, ...]:
    matches = list(_SCENE.finditer(text))
    if not matches:
        raise StoryPackageError("plot.md contains no playable scene headings")
    scenes = []
    for index, match in enumerate(matches):
        body = text[match.end() : matches[index + 1].start() if index + 1 < len(matches) else len(text)].lstrip()
        frontmatter = re.match(r"---\n(.*?)\n---\n", body, re.DOTALL)
        if not frontmatter:
            raise StoryPackageError(f"scene {match.group(1)} lacks YAML frontmatter")
        metadata = _parse_scene_metadata(match.group(1), frontmatter.group(1))
        if metadata.scene_id != match.group(1):
            raise StoryPackageError(f"heading and frontmatter disagree for scene {match.group(1)}")
        if set(metadata.bridge_text) != set(metadata.transition_ids):
            raise StoryPackageError(f"scene {match.group(1)} bridge_text keys must match transition_ids exactly")
        prose = body[frontmatter.end() :].strip()
        scenes.append(
            Scene(
                metadata=metadata,
                prose=prose,
                beats=_parse_scene_beats(metadata.scene_id, prose),
                opening_beat=_parse_opening_beat(metadata.scene_id, prose),
            )
        )
    return tuple(scenes)


def _parse_scene_metadata(scene_id: str, source: str) -> SceneMetadata:
    try:
        return SceneMetadata.model_validate(fast_yaml.load(source))
    except (ValidationError, yaml.YAMLError) as exc:
        raise StoryPackageError(f"invalid frontmatter for scene {scene_id}: {exc}") from exc


def _beat_anchor(heading: str) -> str:
    """Convert an authored beat heading to the exact anchor used by source links."""

    filtered = (character for character in heading.lower() if character.isalnum() or character in " -")
    return "".join("-" if character == " " else character for character in filtered)


def _beat_content(scene_id: str, beat_id: str, body: str) -> tuple[str, tuple[str, ...]]:
    details_match = _DETAILS.search(body)
    if details_match is None:
        raise StoryPackageError(f"scene {scene_id} beat {beat_id} lacks a Details line")
    details = tuple(item.strip() for item in details_match.group("items").split(";") if item.strip())
    if len(details) < 3 or len(details) > 7:
        raise StoryPackageError(f"scene {scene_id} beat {beat_id} Details line must contain 3 to 7 items")
    prose = _DETAILS.sub("", body, count=1).strip()
    return prose, details


def _parse_scene_beats(scene_id: str, prose: str) -> dict[str, SceneBeat]:
    matches = [match for match in _SCENE_BEAT.finditer(prose) if match.group("id").startswith(f"{scene_id}.")]
    beats: dict[str, SceneBeat] = {}
    for match in matches:
        end = next((other.start() for other in matches if other.start() > match.start()), len(prose))
        beat_id = match.group("id")
        beat_prose, details = _beat_content(scene_id, beat_id, prose[match.end() : end].strip())
        if not beat_prose:
            raise StoryPackageError(f"scene {scene_id} beat {beat_id} has no prose")
        anchor = _beat_anchor(match.group("heading"))
        if anchor in beats:
            raise StoryPackageError(f"scene {scene_id} has duplicate beat anchor '{anchor}'")
        beats[anchor] = SceneBeat(
            id=beat_id,
            anchor=anchor,
            title=match.group("title").strip(),
            prose=beat_prose,
            details=details,
        )
    if not beats:
        raise StoryPackageError(f"scene {scene_id} contains no beat headings")
    return beats


def _parse_opening_beat(scene_id: str, prose: str) -> SceneBeat:
    """Isolate the scene's first authored beat so an opening embellishes canon instead of inventing it."""

    matches = list(_SCENE_BEAT.finditer(prose))
    first = next((match for match in matches if match.group("id") == f"{scene_id}.1"), None)
    if first is None:
        raise StoryPackageError(f"scene {scene_id} lacks an opening beat heading '### Scene {scene_id}.1'")
    end = next((match.start() for match in matches if match.start() > first.start()), len(prose))
    body, details = _beat_content(scene_id, first.group("id"), prose[first.end() : end].strip())
    if not body:
        raise StoryPackageError(f"scene {scene_id} opening beat has no prose")
    return SceneBeat(
        id=first.group("id"),
        anchor=_beat_anchor(first.group("heading")),
        title=first.group("title").strip(),
        prose=body,
        details=details,
    )


def _turn(value: str) -> int:
    match = re.fullmatch(r"turn\s+(\d+)", value.strip(), re.IGNORECASE)
    if not match:
        raise StoryPackageError(f"invalid turn offset '{value}' (use 'turn N')")
    return int(match.group(1))


def _parse_storylets(text: str, plot_beat_anchors: set[str], plot_scene_ids: set[str]) -> tuple[Storylet, ...]:
    matches = list(_STORYLET.finditer(text))
    if not matches:
        raise StoryPackageError("storylets.md contains no SL-* headings")
    storylets = []
    for index, match in enumerate(matches):
        block = text[match.end() : matches[index + 1].start() if index + 1 < len(matches) else len(text)]
        sections = {name.strip(): value.strip() for name, value in _SECTION.findall(block)}
        missing = _REQUIRED_STORYLET_SECTIONS - sections.keys()
        if missing:
            raise StoryPackageError(f"storylet {match.group(1)} lacks sections: {', '.join(sorted(missing))}")
        allowed = re.search(r"`([1-9][A-Z])`", sections["Allowed scene:"])
        if not allowed or allowed.group(1) != match.group(2):
            raise StoryPackageError(f"storylet {match.group(1)} has invalid allowed scene")
        if match.group(2) not in plot_scene_ids:
            raise StoryPackageError(f"storylet {match.group(1)} references an unknown scene")
        links = tuple(re.findall(r"\]\(plot\.md#([^)]+)\)", sections["Source beats:"]))
        if not links:
            raise StoryPackageError(f"storylet {match.group(1)} lacks plot.md source links")
        unresolved = next((link for link in links if link not in plot_beat_anchors), None)
        if unresolved is not None:
            raise StoryPackageError(
                f"storylet {match.group(1)} links to an unknown plot heading; unresolved beat anchor '{unresolved}'"
            )
        window = dict(re.findall(r"-\s*(earliest|target|latest):\s*`([^`]+)`", sections["Pacing window"]))
        if set(window) != {"earliest", "target", "latest"}:
            raise StoryPackageError(f"storylet {match.group(1)} has an invalid pacing window")
        storylets.append(
            Storylet(
                id=match.group(1),
                scene_id=match.group(2),
                title=match.group(3),
                source_links=links,
                sections=sections,
                earliest_turn=_turn(window["earliest"]),
                target_turn=_turn(window["target"]),
                latest_turn=_turn(window["latest"]),
            )
        )
    return tuple(storylets)


def _compile_knowledge_indexes(catalog: KnowledgeCatalog, world: WorldSource) -> KnowledgeIndexes:
    """Compile deterministic indexes so runtime never interprets author prose."""

    by_id = {item.id: item for item in catalog.knowledge}
    facts_to_knowledge: dict[str, list[str]] = {}
    source_to_knowledge: dict[str, list[str]] = {}
    scene_to_candidates: dict[str, list[str]] = {}
    alias_to_knowledge: dict[str, list[str]] = {}
    audience_to_known_terms: dict[str, list[str]] = {}
    prerequisite_dependents: dict[str, list[str]] = {}
    term_to_knowledge: dict[str, list[str]] = {}
    leak_term_to_knowledge: dict[str, list[str]] = {}
    for item in catalog.knowledge:
        if item.source.kind == "storylet_realization":
            source_key = f"storylet:{item.source.storylet_id}:{item.source.realization_id}"
        elif item.source.kind == "canonical_route_event":
            source_key = f"event:{item.source.canonical_event_id}"
        else:
            source_key = f"entry:{item.available_in_scenes[0]}"
        source_to_knowledge.setdefault(source_key, []).append(item.id)
        for effect in item.establishes:
            facts_to_knowledge.setdefault(effect.fact_id, []).append(item.id)
        for scene_id in item.available_in_scenes:
            scene_to_candidates.setdefault(scene_id, []).append(item.id)
        for alias in item.aliases:
            for form in term_lookup_forms(alias):
                alias_to_knowledge.setdefault(form, []).append(item.id)
                term_to_knowledge.setdefault(form, []).append(item.id)
                if item.leak_terms is None:
                    leak_term_to_knowledge.setdefault(form, []).append(item.id)
        for phrasing in (term for group in item.must_convey for term in group if len(term.split()) > 1):
            for form in term_lookup_forms(phrasing):
                term_to_knowledge.setdefault(form, []).append(item.id)
                if item.leak_terms is None:
                    leak_term_to_knowledge.setdefault(form, []).append(item.id)
        if item.leak_terms is not None:
            for leak_term in item.leak_terms:
                for form in term_lookup_forms(leak_term):
                    leak_term_to_knowledge.setdefault(form, []).append(item.id)
        audience_key = item.audience.kind + ":" + ",".join(item.audience.character_ids)
        audience_to_known_terms.setdefault(audience_key, []).extend(
            (
                item.statement,
                *(form for alias in item.aliases for form in term_lookup_forms(alias)),
                *(form for group in item.must_convey for term in group for form in term_lookup_forms(term)),
            )
        )
        for predicate in item.requires:
            prerequisite_dependents.setdefault(predicate.fact_id, []).append(item.id)

    def frozen(values: dict[str, list[str]]) -> dict[str, tuple[str, ...]]:
        return {key: tuple(sorted(set(value))) for key, value in values.items()}

    def frozen_term_index(values: dict[str, list[str]]) -> dict[str, tuple[str, ...]]:
        owners_by_normalized: dict[str, list[str]] = {}
        for key, owners in values.items():
            owners_by_normalized.setdefault(normalize_term(key), []).extend(owners)
        return {key: tuple(sorted(set(owners_by_normalized[normalize_term(key)]))) for key in values} | {
            key: tuple(sorted(set(owners))) for key, owners in owners_by_normalized.items() if key not in values
        }

    entity_alias_to_entities: dict[str, list[str]] = {}
    for entity in (*world.locations, *world.npcs, *world.items):
        if entity.disclosure == "public":
            continue
        for form in entity_surface_forms(entity):
            for lookup_form in term_lookup_forms(form):
                entity_alias_to_entities.setdefault(lookup_form, []).append(entity.id)

    disclosure_guards: dict[str, list[str]] = {}
    for guard in world.disclosure_guards:
        for term in guard.terms:
            for form in term_lookup_forms(term):
                disclosure_guards.setdefault(form, []).append(guard.id)

    protected_terms: set[str] = set()
    entity_forms = {
        form for entity in (*world.locations, *world.npcs, *world.items) for form in entity_surface_forms(entity)
    }
    entity_by_id = {entity.id: entity for entity in (*world.locations, *world.npcs, *world.items)}
    for protected in world.protected_knowledge:
        candidates = [
            identifier for identifier in (*entity_by_id, *world.names) if protected.startswith(identifier + "_")
        ]
        prefix = max(candidates, key=len, default=None)
        suffix = protected[len(prefix) + 1 :] if prefix is not None else ""
        if prefix in world.names:
            spaced = f"{world.names[prefix]} {suffix.replace('_', ' ').replace('-', ' ')}".strip().casefold()
        elif prefix is not None and entity_by_id[prefix].aliases:
            spaced = f"{entity_by_id[prefix].aliases[0]} {suffix.replace('_', ' ').replace('-', ' ')}".casefold()
        else:
            spaced = protected.replace("_", " ").replace("-", " ").casefold()
        for protected_form in term_lookup_forms(spaced):
            protected_terms.add(protected_form)
            words = protected_form.split()
            if len(words) > 1:
                for start in range(len(words)):
                    for end in range(start + 2, len(words) + 1):
                        protected_terms.add(" ".join(words[start:end]))
                if words[0] not in entity_forms:
                    protected_terms.add(words[0])

    return KnowledgeIndexes(
        by_id=by_id,
        facts_to_knowledge=frozen(facts_to_knowledge),
        source_to_knowledge=frozen(source_to_knowledge),
        scene_to_candidates=frozen(scene_to_candidates),
        alias_to_knowledge=frozen_term_index(alias_to_knowledge),
        audience_to_known_terms={key: tuple(sorted(set(value))) for key, value in audience_to_known_terms.items()},
        prerequisite_dependents=frozen(prerequisite_dependents),
        entity_alias_to_entities=frozen_term_index(entity_alias_to_entities),
        term_to_knowledge=frozen_term_index(term_to_knowledge),
        leak_term_to_knowledge=frozen_term_index(leak_term_to_knowledge),
        protected_terms=tuple(sorted(protected_terms)),
        disclosure_guards=frozen_term_index(disclosure_guards),
    )


def guarded_narration_terms(indexes: KnowledgeIndexes) -> frozenset[str]:
    """Return the case-folded multi-word vocabulary guarded before earning."""

    return frozenset(term.casefold() for term in indexes.leak_term_to_knowledge if len(term.split()) > 1)


def _validate_disclosure_guards(package: StoryPackage) -> None:
    guards = package.world.disclosure_guards
    guard_ids = [guard.id for guard in guards]
    if len(guard_ids) != len(set(guard_ids)):
        duplicate = next(guard_id for guard_id in guard_ids if guard_ids.count(guard_id) > 1)
        raise StoryPackageError(f"duplicate disclosure guard ID '{duplicate}'")

    knowledge_ids = {item.id for item in package.knowledge.knowledge}
    public_forms = {
        form
        for entity in (*package.world.locations, *package.world.npcs, *package.world.groups, *package.world.items)
        if entity.disclosure == "public"
        for value in (entity.name, *entity.aliases, *entity.scoped_aliases)
        for form in term_lookup_forms(value)
    }
    for guard in guards:
        if guard.unlock_fact is not None and guard.unlock_fact not in package.world.facts:
            raise StoryPackageError(f"disclosure guard '{guard.id}' references unknown fact '{guard.unlock_fact}'")
        if guard.unlock_knowledge_id is not None and guard.unlock_knowledge_id not in knowledge_ids:
            raise StoryPackageError(
                f"disclosure guard '{guard.id}' references unknown knowledge '{guard.unlock_knowledge_id}'"
            )
        if any(form in public_forms for term in guard.terms for form in term_lookup_forms(term)):
            raise StoryPackageError(f"disclosure guard '{guard.id}' overlaps a public entity form")

    for item in package.world.items:
        if item.disclosure == "public" and item.hidden:
            raise StoryPackageError(f"item '{item.id}' cannot be disclosure='public' when hidden")
    for entity in (*package.world.locations, *package.world.npcs, *package.world.groups, *package.world.items):
        if entity.disclosure == "public" and entity.named_by is not None:
            raise StoryPackageError(f"entity '{entity.id}' cannot be disclosure='public' when named_by is set")


def _validate_knowledge(package: StoryPackage) -> None:
    """Fail closed when a declarative revelation cannot be proven package-local."""

    scenes = {scene.metadata.scene_id for scene in package.scenes}
    entity_groups = (package.world.locations, package.world.npcs, package.world.groups, package.world.items)
    entities = {entity.id for group in entity_groups for entity in group}
    facts = package.fact_ids
    catalog = package.knowledge
    if {item.id for item in catalog.facts} != facts or len(catalog.facts) != len(facts):
        raise StoryPackageError("knowledge facts must define every world fact exactly once")
    if {frame.scene_id for frame in catalog.scene_frames} != scenes or len(catalog.scene_frames) != len(scenes):
        raise StoryPackageError("knowledge must declare exactly one safe scene frame per scene")
    routes = {route.id: route for route in package.storylet_routes.storylets}
    canonical_events = {
        event.id: event
        for event in (*package.storylet_routes.bridge_events, *package.storylet_routes.resolution_events)
    }
    transition_trigger_facts = {
        (transition.source_scene_id, trigger.fact_id)
        for transition in package.pacing.transitions
        for trigger in transition.triggers
    }
    scene_order = {scene.metadata.scene_id: index for index, scene in enumerate(package.scenes)}
    produced_by: dict[str, set[str]] = {}
    for known in catalog.knowledge:
        for effect in known.establishes:
            produced_by.setdefault(effect.fact_id, set()).update(known.available_in_scenes)
    for event in package.pacing.events:
        for effect in event.effects:
            produced_by.setdefault(effect.fact_id, set()).add(event.scene_id)
    seen_ids: set[str] = set()
    owned_effects: set[tuple[str, str, str, str, object]] = set()
    graph: dict[str, set[str]] = {}
    for item in catalog.knowledge:
        if item.id in seen_ids:
            raise StoryPackageError(f"duplicate knowledge ID '{item.id}'")
        seen_ids.add(item.id)
        if set(item.entity_ids + item.relevance.entity_ids) - entities:
            raise StoryPackageError(f"knowledge '{item.id}' references unknown entities")
        unknown_reach_entities = set(item.reach_entity_ids) - entities
        if unknown_reach_entities:
            unknown = next(iter(unknown_reach_entities))
            raise StoryPackageError(f"knowledge '{item.id}' references unknown reach entity '{unknown}'")
        unknown_speakers = set(item.speaker_text) - {npc.id for npc in package.world.npcs}
        if unknown_speakers:
            unknown = next(iter(unknown_speakers))
            raise StoryPackageError(f"knowledge '{item.id}' references unknown speaker '{unknown}'")
        if set(item.available_in_scenes) - scenes:
            raise StoryPackageError(f"knowledge '{item.id}' references an unknown scene")
        required_facts = {predicate.fact_id for predicate in item.requires}
        established_facts = {effect.fact_id for effect in item.establishes}
        if required_facts - facts or established_facts - facts:
            raise StoryPackageError(f"knowledge '{item.id}' references an unknown fact")
        variant_requires = [set(variant.requires) for variant in item.delivery_variants]
        for index, required in enumerate(variant_requires):
            unknown = required - facts
            if unknown:
                raise StoryPackageError(
                    f"knowledge '{item.id}' delivery variant {index} names unknown fact IDs {sorted(unknown)}"
                )
        if len(variant_requires) != len({frozenset(required) for required in variant_requires}):
            raise StoryPackageError(f"knowledge '{item.id}' has duplicate delivery variant requires sets")
        if (
            item.source.kind == "storylet_realization"
            and any(
                effect.op == "assert" and (scene_id, effect.fact_id) in transition_trigger_facts
                for scene_id in item.available_in_scenes
                for effect in item.establishes
            )
            and not item.must_convey
        ):
            raise StoryPackageError(
                f"selectable knowledge '{item.id}' establishes a scene-transition trigger but has no must_convey"
            )
        if item.audience.kind == "characters" and set(item.audience.character_ids) - {
            entity.id for entity in package.world.npcs
        }:
            raise StoryPackageError(f"knowledge '{item.id}' references an unknown audience character")
        if item.source.kind == "storylet_realization":
            route = routes.get(item.source.storylet_id or "")
            if route is None or route.scene_id not in item.available_in_scenes:
                raise StoryPackageError(f"knowledge '{item.id}' has a source unavailable in its scene")
            realization = next((value for value in route.realizations if value.id == item.source.realization_id), None)
            if realization is None:
                raise StoryPackageError(f"knowledge '{item.id}' references an unknown realization")
            route_effects = set(realization.operations)
            if not set(item.establishes).issubset(route_effects):
                raise StoryPackageError(f"knowledge '{item.id}' effects differ from its realization")
        elif item.source.kind == "canonical_route_event":
            event = canonical_events.get(item.source.canonical_event_id or "")
            if event is None or event.scene_id not in item.available_in_scenes:
                raise StoryPackageError(f"knowledge '{item.id}' has an unknown or cross-scene canonical event source")
            if not set(item.establishes).issubset(set(event.operations)):
                raise StoryPackageError(f"knowledge '{item.id}' effects differ from its canonical event")
        else:
            if len(item.available_in_scenes) != 1:
                raise StoryPackageError(f"knowledge '{item.id}' scene entry must name exactly one scene")
            entry_fact = f"scene_{item.available_in_scenes[0].lower()}_entry_known"
            if set(item.establishes) != {RouteOperation(op="assert", fact_id=entry_fact, value=True)}:
                raise StoryPackageError(f"knowledge '{item.id}' scene entry effects differ from its entry fact")
        if {effect.fact_id for effect in item.establishes} & {predicate.fact_id for predicate in item.requires}:
            raise StoryPackageError(f"knowledge '{item.id}' establishes its own prerequisite")
        for predicate in item.requires:
            available = produced_by.get(predicate.fact_id, set())
            reachable = any(
                scene_order[source] <= scene_order[target]
                for source in available
                for target in item.available_in_scenes
            )
            if not reachable:
                raise StoryPackageError(f"knowledge '{item.id}' has an unreachable prerequisite")
        for predicate in item.requires:
            graph.setdefault(predicate.fact_id, set()).update(effect.fact_id for effect in item.establishes)
        for effect in item.establishes:
            key = (
                item.source.storylet_id or "scene_entry",
                item.source.realization_id or item.id,
                effect.op,
                effect.fact_id,
                effect.value,
            )
            if key in owned_effects:
                raise StoryPackageError("knowledge source/effect ownership is ambiguous")
            owned_effects.add(key)
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(fact_id: str) -> None:
        if fact_id in visiting:
            raise StoryPackageError("knowledge prerequisite/reveal cycle")
        if fact_id not in visited:
            visiting.add(fact_id)
            for next_fact in graph.get(fact_id, ()):
                visit(next_fact)
            visiting.remove(fact_id)
            visited.add(fact_id)

    for fact_id in graph:
        visit(fact_id)


_HANDOFF_BOOKKEEPING_LABELS = (
    "action_evidence",
    "action evidence",
    "candidate_id",
    "candidate id",
    "delivery_text",
    "delivery text",
    "fact_id",
    "fact id",
    "grounding_ids",
    "grounding ids",
    "knowledge_id",
    "knowledge id",
    "must_convey",
    "must convey",
    "selected_knowledge_ids",
    "selected knowledge ids",
    "source_id",
    "source id",
)


_GENERIC_SNAKE_CASE_TOKEN = re.compile(r"(?<!\w)[a-z][a-z0-9]*(?:_[a-z0-9]+)+(?!\w)")


def _delivery_token_matcher(package: StoryPackage) -> re.Pattern[str]:
    """Build the implementation-token matcher for a story package."""

    tokens = {
        token.casefold()
        for token in (
            *(known.id for known in package.knowledge.knowledge),
            *package.fact_ids,
            *(transition.id for transition in package.pacing.transitions),
            *(route.id for route in package.storylet_routes.storylets),
            *(realization.id for route in package.storylet_routes.storylets for realization in route.realizations),
            *(
                event.id
                for event in (*package.storylet_routes.bridge_events, *package.storylet_routes.resolution_events)
            ),
            *_HANDOFF_BOOKKEEPING_LABELS,
        )
        if token
    }
    ordered_tokens = sorted(tokens, key=lambda token: (-len(token), token))
    pattern = r"(?<![\w-])(?:" + "|".join(re.escape(token) for token in ordered_tokens) + r")(?![\w-])"
    return re.compile(pattern)


def _delivery_internal_token(matcher: re.Pattern[str], text: str) -> str | None:
    """Return an implementation token that must not appear in authored prose."""

    folded = text.casefold()
    match = matcher.search(folded)
    if match:
        return match.group(0)
    match = _GENERIC_SNAKE_CASE_TOKEN.search(folded)
    return match.group(0) if match else None


def _validate_authored_handoffs(package: StoryPackage) -> None:
    """Validate optional authored delivery data before the package can run."""

    from storygame.runtime.validation import unconveyed_terms

    matcher = _delivery_token_matcher(package)
    for item in package.knowledge.knowledge:
        if item.delivery_variants and (item.delivery_text is None or not item.delivery_text.strip()):
            raise StoryPackageError(
                f"authored handoff knowledge '{item.id}' with delivery variants requires non-blank delivery_text"
            )
        if item.action_contract is not None and (not item.action_evidence or item.delivery_text is None):
            raise StoryPackageError(f"action contract knowledge '{item.id}' requires action_evidence and delivery_text")
        if item.delivery_text is None:
            continue
        if not item.action_evidence or any(not group for group in item.action_evidence):
            raise StoryPackageError(f"authored handoff knowledge '{item.id}' requires non-empty action_evidence groups")
        if not item.delivery_text.strip():
            raise StoryPackageError(f"authored handoff knowledge '{item.id}' has blank delivery_text")
        groups = tuple(group for group in item.must_convey if group)
        texts = (("delivery_text", item.delivery_text),) + tuple(
            (f"delivery variant {index}", variant.text) for index, variant in enumerate(item.delivery_variants)
        )
        for label, text in texts:
            if not text.strip():
                raise StoryPackageError(f"authored handoff knowledge '{item.id}' {label} has blank text")
            missing = unconveyed_terms(groups, text)
            if missing:
                raise StoryPackageError(
                    f"authored handoff knowledge '{item.id}' {label} misses must_convey: {', '.join(missing)}"
                )
            token = _delivery_internal_token(matcher, text)
            if token:
                raise StoryPackageError(
                    f"authored handoff knowledge '{item.id}' {label} contains implementation-only token '{token}'"
                )


def _validate_not_yet_known(package: StoryPackage) -> None:
    """Reject blank or revealing authored lines for the not-yet-known list."""

    guarded = guarded_narration_terms(package.knowledge_indexes)
    for item in package.knowledge.knowledge:
        if item.not_yet_known is None:
            continue
        if not item.not_yet_known.strip():
            raise StoryPackageError(f"knowledge '{item.id}' not_yet_known must not be blank")
        blocked = set(guarded)
        blocked.update(term.casefold() for term in item.leak_terms or ())
        for term in sorted(blocked):
            if any(
                re.search(rf"(?<!\w){re.escape(form)}(?!\w)", item.not_yet_known.casefold())
                for form in term_lookup_forms(term)
            ):
                raise StoryPackageError(f"knowledge '{item.id}' not_yet_known contains blocked term '{term}'")


def _validate_ending(package: StoryPackage) -> None:
    ending = package.pacing.ending
    if ending is None:
        return
    scenes = {scene.metadata.scene_id: scene for scene in package.scenes}
    if ending.scene_id not in scenes:
        raise StoryPackageError(f"ending references an unknown scene '{ending.scene_id}'")
    if {predicate.fact_id for predicate in ending.when} - package.fact_ids:
        raise StoryPackageError("ending has an unknown predicate fact")
    for index, variant in enumerate(ending.variants):
        for fact_id in variant.requires:
            if fact_id not in package.fact_ids:
                raise StoryPackageError(f"ending variant {index} references unknown fact '{fact_id}'")
    if any(transition.source_scene_id == ending.scene_id for transition in package.pacing.transitions):
        raise StoryPackageError(f"ending scene '{ending.scene_id}' cannot have an outgoing transition")

    # The ending is shown after its `when` facts hold and is authored closing narrative, so protected terms are allowed.


def _validate_narration_term_traps(package: StoryPackage) -> None:
    """Reject authored scene text that names knowledge not committed at scene entry."""

    from storygame.runtime.facts import Fact
    from storygame.runtime.knowledge import KnowledgeProjector
    from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
    from storygame.runtime.state import RuntimeState

    indexes = package.knowledge_indexes
    guarded_terms = guarded_narration_terms(indexes)
    projector = KnowledgeProjector()
    for scene in package.scenes:
        state = RuntimeState(
            package=package,
            current_scene_id=scene.metadata.scene_id,
            phase=scene.metadata.freytag_phase,
        )
        state._assert_scene_entry_fact(scene.metadata.scene_id)
        committed = {item.id for item in projector.project(state, PLAYER_AUDIENCE, "").committed_knowledge}
        authored_parts = [scene.metadata.entry_text]
        frame = next(frame for frame in package.knowledge.scene_frames if frame.scene_id == scene.metadata.scene_id)
        authored_parts.append(frame.situation)
        for field in ("objective", "tone"):
            value = getattr(frame, field, "")
            if value:
                authored_parts.append(value)
        # Beat vocabulary is licensed at narration time when that beat is projected.
        texts = [(" ".join(authored_parts), committed)]
        for variant in scene.metadata.entry_variants:
            variant_state = RuntimeState(
                package=package,
                current_scene_id=scene.metadata.scene_id,
                phase=scene.metadata.freytag_phase,
            )
            variant_state._assert_scene_entry_fact(scene.metadata.scene_id)
            for fact_id in variant.requires:
                variant_state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
            variant_committed = {
                item.id for item in projector.project(variant_state, PLAYER_AUDIENCE, "").committed_knowledge
            }
            variant_committed.update(
                item.id
                for item in package.knowledge.knowledge
                if any(requirement.fact_id in variant.requires for requirement in item.requires)
            )
            texts.append((variant.text, variant_committed))
        for authored_text, available in texts:
            normalized_text = " ".join(authored_text.casefold().split())
            for term in sorted(guarded_terms):
                normalized_term = " ".join(term.split())
                if not re.search(rf"(?<!\w){re.escape(normalized_term)}(?!\w)", normalized_text):
                    continue
                owners = tuple(indexes.leak_term_to_knowledge.get(term, ()))
                if set(owners) & available:
                    continue
                raise StoryPackageError(
                    f"scene {scene.metadata.scene_id} authored prose contains unavailable knowledge term "
                    f"'{term}' owned by knowledge IDs {list(owners)}"
                )


def _validate_entry_variants(package: StoryPackage) -> None:
    fact_ids = set(package.world.facts)
    for scene in package.scenes:
        for index, variant in enumerate(scene.metadata.entry_variants):
            if not variant.requires:
                raise StoryPackageError(
                    f"scene {scene.metadata.scene_id} entry variant {index} requires at least one fact"
                )
            unknown = set(variant.requires) - fact_ids
            if unknown:
                raise StoryPackageError(
                    f"scene {scene.metadata.scene_id} entry variant {index} names unknown fact IDs {sorted(unknown)}"
                )
            if not variant.text.strip():
                raise StoryPackageError(f"scene {scene.metadata.scene_id} entry variant {index} text must not be blank")


def _validate(package: StoryPackage) -> None:
    scenes = {scene.metadata.scene_id: scene for scene in package.scenes}
    entity_groups = (package.world.locations, package.world.npcs, package.world.groups, package.world.items)
    entities = {entity.id for group in entity_groups for entity in group}
    if sum(len(group) for group in entity_groups) != len(entities):
        raise StoryPackageError("entity IDs must be unique")
    for group in entity_groups:
        for entity in group:
            if set(entity.fallback_ids) - entities:
                raise StoryPackageError(f"entity '{entity.id}' has an unknown fallback")
    if package.protagonist_id not in {entity.id for entity in package.world.npcs}:
        raise StoryPackageError("protagonist_id must name an NPC")
    npc_ids = {npc.id for npc in package.world.npcs}
    fact_ids = set(package.world.facts)
    break_ids = [item.id for item in package.world.story_breaks]
    if len(break_ids) != len(set(break_ids)):
        duplicate = next(item for item in break_ids if break_ids.count(item) > 1)
        raise StoryPackageError(f"duplicate story break '{duplicate}'")
    item_ids = {item.id for item in package.world.items}
    for story_break in package.world.story_breaks:
        if story_break.scene_id not in scenes:
            raise StoryPackageError(f"story break '{story_break.id}' references unknown scene '{story_break.scene_id}'")
        if story_break.thing not in item_ids:
            raise StoryPackageError(f"story break '{story_break.id}' references unknown item '{story_break.thing}'")
        if story_break.holder not in npc_ids:
            raise StoryPackageError(f"story break '{story_break.id}' references unknown NPC '{story_break.holder}'")
        if story_break.fact not in package.world.facts:
            raise StoryPackageError(f"story break '{story_break.id}' references unknown fact '{story_break.fact}'")
        unknown_also_sets = set(story_break.also_sets) - fact_ids
        if unknown_also_sets:
            unknown = next(iter(sorted(unknown_also_sets)))
            raise StoryPackageError(f"story break '{story_break.id}' references unknown fact '{unknown}' in also_sets")
    passage_ids = [item.id for item in package.world.passages]
    if len(passage_ids) != len(set(passage_ids)):
        duplicate = next(item for item in passage_ids if passage_ids.count(item) > 1)
        raise StoryPackageError(f"duplicate passage '{duplicate}'")
    item_ids = {item.id for item in package.world.items}
    claim_ids = {item.id for item in package.knowledge.knowledge}
    for passage in package.world.passages:
        if passage.scene_id not in scenes:
            raise StoryPackageError(f"passage '{passage.id}' references unknown scene '{passage.scene_id}'")
        unknown_facts = set(passage.when) - fact_ids
        if unknown_facts:
            unknown = next(iter(unknown_facts))
            raise StoryPackageError(f"passage '{passage.id}' references unknown fact '{unknown}'")
        if passage.holding is not None and passage.holding not in item_ids:
            raise StoryPackageError(f"passage '{passage.id}' references unknown item '{passage.holding}'")
        if passage.present is not None and passage.present not in npc_ids:
            raise StoryPackageError(f"passage '{passage.id}' references unknown NPC '{passage.present}'")
        if passage.tells is not None and passage.tells not in claim_ids:
            raise StoryPackageError(f"passage '{passage.id}' references unknown claim '{passage.tells}'")
        if passage.sets is not None and passage.sets not in fact_ids:
            raise StoryPackageError(f"passage '{passage.id}' references unknown fact '{passage.sets}'")
    for scene in package.scenes:
        invalid_placements = set(scene.metadata.item_placements) - set(scene.metadata.item_ids)
        if invalid_placements:
            raise StoryPackageError(
                f"scene {scene.metadata.scene_id} item_placements reference items not listed in item_ids: "
                f"{sorted(invalid_placements)}"
            )
        unknown_placement_guards = {
            item_id: placement.while_fact_false or placement.while_fact_true
            for item_id, placement in scene.metadata.item_placements.items()
            if (
                not isinstance(placement, str)
                and (placement.while_fact_false or placement.while_fact_true) is not None
                and (placement.while_fact_false or placement.while_fact_true) not in package.fact_ids
            )
        }
        if unknown_placement_guards:
            item_id, fact_id = next(iter(unknown_placement_guards.items()))
            raise StoryPackageError(
                f"scene {scene.metadata.scene_id} item '{item_id}' item placement names unknown guard fact '{fact_id}'"
            )
        unknown = set(scene.metadata.participant_ids + scene.metadata.item_ids) - entities
        if scene.metadata.location_id not in entities:
            unknown.add(scene.metadata.location_id)
        if unknown:
            raise StoryPackageError(f"scene {scene.metadata.scene_id} references unknown entities: {sorted(unknown)}")
        for spec in PER_CHARACTER_FIELDS:
            field_ids = set(getattr(scene.metadata, spec.name)) - set(spec.extra_keys)
            invalid_participants = field_ids - set(scene.metadata.participant_ids)
            if invalid_participants:
                raise StoryPackageError(
                    f"scene {scene.metadata.scene_id} {spec.loader_noun} must name participants: "
                    f"{sorted(invalid_participants)}"
                )
            invalid_npcs = field_ids - npc_ids
            if invalid_npcs:
                raise StoryPackageError(
                    f"scene {scene.metadata.scene_id} {spec.loader_noun} must name NPCs: {sorted(invalid_npcs)}"
                )
            if package.protagonist_id in field_ids:
                raise StoryPackageError(f"scene {scene.metadata.scene_id} {spec.protagonist_message}")
    transition_ids = set()
    outgoing: dict[str, list[str]] = {scene_id: [] for scene_id in scenes}
    asserted_true_facts = {
        effect.fact_id
        for known in package.knowledge.knowledge
        for effect in known.establishes
        if effect.op == "assert" and effect.value is True
    }
    asserted_true_facts.update(
        operation.fact_id
        for route in package.storylet_routes.storylets
        for realization in route.realizations
        for operation in realization.operations
        if operation.op == "assert" and operation.value is True
    )
    asserted_true_facts.update(
        effect.fact_id
        for event in package.pacing.events
        if not event.when and not event.unless
        for effect in event.effects
        if effect.equals is True
    )
    for transition in package.pacing.transitions:
        if transition.id in transition_ids:
            raise StoryPackageError(f"duplicate transition ID '{transition.id}'")
        transition_ids.add(transition.id)
        if transition.source_scene_id not in scenes or transition.target_scene_id not in scenes:
            raise StoryPackageError(f"transition '{transition.id}' references an unknown scene")
        if {trigger.fact_id for trigger in transition.triggers} - set(package.world.facts):
            raise StoryPackageError(f"transition '{transition.id}' has an unknown trigger predicate")
        for trigger in transition.triggers:
            if trigger.equals is False and trigger.fact_id not in asserted_true_facts:
                raise StoryPackageError(f"transition '{transition.id}' trigger fact '{trigger.fact_id}' can never fail")
        if set(transition.required_dependencies) - (entities | set(package.world.facts)):
            raise StoryPackageError(f"transition '{transition.id}' has unknown dependency")
        outgoing[transition.source_scene_id].append(transition.target_scene_id)
    for scene in package.scenes:
        if set(scene.metadata.transition_ids) - transition_ids:
            raise StoryPackageError(f"scene {scene.metadata.scene_id} references an unknown transition")
    pacing_scene_ids = {pacing.scene_id for pacing in package.pacing.scenes}
    if len(pacing_scene_ids) != len(package.pacing.scenes) or pacing_scene_ids != set(scenes):
        raise StoryPackageError("pacing must declare exactly one window per scene")
    windows = {p.scene_id: p for p in package.pacing.scenes}
    handoff_seconds = sum(window.handoff_after_turns for window in package.pacing.scenes) * 45
    if handoff_seconds > package.pacing.budget_seconds:
        raise StoryPackageError(
            f"pacing handoff sum {handoff_seconds} seconds exceeds budget_seconds {package.pacing.budget_seconds}"
        )
    event_ids: set[str] = set()
    for event in package.pacing.events:
        if event.id in event_ids:
            raise StoryPackageError(f"duplicate pacing event ID '{event.id}'")
        event_ids.add(event.id)
        if event.scene_id not in scenes:
            raise StoryPackageError(f"pacing event '{event.id}' references an unknown scene")
        if event.transition_id and event.transition_id not in transition_ids:
            raise StoryPackageError(f"pacing event '{event.id}' references an unknown transition")
        if {effect.fact_id for effect in event.effects} - set(package.world.facts):
            raise StoryPackageError(f"pacing event '{event.id}' has an unknown effect predicate")
        if {predicate.fact_id for predicate in event.when} - set(package.world.facts):
            raise StoryPackageError(f"pacing event '{event.id}' has an unknown event guard predicate")
        if set(event.unless) - set(package.world.facts):
            raise StoryPackageError(f"pacing event '{event.id}' has an unknown unless fact")
        if event.realizations and event.realizations[-1].when:
            raise StoryPackageError(f"pacing event '{event.id}' must end with an unguarded default realization")
        if {predicate.fact_id for realization in event.realizations for predicate in realization.when} - set(
            package.world.facts
        ):
            raise StoryPackageError(f"pacing event '{event.id}' has an unknown realization predicate")
        if {fact_id for realization in event.realizations for fact_id in realization.told_by} - set(
            package.world.facts
        ):
            raise StoryPackageError(f"pacing event '{event.id}' has an unknown told_by fact")
        if event.where is not None:
            location_ids = {location.id for location in package.world.locations}
            if event.where not in location_ids:
                raise StoryPackageError(f"pacing event '{event.id}' has an unknown where location '{event.where}'")
            if any(not realization.verbatim for realization in event.realizations):
                raise StoryPackageError(f"pacing event '{event.id}' where entries must be verbatim")
            elsewhere_flags = [realization.elsewhere is not None for realization in event.realizations]
            if elsewhere_flags and any(flag != elsewhere_flags[0] for flag in elsewhere_flags):
                raise StoryPackageError(f"pacing event '{event.id}' where entries must all have elsewhere or none")
            if event.transition_id and (not event.realizations or not all(elsewhere_flags)):
                raise StoryPackageError(
                    f"pacing event '{event.id}' with a transition must have elsewhere on every entry"
                )
        elif event.waits_for_quiet_turn:
            raise StoryPackageError(f"pacing event '{event.id}' waits_for_quiet_turn needs a where place")
        window = windows[event.scene_id]
        if not 0 <= event.at_turn <= window.handoff_after_turns:
            raise StoryPackageError(f"pacing event '{event.id}' escapes its scene pacing window")
        if event.at_turn > window.min_turns:
            raise StoryPackageError(
                f"pacing event '{event.id}' at turn {event.at_turn} in scene {event.scene_id} "
                f"exceeds its min_turns floor {window.min_turns}"
            )
    for storylet in package.storylets:
        if storylet.scene_id not in scenes:
            raise StoryPackageError(f"storylet '{storylet.id}' references unknown scene")
        window = windows[storylet.scene_id]
        within_scene_window = (
            0 <= storylet.earliest_turn <= storylet.target_turn <= storylet.latest_turn
            and storylet.latest_turn <= window.handoff_after_turns
        )
        if not within_scene_window:
            raise StoryPackageError(f"storylet '{storylet.id}' escapes its scene pacing window")
    route_ids = {route.id for route in package.storylet_routes.storylets}
    if route_ids != {storylet.id for storylet in package.storylets}:
        raise StoryPackageError("storylet-routes must declare exactly the storylets in storylets.md")
    if package.storylet_routes.canonical_scene_chain != tuple(scene.metadata.scene_id for scene in package.scenes):
        raise StoryPackageError("storylet-routes canonical scene chain must match plot order")
    if package.storylet_routes.sole_ending_scene_id != package.scenes[-1].metadata.scene_id:
        raise StoryPackageError("storylet-routes sole ending must be the final plot scene")
    for route in package.storylet_routes.storylets:
        if route.scene_id not in scenes or route.id not in route_ids:
            raise StoryPackageError("storylet route references unknown scene")
        storylet = next(storylet for storylet in package.storylets if storylet.id == route.id)
        source_links = set(storylet.source_links)
        window = windows[route.scene_id]
        if not 0 <= route.earliest_turn <= route.target_turn <= route.latest_turn <= window.handoff_after_turns:
            raise StoryPackageError(f"storylet '{route.id}' escapes its scene pacing window")
        if {item.fact_id for item in route.activation_conditions} - set(package.world.facts):
            raise StoryPackageError(f"storylet route '{route.id}' has an unknown activation fact")
        for realization in route.realizations:
            invalid_source_beats = set(realization.source_beats) - source_links
            if invalid_source_beats:
                raise StoryPackageError(
                    f"realization '{realization.id}' of storylet '{route.id}' names source beat(s) "
                    f"outside its storylet: {sorted(invalid_source_beats)}"
                )
            if len(source_links) > 1 and not realization.source_beats:
                raise StoryPackageError(
                    f"realization '{realization.id}' of storylet '{route.id}' must declare source_beats"
                )
            if {operation.fact_id for operation in realization.operations} - set(package.world.facts):
                raise StoryPackageError(f"storylet route '{route.id}' has an unknown operation fact")
            if set(realization.protected_knowledge_boundaries) - set(package.world.protected_knowledge):
                raise StoryPackageError(f"storylet route '{route.id}' has an unknown protected boundary")
    for event in (*package.storylet_routes.bridge_events, *package.storylet_routes.resolution_events):
        if event.scene_id not in scenes:
            raise StoryPackageError(f"canonical route event '{event.id}' references an unknown scene")
        activation_facts = set(event.activation.all_facts_true) | set(event.activation.any_of)
        if activation_facts - set(package.world.facts):
            raise StoryPackageError(f"canonical route event '{event.id}' has an unknown activation fact")
        if event.activation.any_of and not 1 <= event.activation.at_least <= len(event.activation.any_of):
            raise StoryPackageError(
                f"canonical route event '{event.id}' has an activation threshold outside "
                f"1..{len(event.activation.any_of)}"
            )
        if not event.activation.any_of and event.activation.at_least > 0:
            raise StoryPackageError(
                f"canonical route event '{event.id}' has an activation threshold without a fact pool"
            )
        if not event.activation.all_facts_true and not event.activation.any_of:
            raise StoryPackageError(f"canonical route event '{event.id}' has a vacuous activation rule")
        if {operation.fact_id for operation in event.operations} - set(package.world.facts):
            raise StoryPackageError(f"canonical route event '{event.id}' has an unknown operation fact")
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(scene_id: str) -> None:
        if scene_id in visiting:
            raise StoryPackageError("scene transition graph contains a dependency cycle")
        if scene_id not in visited:
            visiting.add(scene_id)
            for target in outgoing[scene_id]:
                visit(target)
            visiting.remove(scene_id)
            visited.add(scene_id)

    for scene_id in scenes:
        visit(scene_id)
    for source_id in scenes:
        tied = [t for t in package.pacing.transitions if t.source_scene_id == source_id]
        if len({(t.priority, tuple(t.triggers)) for t in tied}) != len(tied):
            raise StoryPackageError(f"transitions from {source_id} have ambiguous priority")
    _validate_narration_term_traps(package)


def _validate_deliveries(package: StoryPackage) -> None:
    """Fail closed when a canonical bridge cannot safely carry a fact.

    Together, the delivery-direction and missing-delivery checks make the
    bridge invariant explicit: every required fact is either deliverable or
    has no player-visible knowledge definition and is therefore world-only.
    """

    from storygame.runtime.validation import unconveyed_terms

    scenes = {scene.metadata.scene_id: scene for scene in package.scenes}
    facts = package.fact_ids
    places = {location.id for location in package.world.locations}
    canonical_events = package.storylet_routes.bridge_events
    player_safe_facts = {
        effect.fact_id
        for known in package.knowledge.knowledge
        if known.audience.player_visible
        for effect in known.establishes
    }
    world_only_facts_by_scene: dict[str, set[str]] = {}
    for known in package.knowledge.knowledge:
        if known.audience.kind != "world_only":
            continue
        asserted_facts = {
            effect.fact_id for effect in known.establishes if effect.op == "assert" and effect.value is True
        }
        for scene_id in known.available_in_scenes:
            world_only_facts_by_scene.setdefault(scene_id, set()).update(asserted_facts)
    deliveries_by_fact: dict[str, FactDelivery] = {}
    for delivery in package.deliveries:
        if delivery.fact_id not in facts:
            raise StoryPackageError(f"delivery for fact '{delivery.fact_id}' references an unknown fact")
        if delivery.fact_id in deliveries_by_fact:
            raise StoryPackageError(f"fact '{delivery.fact_id}' has more than one delivery")
        deliveries_by_fact[delivery.fact_id] = delivery
        scene = scenes.get(delivery.scene_id)
        if scene is None:
            raise StoryPackageError(f"delivery for fact '{delivery.fact_id}' references an unknown scene")
        if delivery.cue_where is not None and delivery.cue_where not in places:
            raise StoryPackageError(f"delivery for fact '{delivery.fact_id}' references unknown cue location")
        if unknown := {condition.fact_id for condition in delivery.cue_requires} - facts:
            raise StoryPackageError(
                f"delivery for fact '{delivery.fact_id}' has unknown cue requirements: {sorted(unknown)}"
            )
        if delivery.source_entity_id and delivery.source_entity_id not in scene.metadata.participant_ids:
            raise StoryPackageError(
                f"delivery for fact '{delivery.fact_id}' names source entity '{delivery.source_entity_id}' "
                f"absent from scene {delivery.scene_id} participants"
            )
        unknown_costs = {cost.fact_id for cost in delivery.costs} - facts
        if unknown_costs:
            raise StoryPackageError(
                f"delivery for fact '{delivery.fact_id}' has unknown cost fact(s): {sorted(unknown_costs)}"
            )
        missing = unconveyed_terms(delivery.must_convey, delivery.fallback_text)
        if missing:
            raise StoryPackageError(
                f"delivery for fact '{delivery.fact_id}' fallback_text does not convey: {', '.join(missing)}"
            )
        player_safe = any(
            known.audience.player_visible
            for known in package.knowledge.knowledge
            if any(effect.fact_id == delivery.fact_id for effect in known.establishes)
        )
        if not player_safe:
            raise StoryPackageError(
                f"delivery for fact '{delivery.fact_id}' has no player-visible knowledge definition"
            )
    for event in canonical_events:
        for fact_id in (*event.activation.all_facts_true, *event.activation.any_of):
            if fact_id in deliveries_by_fact:
                continue
            if fact_id not in player_safe_facts and fact_id in world_only_facts_by_scene.get(event.scene_id, set()):
                continue
            raise StoryPackageError(f"scene {event.scene_id} bridge-required fact '{fact_id}' has no FactDelivery")


def _validate_incidents(package: StoryPackage) -> None:
    scenes = {scene.metadata.scene_id for scene in package.scenes}
    routes = {route.id: route for route in package.storylet_routes.storylets}
    events = {event.id: event for event in package.pacing.events}
    transitions = {transition.id: transition for transition in package.pacing.transitions}
    knowledge = {item.id: item for item in package.knowledge.knowledge}
    seen_ids: set[str] = set()
    scenes_with_incidents: set[str] = set()
    for incident in package.incidents:
        if incident.id in seen_ids:
            raise StoryPackageError(f"incident '{incident.id}' has a duplicate incident id '{incident.id}'")
        seen_ids.add(incident.id)
        if incident.scene_id not in scenes:
            raise StoryPackageError(f"incident '{incident.id}' references unknown scene '{incident.scene_id}'")
        if incident.scene_id in scenes_with_incidents:
            raise StoryPackageError(
                f"incident '{incident.id}' shares scene '{incident.scene_id}' with another incident"
            )
        scenes_with_incidents.add(incident.scene_id)

        event = events.get(incident.missed_window_event_id)
        if event is None:
            raise StoryPackageError(
                f"incident '{incident.id}' references unknown pacing event '{incident.missed_window_event_id}'"
            )
        if event.scene_id != incident.scene_id:
            raise StoryPackageError(
                f"incident '{incident.id}' event '{event.id}' belongs to scene '{event.scene_id}', "
                f"not '{incident.scene_id}'"
            )
        if incident.successor_transition_id is None:
            ending = package.pacing.ending
            if ending is None or ending.scene_id != incident.scene_id:
                raise StoryPackageError(
                    f"incident '{incident.id}' without successor_transition_id must belong to the ending scene"
                )
        else:
            transition = transitions.get(incident.successor_transition_id)
            if transition is None:
                raise StoryPackageError(
                    f"incident '{incident.id}' references unknown transition '{incident.successor_transition_id}'"
                )
            if transition.source_scene_id != incident.scene_id:
                raise StoryPackageError(
                    f"incident '{incident.id}' transition '{transition.id}' starts in '{transition.source_scene_id}', "
                    f"not '{incident.scene_id}'"
                )
            if event.transition_id == transition.id:
                raise StoryPackageError(
                    f"incident '{incident.id}' event '{event.id}' cannot use successor transition '{transition.id}'"
                )

        outcome_ids = [outcome.id for outcome in incident.outcomes]
        if len(outcome_ids) != len(set(outcome_ids)):
            duplicate = next(outcome_id for outcome_id in outcome_ids if outcome_ids.count(outcome_id) > 1)
            raise StoryPackageError(f"incident '{incident.id}' has duplicate outcome id '{duplicate}'")
        storylet_ids = {outcome.storylet_id for outcome in incident.outcomes}
        if len(storylet_ids) != 1:
            offending = ", ".join(sorted(storylet_ids))
            raise StoryPackageError(
                f"incident '{incident.id}' outcome storylet '{offending}' is not shared by every outcome"
            )
        route = routes.get(incident.outcomes[0].storylet_id)
        if route is None or route.scene_id != incident.scene_id:
            offending = incident.outcomes[0].storylet_id
            raise StoryPackageError(
                f"incident '{incident.id}' outcome references storylet '{offending}' outside "
                f"scene '{incident.scene_id}'"
            )
        recovery_route = routes.get(incident.recovery_storylet_id)
        if recovery_route is None:
            raise StoryPackageError(
                f"incident '{incident.id}' recovery storylet '{incident.recovery_storylet_id}' is unknown"
            )
        if recovery_route.scene_id != incident.scene_id:
            raise StoryPackageError(
                f"incident '{incident.id}' recovery storylet '{incident.recovery_storylet_id}' belongs to "
                f"scene '{recovery_route.scene_id}', not '{incident.scene_id}'"
            )
        if incident.recovery_storylet_id == incident.outcomes[0].storylet_id:
            raise StoryPackageError(
                f"incident '{incident.id}' recovery storylet '{incident.recovery_storylet_id}' must differ "
                "from the outcomes' shared storylet"
            )
        unknown_outcome_facts = {
            fact_id
            for outcome in incident.outcomes
            for fact_id in (*outcome.advantages, *outcome.costs)
            if fact_id not in package.fact_ids
        }
        if unknown_outcome_facts:
            offending = sorted(unknown_outcome_facts)[0]
            raise StoryPackageError(f"incident '{incident.id}' references unknown fact '{offending}'")
        event_activation_facts = {predicate.fact_id for predicate in (*event.when,)} | {
            effect.fact_id for effect in event.effects if effect.equals is True
        }
        recovery_activation_facts = {predicate.fact_id for predicate in recovery_route.activation_conditions}
        missing_activation = event_activation_facts - recovery_activation_facts
        if missing_activation:
            offending = sorted(missing_activation)[0]
            raise StoryPackageError(
                f"incident '{incident.id}' recovery storylet '{incident.recovery_storylet_id}' activation "
                f"does not require missed-window fact '{offending}'"
            )
        realization_ids = [outcome.realization_id for outcome in incident.outcomes]
        if len(realization_ids) != len(set(realization_ids)):
            duplicate = next(
                realization_id for realization_id in realization_ids if realization_ids.count(realization_id) > 1
            )
            raise StoryPackageError(f"incident '{incident.id}' has duplicate realization id '{duplicate}'")
        realization_map = {realization.id: realization for realization in route.realizations}
        for realization_id in realization_ids:
            if realization_id not in realization_map:
                raise StoryPackageError(f"incident '{incident.id}' references unknown realization '{realization_id}'")

        recovery_realizations = recovery_route.realizations
        outcome_facts = [set(outcome.advantages) | set(outcome.costs) for outcome in incident.outcomes]
        shared_outcome_facts = set.union(*outcome_facts)
        qualifying: list[tuple[str, set[str]]] = []
        for realization in recovery_realizations:
            asserted = _asserted_true_route_operations(realization.operations)
            matches = [facts for facts in outcome_facts if facts <= asserted]
            extras = asserted - shared_outcome_facts
            if len(matches) <= 1 and extras:
                qualifying.append((realization.id, extras))
        if not qualifying:
            raise StoryPackageError(
                f"incident '{incident.id}' recovery storylet '{incident.recovery_storylet_id}' has no realization "
                "that declares an extra recovery fact without awarding more than one outcome"
            )

        advantage_sets: list[set[str]] = []
        outcome_costs: set[str] = set()
        for outcome in incident.outcomes:
            advantages = set(outcome.advantages)
            costs = set(outcome.costs)
            unknown = (advantages | costs) - package.fact_ids
            if unknown:
                offending = sorted(unknown)[0]
                raise StoryPackageError(f"incident '{incident.id}' references unknown fact '{offending}'")
            if overlap := advantages & costs:
                offending = sorted(overlap)[0]
                raise StoryPackageError(
                    f"incident '{incident.id}' outcome '{outcome.id}' overlaps advantage and cost fact '{offending}'"
                )
            asserted = _asserted_true_route_operations(realization_map[outcome.realization_id].operations)
            missing = (advantages | costs) - asserted
            if missing:
                offending = sorted(missing)[0]
                raise StoryPackageError(
                    f"incident '{incident.id}' outcome '{outcome.id}' fact '{offending}' is not asserted by "
                    f"realization '{outcome.realization_id}'"
                )
            if any(advantages & prior for prior in advantage_sets):
                offending = sorted(advantages & set.union(*advantage_sets))[0]
                raise StoryPackageError(f"incident '{incident.id}' has overlapping advantage fact '{offending}'")
            advantage_sets.append(advantages)
            outcome_costs.update(costs)
        event_facts = {effect.fact_id for effect in event.effects}
        if touched := event_facts & (set.union(*advantage_sets) | outcome_costs):
            offending = sorted(touched)[0]
            raise StoryPackageError(f"incident '{incident.id}' event '{event.id}' touches outcome fact '{offending}'")
        for knowledge_id in incident.observation_knowledge_ids:
            definition = knowledge.get(knowledge_id)
            if definition is None:
                raise StoryPackageError(f"incident '{incident.id}' references unknown knowledge '{knowledge_id}'")
            if incident.scene_id not in definition.available_in_scenes:
                raise StoryPackageError(
                    f"incident '{incident.id}' knowledge '{knowledge_id}' is unavailable in scene '{incident.scene_id}'"
                )
        for delivery in package.deliveries:
            if delivery.scene_id == incident.scene_id:
                overlap = {cost.fact_id for cost in delivery.costs} & outcome_costs
                if overlap:
                    offending = sorted(overlap)[0]
                    raise StoryPackageError(
                        f"incident '{incident.id}' delivery cost fact '{offending}' duplicates an outcome cost"
                    )


def _validate_connections(package: StoryPackage) -> None:
    locations = {location.id for location in package.world.locations}
    entities = {package.world.protagonist_id} | {
        entity.id
        for group in (package.world.locations, package.world.npcs, package.world.items, package.world.groups)
        for entity in group
    }
    facts = set(package.world.facts)
    seen: set[str] = set()
    for connection in package.connections:
        if connection.id in seen:
            raise StoryPackageError(f"connection '{connection.id}' has a duplicate connection id")
        seen.add(connection.id)
        if connection.from_place_id not in locations:
            raise StoryPackageError(
                f"connection '{connection.id}' references unknown from place '{connection.from_place_id}'"
            )
        if connection.to_place_id not in locations:
            raise StoryPackageError(
                f"connection '{connection.id}' references unknown to place '{connection.to_place_id}'"
            )
        if connection.from_place_id == connection.to_place_id:
            raise StoryPackageError(f"connection '{connection.id}' cannot connect a place to itself")
        if connection.via_id is not None and connection.via_id not in entities:
            raise StoryPackageError(f"connection '{connection.id}' references unknown via entity '{connection.via_id}'")
        if connection.access_fact_id is not None and connection.access_fact_id not in facts:
            raise StoryPackageError(
                f"connection '{connection.id}' references unknown access fact '{connection.access_fact_id}'"
            )
        unknown = {operation.fact_id for operation in connection.consequences} - facts
        if unknown:
            raise StoryPackageError(
                f"connection '{connection.id}' has consequence on undeclared fact '{sorted(unknown)[0]}'"
            )


def _load_connections(root: Path) -> tuple[Connection, ...]:
    path = root / "connections.yaml"
    if not path.exists():
        return ()
    try:
        raw = deepcopy(_parse_yaml(path.read_text(encoding="utf-8")))
    except (OSError, yaml.YAMLError) as exc:
        raise StoryPackageError(f"cannot read YAML '{path}': {exc}") from exc
    if not isinstance(raw, dict):
        raise StoryPackageError("connection '<unknown>': YAML connections.yaml must be a mapping")
    items = raw.get("connections")
    if not isinstance(items, list):
        raise StoryPackageError("connection '<unknown>': YAML connections.yaml must contain a connections list")
    result: list[Connection] = []
    for item in items:
        connection_id = item.get("id", "<unknown>") if isinstance(item, dict) else "<unknown>"
        try:
            result.append(Connection.model_validate(item))
        except (TypeError, ValidationError) as exc:
            raise StoryPackageError(f"connection '{connection_id}' is invalid: {exc}") from exc
    return tuple(result)


def _asserted_true_route_operations(operations: tuple[RouteOperation, ...]) -> set[str]:
    return {operation.fact_id for operation in operations if operation.op == "assert" and operation.value is True}


def _validate_transition_trigger_sources(package: StoryPackage) -> None:
    """Ensure every positive transition trigger has a producer in its source scene."""

    asserted_by_scene: dict[str, set[str]] = {}
    for event in package.storylet_routes.bridge_events:
        asserted_by_scene.setdefault(event.scene_id, set()).update(_asserted_true_route_operations(event.operations))
    for event in package.pacing.events:
        asserted_by_scene.setdefault(event.scene_id, set()).update(
            effect.fact_id for effect in event.effects if effect.equals is True
        )
    for delivery in package.deliveries:
        asserted_by_scene.setdefault(delivery.scene_id, set()).add(delivery.fact_id)
        asserted_by_scene.setdefault(delivery.scene_id, set()).update(_asserted_true_route_operations(delivery.costs))
    routes = {route.id: route for route in package.storylet_routes.storylets}
    for incident in package.incidents:
        route = routes[incident.outcomes[0].storylet_id]
        realizations = {realization.id: realization for realization in route.realizations}
        asserted_by_scene.setdefault(incident.scene_id, set()).update(
            fact_id
            for outcome in incident.outcomes
            for fact_id in _asserted_true_route_operations(realizations[outcome.realization_id].operations)
        )

    for transition in package.pacing.transitions:
        for trigger in transition.triggers:
            source_facts = asserted_by_scene.get(transition.source_scene_id, set())
            if trigger.equals is True and trigger.fact_id not in source_facts:
                raise StoryPackageError(
                    f"scene {transition.source_scene_id} transition '{transition.id}' trigger "
                    f"'{trigger.fact_id}' is not asserted by a bridge event, pacing event or delivery cost"
                )


def _validate_resolution_entry_guarantees(package: StoryPackage) -> None:
    """Ensure resolution activations can be true when their scene is reached."""

    incoming_sources: dict[str, set[str]] = {}
    for transition in package.pacing.transitions:
        incoming_sources.setdefault(transition.target_scene_id, set()).add(transition.source_scene_id)

    guarantees_by_source: dict[str, set[str]] = {}
    for source_scene_id in {source for sources in incoming_sources.values() for source in sources}:
        guarantees: set[str] = set()
        for event in package.storylet_routes.bridge_events:
            if event.scene_id != source_scene_id:
                continue
            guarantees.update(event.activation.all_facts_true)
            guarantees.update(_asserted_true_route_operations(event.operations))
        guarantees_by_source[source_scene_id] = guarantees

    for scene_id in {event.scene_id for event in package.storylet_routes.resolution_events}:
        source_ids = incoming_sources.get(scene_id, set())
        if source_ids:
            guaranteed = set.intersection(*(guarantees_by_source[source_id] for source_id in source_ids))
        else:
            guaranteed = set()
        for event in package.storylet_routes.resolution_events:
            if event.scene_id != scene_id:
                continue
            required = set(event.activation.all_facts_true) | set(event.activation.any_of)
            missing = required - guaranteed
            if missing:
                fact_id = next(iter(sorted(missing)))
                raise StoryPackageError(
                    f"scene {scene_id} resolution event '{event.id}' needs '{fact_id}', which entry does not guarantee"
                )
            guaranteed.update(_asserted_true_route_operations(event.operations))


def _validate_required_reveal_prerequisites(package: StoryPackage) -> None:
    """Ensure required reveals have an entry guarantee or a local producer."""

    required_storylets = required_storylet_ids(package)
    incoming_sources: dict[str, set[str]] = {}
    for transition in package.pacing.transitions:
        incoming_sources.setdefault(transition.target_scene_id, set()).add(transition.source_scene_id)

    entry_guarantees: dict[str, set[str]] = {}
    for scene_id, source_scene_ids in incoming_sources.items():
        source_guarantees = []
        for source_scene_id in source_scene_ids:
            source_guarantees.append(
                {
                    fact_id
                    for event in package.storylet_routes.bridge_events
                    if event.scene_id == source_scene_id
                    for fact_id in event.activation.all_facts_true
                }
                | {
                    operation.fact_id
                    for event in package.storylet_routes.bridge_events
                    if event.scene_id == source_scene_id
                    for operation in event.operations
                    if operation.op == "assert" and operation.value is True
                }
            )
        if source_guarantees:
            entry_guarantees[scene_id] = set.intersection(*source_guarantees)

    local_producers: dict[str, set[str]] = {}
    for route in package.storylet_routes.storylets:
        local_producers.setdefault(route.scene_id, set()).update(
            operation.fact_id
            for realization in route.realizations
            for operation in realization.operations
            if operation.op == "assert" and operation.value is True
        )
    for event in package.pacing.events:
        local_producers.setdefault(event.scene_id, set()).update(
            effect.fact_id for effect in event.effects if effect.equals is True
        )
    for delivery in package.deliveries:
        local_producers.setdefault(delivery.scene_id, set()).add(delivery.fact_id)
        local_producers.setdefault(delivery.scene_id, set()).update(
            operation.fact_id for operation in delivery.costs if operation.op == "assert" and operation.value is True
        )
    for known in package.knowledge.knowledge:
        for scene_id in known.available_in_scenes:
            local_producers.setdefault(scene_id, set()).update(
                effect.fact_id for effect in known.establishes if effect.op == "assert" and effect.value is True
            )

    for known in package.knowledge.knowledge:
        if known.source.storylet_id not in required_storylets:
            continue
        for scene_id in known.available_in_scenes:
            entry_fact = f"scene_{scene_id.lower()}_entry_known"
            guaranteed = entry_guarantees.get(scene_id, set())
            producible = local_producers.get(scene_id, set())
            for predicate in known.requires:
                if predicate.equals is True and predicate.fact_id not in guaranteed | producible | {entry_fact}:
                    raise StoryPackageError(
                        f"scene {scene_id} reveal '{known.id}' requires '{predicate.fact_id}', "
                        "which scene entry does not guarantee "
                        "and the scene cannot produce"
                    )


def _parse_characters(plot_text: str, world: WorldSource) -> tuple[Character, ...]:
    """Read the authored principal characters plot.md already defines.

    The bios are narrative ground truth and are used verbatim, so the narrator
    is given the same characterisation a reader gets. A heading that names no
    world NPC is skipped rather than rejected: a package may introduce a
    character in prose before it needs runtime identity for them.
    """

    section = _PRINCIPAL_CHARACTERS.search(plot_text)
    if section is None:
        return ()
    by_form: dict[str, Entity] = {}
    for npc in world.npcs:
        for form in (npc.name, *npc.aliases):
            by_form.setdefault(form.casefold(), npc)
    characters: list[Character] = []
    seen: set[str] = set()
    for match in _CHARACTER.finditer(section.group("body")):
        npc = by_form.get(match.group("name").casefold())
        if npc is None or npc.id in seen:
            continue
        seen.add(npc.id)
        # A bio can carry the character's own concealed history, which plot.md is
        # entitled to state and the narrator must not be told; world.yaml may
        # substitute a narrator-safe paragraph without editing narrative canon.
        characters.append(Character(id=npc.id, name=npc.name, bio=npc.narrator_bio or match.group("bio").strip()))
    return tuple(characters)


def _ownership_error(entries: set[str]) -> StoryPackageError:
    """Describe ownership states that cannot be dispatched safely yet."""

    names = ", ".join(sorted(entries)) or "ownership.yaml"
    return StoryPackageError(f"mixed ownership is not supported yet; offending entries: {names}")


def _read_ownership(root: Path) -> tuple[str, dict[str, str]] | None:
    """Read and validate the root ownership manifest without loading legacy data."""

    path = root / "ownership.yaml"
    if not path.exists():
        return None
    try:
        value = fast_yaml.load(path.read_text(encoding="utf-8"), str(path))
    except (OSError, yaml.YAMLError) as exc:
        raise _ownership_error({"ownership.yaml"}) from exc
    if not isinstance(value, dict):
        raise _ownership_error({"ownership.yaml"})

    offending: set[str] = set()
    if list(value)[:1] != ["schema"] or value.get("schema") != 1:
        offending.add("schema")
    if set(value) - {"schema", "catalog", "scenes"}:
        offending.update(f"ownership.yaml.{key}" for key in set(value) - {"schema", "catalog", "scenes"})
    catalog = value.get("catalog")
    if catalog not in {"legacy", "compiled"}:
        offending.add("catalog")
    scenes = value.get("scenes")
    if not isinstance(scenes, dict):
        offending.add("scenes")
        scenes = {}
    else:
        for scene, owner in scenes.items():
            entry = f"scenes.{scene}"
            if not isinstance(scene, str) or _OWNERSHIP_SCENE_ID.fullmatch(scene) is None:
                offending.add(entry)
            if owner not in {"legacy", "compiled"}:
                offending.add(entry)
    if offending:
        raise _ownership_error(offending)
    assert isinstance(catalog, str)
    return catalog, scenes


def _source_scene_ids(root: Path) -> set[str] | None:
    """Read source scene IDs when possible, leaving malformed source to the compiler."""

    try:
        path = root / "source" / "story.yaml"
        value = fast_yaml.load(path.read_text(encoding="utf-8"), str(path))
    except (OSError, yaml.YAMLError):
        return None
    if not isinstance(value, dict) or not isinstance(value.get("scenes"), list):
        return None
    scenes = value["scenes"]
    if not all(isinstance(scene, str) and _OWNERSHIP_SCENE_ID.fullmatch(scene) for scene in scenes):
        return None
    return set(scenes)


def _load_story_package_uncached(root: Path, cast: Mapping[str, Mapping[str, str]] | None = None) -> StoryPackage:
    """Dispatch a package to its compiled or legacy source without caching."""

    ownership = _read_ownership(root)
    if ownership is not None:
        catalog_owner, scene_owners = ownership
        compiled_entries = {"catalog"} if catalog_owner == "compiled" else set()
        legacy_entries = {"catalog"} if catalog_owner == "legacy" else set()
        for scene, owner in scene_owners.items():
            (compiled_entries if owner == "compiled" else legacy_entries).add(f"scene:{scene}")
        if compiled_entries and legacy_entries:
            raise _ownership_error(compiled_entries | legacy_entries)
        if compiled_entries:
            source_scene_ids = _source_scene_ids(root)
            if source_scene_ids is not None:
                missing = source_scene_ids - set(scene_owners)
                extra = set(scene_owners) - source_scene_ids
                if missing or extra:
                    raise _ownership_error(
                        {f"scene:{scene}" for scene in (*missing, *extra)}
                        | ({"source/story.yaml.scenes"} if missing or extra else set())
                    )
            from storygame.story_source.compiler import compile_source_tree

            return compile_source_tree(root / "source", cast=cast)
    return _load_legacy_story_package_uncached(root)


def _load_legacy_story_package_uncached(root: Path) -> StoryPackage:
    """Load one package directory without accepting prose as runtime truth."""
    try:
        plot_text = (root / "plot.md").read_text(encoding="utf-8")
        scenes = _parse_scenes(plot_text)
        plot_beat_anchors = {anchor for scene in scenes for anchor in scene.beats}
        plot_scene_ids = {scene.metadata.scene_id for scene in scenes}
        storylets = _parse_storylets(
            (root / "storylets.md").read_text(encoding="utf-8"), plot_beat_anchors, plot_scene_ids
        )
        world = WorldSource.model_validate(_yaml(root / "world.yaml"))
        declared_names = {
            form.casefold()
            for entity in (*world.locations, *world.npcs, *world.groups, *world.items)
            for form in (entity.name, *entity.aliases)
        }
        for entity, kind in (
            *((location, "place") for location in world.locations),
            *((group, "group") for group in world.groups),
            *((item, "item") for item in world.items),
        ):
            for scoped_alias in entity.scoped_aliases:
                if not scoped_alias.strip():
                    raise StoryPackageError(f"{kind} '{entity.id}' scoped alias must be a non-blank string")
                if scoped_alias.casefold() in declared_names:
                    raise StoryPackageError(
                        f"{kind} '{entity.id}' scoped alias '{scoped_alias}' duplicates a declared entity name or alias"
                    )
        declared_ids = {entity.id for entity in (*world.locations, *world.npcs, *world.groups, *world.items)}
        for fact_id, effects in world.fact_effects.items():
            for effect in effects:
                referenced = {
                    value
                    for value in (
                        effect.move,
                        effect.parent,
                        effect.reveal,
                        effect.accompany,
                        effect.with_,
                        effect.set_axis,
                    )
                    if value is not None
                }
                unknown = referenced - declared_ids
                if unknown:
                    raise StoryPackageError(
                        f"world fact '{fact_id}' effect references unknown entity(s): {sorted(unknown)}"
                    )
        known_kind_ids = set(BASE_KINDS) | {kind.id for kind in world.kinds}
        for item in world.items:
            if item.kind not in known_kind_ids:
                raise StoryPackageError(f"item '{item.id}' has unknown kind '{item.kind}'")
        declared_item_ids = {item.id for item in world.items}
        items_by_id = {item.id: item for item in world.items}
        for item in world.items:
            if item.seat_for is not None and item.seat_for not in declared_item_ids:
                raise StoryPackageError(f"item '{item.id}' seat_for names unknown item '{item.seat_for}'")
            for target_id in item.opens:
                if target_id == item.id:
                    raise StoryPackageError(f"item '{item.id}' opens itself '{target_id}'")
                if target_id not in declared_item_ids:
                    raise StoryPackageError(f"item '{item.id}' opens unknown item '{target_id}'")
                target = items_by_id[target_id]
                if not any(set(axis) == {"locked", "unlocked"} for axis in target.axes):
                    raise StoryPackageError(f"item '{item.id}' opens non-lockable item '{target_id}'")
            axis_poles = {pole for axis in item.axes for pole in axis}
            if item.enter_pole is not None and item.enter_pole not in axis_poles:
                raise StoryPackageError(f"item '{item.id}' enter_pole is not a pole of its axes")
            if item.unavailable is not None and item.unavailable not in axis_poles:
                raise StoryPackageError(f"item '{item.id}' unavailable is not a pole of its axes")
        for npc in world.npcs:
            axis_poles = {pole for axis in npc.axes for pole in axis}
            if npc.unavailable is not None and npc.unavailable not in axis_poles:
                raise StoryPackageError(f"npc '{npc.id}' unavailable is not a pole of its axes")
        location_ids = {location.id for location in world.locations}
        for location in world.locations:
            if location.description is not None and not location.description.strip():
                raise StoryPackageError(f"location '{location.id}' description must be a non-blank string")
            if location.parent is not None and location.parent not in location_ids:
                raise StoryPackageError(f"location '{location.id}' has unknown location parent '{location.parent}'")
        try:
            schema = WorldSchema.from_data(world_source_schema_data(world))
        except SchemaError as exc:
            raise StoryPackageError(f"invalid world schema: {exc}") from exc
        for item in world.items:
            if item.seat_for is not None and (item.enter_text is None or not item.enter_text.strip()):
                raise StoryPackageError(f"item '{item.id}' seat_for requires enter_text")
            if item.seat_for is not None and (item.leave_text is None or not item.leave_text.strip()):
                raise StoryPackageError(f"item '{item.id}' seat_for requires leave_text")
            if (
                item.seat_for is not None
                and item.enter_pole is not None
                and (item.right_text is None or not item.right_text.strip())
            ):
                raise StoryPackageError(f"item '{item.id}' enter_pole requires right_text")
            if item.seat_for is None and item.enter_text is not None:
                raise StoryPackageError(f"item '{item.id}' enter_text requires seat_for")
            if item.seat_for is None and item.leave_text is not None:
                raise StoryPackageError(f"item '{item.id}' leave_text requires seat_for")
            if item.seat_for is None and item.right_text is not None:
                raise StoryPackageError(f"item '{item.id}' right_text requires seat_for")
            if item.enterable is True and not (
                schema.kind_is(item.kind, "container") or schema.kind_is(item.kind, "supporter")
            ):
                raise StoryPackageError(f"item '{item.id}' enterable requires a container or supporter kind")
        _validate_scene_placements(world, scenes, schema)
        _validate_incidental_declarations(world, scenes)
        pacing = PacingSource.model_validate(_yaml(root / "pacing.yaml"))
        routes_raw = _yaml(root / "storylet-routes.yaml")
        knowledge = KnowledgeCatalog.model_validate(_yaml(root / "knowledge.yaml"))
        handoffs_raw = _yaml(root / "handoffs.yaml")
        raw_deliveries = handoffs_raw.get("deliveries")
        if not isinstance(raw_deliveries, list):
            raise StoryPackageError("YAML handoffs.yaml must contain a deliveries list")
        deliveries = tuple(FactDelivery.model_validate(item) for item in raw_deliveries)
        connections = _load_connections(root)
        incidents_path = root / "incidents.yaml"
        if not incidents_path.exists():
            incidents = ()
        else:
            incidents_raw = _yaml(incidents_path)
            if not isinstance(incidents_raw, dict):
                raise StoryPackageError("YAML incidents.yaml must be a mapping")
            raw_incidents = incidents_raw.get("incidents")
            if not isinstance(raw_incidents, list):
                raise StoryPackageError("YAML incidents.yaml must contain an incidents list")
            incidents = tuple(Incident.model_validate(item) for item in raw_incidents)

        route_storylet_ids = {item["id"] for item in routes_raw["storylets"]}

        def event_source(item: dict[str, Any], *, resolution: bool) -> dict[str, Any]:
            activation = item.get("activation", {})
            realization_storylets = item.get("realization_storylets", ())
            if realization_storylets is None:
                realization_storylets = ()
            unknown_storylets = set(realization_storylets) - route_storylet_ids
            if unknown_storylets:
                event_kind = "resolution" if resolution else "bridge"
                raise StoryPackageError(
                    f"canonical {event_kind} event '{item['id']}' references unknown realization storylet(s): "
                    f"{sorted(unknown_storylets)}"
                )
            fallback_text = item.get("fallback_text")
            if resolution and (not isinstance(fallback_text, str) or not fallback_text.strip()):
                raise StoryPackageError(f"resolution event '{item['id']}' must have non-empty fallback_text")
            delivery_text = item.get("delivery_text")
            if delivery_text is not None and (not isinstance(delivery_text, str) or not delivery_text.strip()):
                event_kind = "resolution" if resolution else "bridge"
                raise StoryPackageError(f"canonical {event_kind} event '{item['id']}' delivery_text must not be empty")
            return {
                "id": item["id"],
                "scene_id": item["scene_id"],
                "activation": {
                    "all_facts_true": activation.get("all_facts_true", ()),
                    "any_of": activation.get("any_of", ()),
                    "at_least": activation.get("at_least", 0),
                },
                "operations": item["produces"],
                "realization_storylets": realization_storylets,
                "fallback_text": fallback_text,
                "delivery_text": delivery_text,
            }

        routes = StoryletRoutesSource.model_validate(
            {
                "story_id": routes_raw["story_id"],
                "canonical_scene_chain": routes_raw["contract"]["canonical_scene_chain"],
                "sole_ending_scene_id": routes_raw["contract"]["sole_ending_scene_id"],
                "storylets": tuple(
                    {
                        "id": item["id"],
                        "scene_id": item["scene_id"],
                        "title": item["title"],
                        "activation_conditions": item["activation"].get("conditions", ()),
                        "earliest_turn": item["activation"]["pacing"]["earliest_turn"],
                        "target_turn": item["activation"]["pacing"]["target_turn"],
                        "latest_turn": item["activation"]["pacing"]["latest_turn"],
                        "pressure_role": item["pressure_role"],
                        "realizations": item["realization_options"],
                    }
                    for item in routes_raw["storylets"]
                ),
                "bridge_events": tuple(
                    event_source(item, resolution=False) for item in routes_raw.get("canonical_bridge_events", ())
                ),
                "resolution_events": tuple(
                    event_source(item, resolution=True) for item in routes_raw.get("canonical_resolution_events", ())
                ),
            }
        )
    except (OSError, ValidationError) as exc:
        raise StoryPackageError(str(exc)) from exc
    genre_match = _GENRE.search(plot_text)
    package = StoryPackage(
        story_id=world.story_id,
        protagonist_id=world.protagonist_id,
        genre=genre_match.group("genre") if genre_match else "",
        characters=_parse_characters(plot_text, world),
        scenes=scenes,
        world=world,
        pacing=pacing,
        storylets=storylets,
        storylet_routes=routes,
        knowledge=knowledge,
        knowledge_indexes=_compile_knowledge_indexes(knowledge, world),
        deliveries=deliveries,
        incidents=incidents,
        connections=connections,
    )
    _validate_disclosure_guards(package)
    _validate_knowledge(package)
    _validate_entry_variants(package)
    _validate(package)
    _validate_authored_handoffs(package)
    _validate_not_yet_known(package)
    _validate_deliveries(package)
    _validate_incidents(package)
    _validate_connections(package)
    _validate_transition_trigger_sources(package)
    _validate_resolution_entry_guarantees(package)
    _validate_required_reveal_prerequisites(package)
    _validate_ending(package)
    return package


def _story_package_fingerprint(root: Path) -> str:
    digest = hashlib.sha256()
    list(root.iterdir())
    files = sorted(path for path in root.rglob("*") if path.is_file())
    for path in files:
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()


def _load_cached_story_package(
    root: Path,
    uncached: Callable[[Path, Mapping[str, Mapping[str, str]] | None], StoryPackage],
    *,
    namespace: str,
    cast: Mapping[str, Mapping[str, str]] | None = None,
) -> StoryPackage:
    """Load one package through the shared fingerprint cache."""

    resolved_root = root.resolve()
    try:
        if not resolved_root.is_dir():
            return uncached(root) if cast is None else uncached(root, cast)
        fingerprint = _story_package_fingerprint(resolved_root)
    except OSError:
        return uncached(root) if cast is None else uncached(root, cast)
    cast_key = json.dumps(cast, sort_keys=True, separators=(",", ":")) if cast is not None else ""
    key = (resolved_root, f"{namespace}:{fingerprint}:{cast_key}")
    cached = _STORY_PACKAGE_CACHE.get(key)
    if cached is not None:
        return cached
    package = uncached(root) if cast is None else uncached(root, cast)
    # The cache is safe because packages are frozen.
    if len(_STORY_PACKAGE_CACHE) >= 32:
        oldest_key = next(iter(_STORY_PACKAGE_CACHE))
        _STORY_PACKAGE_CACHE.pop(oldest_key)
    _STORY_PACKAGE_CACHE[key] = package
    return package


def load_story_package(root: Path, cast: Mapping[str, Mapping[str, str]] | None = None) -> StoryPackage:
    """Load one package directory, dispatching compiled ownership when declared."""

    return _load_cached_story_package(root, _load_story_package_uncached, namespace="dispatch", cast=cast)


def load_legacy_story_package(root: Path) -> StoryPackage:
    """Load only the legacy files in one package directory."""

    return _load_cached_story_package(root, _load_legacy_story_package_uncached, namespace="legacy")
