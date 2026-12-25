"""The storygame adapter for the story-agnostic worldkeeper library."""

import logging
import weakref
from dataclasses import dataclass

from worldkeeper import IncidentalPolicy, PropTemplate, World, WorldSchema

from storygame.runtime.facts import Fact, FactStore
from storygame.story_package.models import ItemPlacement, StoryPackage, WorldEffect
from storygame.story_package.world_schema import world_source_schema_data

WORLD_EFFECTS_APPLIED = "world_effects_applied"
_WORLD_SCHEMA_CACHE: dict[int, tuple[weakref.ReferenceType[StoryPackage], WorldSchema]] = {}


@dataclass(frozen=True)
class WorldEffectRefusal:
    fact_id: str
    effect: dict
    reason: str


@dataclass(frozen=True)
class ScenePlacementRefusal:
    scene_id: str
    item_id: str
    parent_id: str
    reason: str


def world_schema_data(package: StoryPackage) -> dict:
    return world_source_schema_data(package.world)


def _discard_world_schema(reference: weakref.ReferenceType[StoryPackage], package_id: int) -> None:
    cached = _WORLD_SCHEMA_CACHE.get(package_id)
    if cached is not None and cached[0] is reference:
        del _WORLD_SCHEMA_CACHE[package_id]


def world_schema_for(package: StoryPackage) -> WorldSchema:
    """Return the schema cached for this package object."""

    package_id = id(package)
    cached = _WORLD_SCHEMA_CACHE.get(package_id)
    if cached is not None and cached[0]() is package:
        return cached[1]
    schema = WorldSchema.from_data(world_schema_data(package))
    try:
        reference = weakref.ref(package, lambda ref: _discard_world_schema(ref, package_id))
    except TypeError:
        return schema
    _WORLD_SCHEMA_CACHE[package_id] = (reference, schema)
    return schema


def incidental_policy_for(package: StoryPackage) -> IncidentalPolicy | None:
    """Adapt package-owned incidental declarations to worldkeeper policy data."""
    props = {prop.id: prop for prop in package.world.props}
    templates = {
        scene.metadata.scene_id: tuple(
            PropTemplate(
                props[prop_id].name,
                tuple(props[prop_id].parents),
                props[prop_id].fixed,
                {facet: tuple(values) for facet, values in props[prop_id].facets.items()},
            )
            for prop_id in scene.metadata.prop_pool
        )
        for scene in package.scenes
        if scene.metadata.prop_pool
    }
    palettes = {
        item.id: {facet: tuple(values) for facet, values in item.facets.items()}
        for item in package.world.items
        if item.facets
    }
    authored = {item.id: dict(item.authored_facets) for item in package.world.items if item.authored_facets}
    if not package.world.props and not palettes and not authored:
        return None
    return IncidentalPolicy(templates=templates, palettes=palettes, authored=authored)


def world_for(package: StoryPackage, facts: FactStore) -> World:
    return World(world_schema_for(package), facts, make_fact=Fact)


def _true(facts: FactStore, fact_id: str) -> bool:
    return any(str(fact.value).lower() == "true" for fact in facts.matching(fact_id, "story"))


def closed_place_ids(package: StoryPackage, facts: FactStore) -> frozenset[str]:
    """Return authored places whose closing story fact is true."""
    return frozenset(
        location.id
        for location in package.world.locations
        if location.closes_when is not None and _true(facts, location.closes_when)
    )


def passage_blockers(package: StoryPackage, facts: FactStore) -> frozenset[str]:
    """Return characters and groups currently stopping passage."""
    return frozenset(
        entity.id
        for entity in (*package.world.npcs, *package.world.groups)
        if entity.blocks_passage
        or (entity.blocks_passage_when is not None and _true(facts, entity.blocks_passage_when))
    )


def reached_through_map(package: StoryPackage) -> dict[str, str]:
    """Return authored places and the places they are reached through."""
    return {
        location.id: location.reached_through
        for location in package.world.locations
        if location.reached_through is not None
    }


def ground_root(package: StoryPackage, facts: FactStore, scene_id: str) -> str:
    """Return the scene-grounded area used for travel discovery."""
    scene = next(scene for scene in package.scenes if scene.metadata.scene_id == scene_id)
    metadata = scene.metadata
    location_id = metadata.location_id
    protagonist_id = package.world.protagonist_id
    placement = metadata.character_placements.get(protagonist_id)
    if placement is None:
        placement = metadata.item_placements.get(protagonist_id)
    placed_id = placement.parent if hasattr(placement, "parent") else placement
    if placed_id is None:
        return location_id
    common = world_for(package, facts).smallest_common_area(location_id, placed_id)
    return common or location_id


def route_states(package: StoryPackage, facts: FactStore) -> tuple[tuple[str, str, str], ...]:
    """Return package connections with their current access state."""
    return tuple(
        (
            connection.from_place_id,
            connection.to_place_id,
            "free"
            if connection.access_fact_id is None
            else ("open" if _true(facts, connection.access_fact_id) else "shut"),
        )
        for connection in package.connections
    )


def reachable_places_for_scene(
    package: StoryPackage, facts: FactStore, scene_id: str, mover_id: str | None = None
) -> tuple[frozenset[str], frozenset[str]]:
    """Return reachable and shut areas from a scene's post-placement ground."""
    protagonist_id = package.world.protagonist_id
    return world_for(package, facts).reachable_areas(
        ground_root(package, facts, scene_id),
        route_states(package, facts),
        mover_id or protagonist_id,
        closed=closed_place_ids(package, facts),
    )


def display_name(package: StoryPackage, facts: FactStore, world: World, entity_id: str) -> str:
    """Return the name currently available to the player for an entity."""
    if world.is_a(entity_id, "character"):
        npc = next((entity for entity in package.world.npcs if entity.id == entity_id), None)
        if npc and npc.unnamed_label and npc.named_by and not _true(facts, npc.named_by):
            return npc.unnamed_label
    return world.name(entity_id)


def _marker_exists(facts: FactStore, fact_id: str) -> bool:
    return any(fact.object == fact_id for fact in facts.matching(WORLD_EFFECTS_APPLIED, "story"))


def pending_world_effects(package: StoryPackage, facts: FactStore) -> tuple[str, ...]:
    return tuple(
        fact_id
        for fact_id in package.world.facts
        if fact_id in package.world.fact_effects and _true(facts, fact_id) and not _marker_exists(facts, fact_id)
    )


def _effect_dict(effect: WorldEffect) -> dict:
    if effect.move is not None:
        result = {"move": effect.move, "parent": effect.parent, "under": effect.under, "text": effect.text}
    elif effect.reveal is not None:
        result = {"reveal": effect.reveal}
    elif effect.accompany is not None:
        result = {"accompany": effect.accompany, "with": effect.with_}
    else:
        result = {"set_axis": effect.set_axis, "value": effect.value}
    return result


def apply_world_effects(package: StoryPackage, facts: FactStore) -> tuple[WorldEffectRefusal, ...]:
    world = world_for(package, facts)
    refusals = []
    for fact_id in pending_world_effects(package, facts):
        for effect in package.world.fact_effects[fact_id]:
            effect_dict = _effect_dict(effect)
            result = world.apply_effects([effect_dict])[0]
            if not result.ok:
                refusal = WorldEffectRefusal(fact_id, effect_dict, result.reason)
                refusals.append(refusal)
                logging.getLogger(__name__).warning("world effect refused: %s", refusal)
        facts.assert_fact(Fact(predicate=WORLD_EFFECTS_APPLIED, subject="story", object=fact_id, value=None))
    return tuple(refusals)


def apply_scene_placements(package: StoryPackage, facts: FactStore, scene_id: str) -> tuple[ScenePlacementRefusal, ...]:
    world = world_for(package, facts)
    scene = next(scene for scene in package.scenes if scene.metadata.scene_id == scene_id)
    refusals = []
    result = world.place(package.world.protagonist_id, scene.metadata.location_id)
    if not result.ok:
        refusal = ScenePlacementRefusal(
            scene_id, package.world.protagonist_id, scene.metadata.location_id, result.reason
        )
        refusals.append(refusal)
        logging.getLogger(__name__).warning("scene placement refused: %s", refusal)
    for group_id, placement in scene.metadata.character_placements.items():
        if group_id not in {group.id for group in package.world.groups}:
            continue
        result = world.place(group_id, placement.parent, text=placement.text)
        if not result.ok:
            refusal = ScenePlacementRefusal(scene_id, group_id, placement.parent, result.reason)
            refusals.append(refusal)
            logging.getLogger(__name__).warning("scene placement refused: %s", refusal)
    for item_id, placement in scene.metadata.item_placements.items():
        if not isinstance(placement, ItemPlacement) or placement.parent is None:
            continue
        result = world.place(
            item_id,
            placement.parent,
            text=placement.text,
            under=placement.under,
            part_of=placement.part_of,
        )
        if not result.ok:
            refusal = ScenePlacementRefusal(scene_id, item_id, placement.parent, result.reason)
            refusals.append(refusal)
            logging.getLogger(__name__).warning("scene placement refused: %s", refusal)
    for character_id, placement in scene.metadata.character_placements.items():
        if character_id in {group.id for group in package.world.groups}:
            continue
        result = world.place(character_id, placement.parent, text=placement.text)
        if not result.ok:
            refusal = ScenePlacementRefusal(scene_id, character_id, placement.parent, result.reason)
            refusals.append(refusal)
            logging.getLogger(__name__).warning("scene placement refused: %s", refusal)
    for companion_id in world.companions(package.world.protagonist_id):
        result = world.clear_companion(companion_id)
        if not result.ok:
            refusal = ScenePlacementRefusal(scene_id, companion_id, world.parent(companion_id) or "", result.reason)
            refusals.append(refusal)
            logging.getLogger(__name__).warning("scene companion refused: %s", refusal)
    for companion_id in scene.metadata.companions:
        if companion_id not in scene.metadata.character_placements:
            parent_id = world.parent(package.world.protagonist_id)
            if parent_id is not None:
                result = world.place(companion_id, parent_id)
                if not result.ok:
                    refusal = ScenePlacementRefusal(scene_id, companion_id, parent_id, result.reason)
                    refusals.append(refusal)
                    logging.getLogger(__name__).warning("scene placement refused: %s", refusal)
        result = world.set_companion(companion_id, package.world.protagonist_id)
        if not result.ok:
            refusal = ScenePlacementRefusal(scene_id, companion_id, package.world.protagonist_id, result.reason)
            refusals.append(refusal)
            logging.getLogger(__name__).warning("scene companion refused: %s", refusal)
    if scene_id != package.scenes[0].metadata.scene_id:
        reachable, shut = reachable_places_for_scene(package, facts, scene_id)
        roots = (*scene.metadata.mentioned_item_ids, *world.committed_entity_ids())
        world.retire_things(roots, (*reachable, *shut))
    return tuple(refusals)
