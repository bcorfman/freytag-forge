"""Tracking of plain facts about named scene things, shared by the runtime and the bench."""

# ruff: noqa: E501, E701, E702
from __future__ import annotations

import copy
import dataclasses
import re
from urllib.error import HTTPError, URLError

from worldkeeper import MemoryBackend, World, WorldSchema

from storygame.runtime.character_names import short_name
from storygame.runtime.cloudflare import CloudflareTurnProvider, NarrationProviderError
from storygame.runtime.facts import Fact
from storygame.runtime.knowledge import entity_is_protected, scoped_alias_entity_ids
from storygame.runtime.observation import ObservationContext, ObservationRequest, build_observation_context
from storygame.runtime.observation_preview import CallMemo
from storygame.runtime.opening_check import OPENING_KIND
from storygame.runtime.reference_binding import (
    REFERENCE_RULES,
    build_reference_request,
    reference_prompt_section,
    unresolved_reference,
    validate_reference_reply,
)
from storygame.runtime.reference_resolution import resolved_reference_names
from storygame.runtime.reveal_eligibility import together_or_unplaced
from storygame.runtime.seating import _command_names_thing
from storygame.runtime.validation import ProgressionValidator
from storygame.runtime.world_model import (
    _true,
    apply_scene_placements,
    apply_world_effects,
    incidental_policy_for,
)
from storygame.story_package.models import ItemPlacement, item_placement_is_visible, placement_text
from storygame.story_package.world_schema import world_source_schema_data

_FIXED_MARKERS = {
    "carry_away": " It is fixed in place. It cannot be picked up or carried away. If the player tries, the attempt fails.",
    "anywhere": " It is fixed in place. It cannot be picked up, carried, pushed, or put anywhere else. If the player tries, the attempt fails.",
    "stays": " It is fixed in place. It always stays exactly where it is. If the player tries to take it anywhere, the attempt fails.",
}


def fixed_marker_variant(value):
    if value is False or value is None:
        return None
    if value is True:
        return "carry_away"
    if isinstance(value, str) and value in _FIXED_MARKERS:
        return value
    names = ", ".join(_FIXED_MARKERS)
    raise ValueError(f"item_facts mark_fixed must be a boolean or one of: {names}")


def _resolve_refer(name: str, tracked) -> str | None:
    names = list(tracked)
    if name in names:
        return name

    wanted = _normalize_refer(name)
    exact = [item for item in names if _normalize_refer(item) == wanted]
    if len(exact) == 1:
        return exact[0]
    suffix = [item for item in names if _normalize_refer(item).endswith(" " + wanted)]
    return suffix[0] if len(suffix) == 1 else None


def _normalize_refer(value: str) -> str:
    value = value.strip().lower().rstrip(".,;:!? ").strip()
    for article in ("the", "my", "a", "an"):
        if value.startswith(article + " "):
            return value[len(article) + 1 :]
    return value


def _protagonist_name(package) -> str | None:
    npc = next((entity for entity in package.world.npcs if entity.id == package.protagonist_id), None)
    return short_name(npc) if npc else None


def _character_label(facts, npc, name, *, shortest=False):
    if npc and npc.unnamed_label and npc.named_by and not _true(facts, npc.named_by):
        return npc.unnamed_label
    if shortest:
        return short_name(npc) if npc else name
    return npc.aliases[0] if npc and npc.aliases else name


def declared_axes_for_world(world, names):
    """Return declared pole pairs for the named things that have axes."""

    axes = {}
    for name in names:
        entity_id = world.resolve(name)
        if entity_id is None:
            continue
        definitions = world.axis_definitions(entity_id)
        if definitions:
            axes[name] = [list(definition["poles"]) for definition in definitions]
    return axes


def declared_axes_for_package(package, names, state_axes=None):
    """Resolve old record names against package and variation axis definitions."""

    world = World(_schema_for(package, state_axes or {}), MemoryBackend(), make_fact=Fact)
    return declared_axes_for_world(world, names)


def _schema_for(package, axes=None, facts=None):
    data = copy.deepcopy(world_source_schema_data(package.world))
    entities = {entity["id"]: entity for entity in data["entities"]}
    for npc in package.world.npcs:
        if npc.unnamed_label:
            entities[npc.id].setdefault("aliases", []).append(npc.unnamed_label)
    if axes:
        resolver = World(WorldSchema.from_data(data), facts or MemoryBackend(), make_fact=Fact)
        for name, poles in axes.items():
            entity_id = resolver.resolve(name)
            if entity_id is None:
                raise ValueError(f"item_facts state_axes names an unknown thing {name!r}")
            entity = next((item for item in data["entities"] if item["id"] == entity_id), None)
            pole_names = list(poles)
            if entity is None:
                entity = {"id": entity_id, "name": resolver.name(entity_id), "kind": "thing"}
                data["entities"].append(entity)
            if entity.get("openable"):
                if {pole.casefold() for pole in pole_names} != {"open", "closed"}:
                    raise ValueError(f"item_facts axis for {name!r} must use open and closed")
            else:
                package_axes = entity.setdefault("axes", [])
                matching = next(
                    (
                        axis
                        for axis in package_axes
                        if {pole.casefold() for pole in axis["poles"]} == {pole.casefold() for pole in pole_names}
                    ),
                    None,
                )
                if matching is None and package_axes:
                    raise ValueError(f"item_facts axis for {name!r} conflicts with its package axis")
                aliases = (
                    {
                        alias: next(pole for pole in matching["poles"] if pole.casefold() == pole_name.casefold())
                        for pole_name, alias_list in poles.items()
                        for alias in alias_list
                    }
                    if matching
                    else {alias: pole for pole, aliases in poles.items() for alias in aliases}
                )
                if matching:
                    matching["aliases"].update(aliases)
                else:
                    package_axes.append({"poles": pole_names, "aliases": aliases, "initial": pole_names[0]})
    return WorldSchema.from_data(data)


def _view(package, facts, axes=None, schema=None, *, structural=False):
    world = World(schema or _schema_for(package, axes), facts, make_fact=Fact)

    def person_label(npc, name):
        return _character_label(facts, npc, name)

    ids = []
    for entity_id in world.entity_ids():
        if (
            entity_id == package.world.protagonist_id
            or not world.is_a(entity_id, "area")
            and not world.is_a(entity_id, "character")
            and (world.is_visible(entity_id) or world.is_shut_away(entity_id))
            and (world.parent(entity_id) or world.unplaced_name(entity_id))
        ):
            ids.append(entity_id)
    result = {}
    for entity_id in ids:
        name = world.name(entity_id)
        if world.is_a(entity_id, "character"):
            npc = next((e for e in package.world.npcs if e.id == entity_id), None)
            name = person_label(npc, name)
        parent = world.parent(entity_id)
        if structural:
            place = world.unplaced_name(entity_id)
            if parent:
                place = world.name(parent)
                if world.is_a(parent, "character"):
                    npc = next((e for e in package.world.npcs if e.id == parent), None)
                    place = person_label(npc, place)
        else:
            place = world.place_label(entity_id)
            if parent and world.is_a(parent, "character"):
                npc = next((e for e in package.world.npcs if e.id == parent), None)
                place = person_label(npc, world.name(parent))
        conditions = (
            []
            if entity_id == package.world.protagonist_id
            else list(world.axis_values(entity_id).values()) + list(world.conditions(entity_id))
        )
        result[name] = {"place": place, "condition": conditions}
    return copy.deepcopy(result)


def _package_seed(package, state, scene_id):
    scene = next((item for item in package.scenes if item.metadata.scene_id == scene_id), None)
    if scene is None:
        raise ValueError(f"scene {scene_id} is not in package {package.story_id}")
    facts = state.facts.clone()
    # package_seed is a read-only projection for the requested scene.  Apply
    # that scene's authored placements to the clone even when the supplied
    # runtime state is already bootstrapped in another scene.
    apply_scene_placements(package, facts, scene_id)
    world = World(_schema_for(package), facts, make_fact=Fact)
    world.seed()
    apply_world_effects(package, facts)
    for item_id, placement in scene.metadata.item_placements.items():
        if getattr(placement, "parent", None) is None and item_placement_is_visible(placement, facts):
            text = placement_text(placement)
            if text is not None and world.exists(item_id):
                world.set_unplaced(item_id, text)
    issues = []
    unconsumed = []
    return _view(package, facts), issues, unconsumed


def package_seed(package, state, scene_id):
    things, issues, _ = _package_seed(package, state, scene_id)
    return things, issues


_SINGLE_CALL_RULES = (
    "Every time your story moves or changes a thing, or puts a new thing in a place, add that thing to item_facts. Use where it is when the story ends.",
    'Give only what changed. For "place", give the name of the person, thing, or place that has it now. Use "condition" for up to two short phrases.',
    'Example: if {protagonist} picks up a lantern and lights it, the lantern is {{"place": "{protagonist}", "condition": ["lit"]}}.',
    'If a thing is under something, add "under": true, like {{"place": "table", "under": true}}.',
)

START_PLACE_RULE_TEMPLATE = (
    "{protagonist} starts this turn at the place PLAYER gives. Do not have {protagonist} walk there again."
)


def _single_call_rules(protagonist_name, *, drop_rules=frozenset(), held_by=False):
    protagonist = protagonist_name or "Sam"
    place_rule = _SINGLE_CALL_RULES[1]
    example_rule = _SINGLE_CALL_RULES[2]
    if held_by:
        place_rule = (
            'Give only what changed. For "place", give the name of the thing or place where it is now. '
            'If a person holds it, give "held_by" with that person\'s name. '
            'Use "condition" for up to two short phrases.'
        )
        example_rule = (
            "Example: if {protagonist} picks up a lantern and lights it, the lantern is "
            '{{"held_by": "{protagonist}", "condition": ["lit"]}}.'
        )
    selected_rules = (_SINGLE_CALL_RULES[0], place_rule, example_rule, *_SINGLE_CALL_RULES[3:])
    rules = tuple(
        rule.format(protagonist=protagonist)
        for index, rule in enumerate(selected_rules)
        if _SINGLE_CALL_RULES[index] not in drop_rules
    )
    if protagonist_name:
        return rules[:1] + (
            f"When {protagonist_name} goes to a new place, add {protagonist_name} to item_facts with the place where {protagonist_name} is when the story ends.",
            *rules[1:],
        )
    return rules


_MATCH_SYSTEM = 'You match names in a story game. COMMAND is what the player typed. PLAYER CHARACTER is who the player plays. THINGS lists the names the game keeps track of, some with the place they are now. NEW NAMES lists names the storyteller used. Return only JSON like {"refers": ["name"], "same_as": {"new name": "name"}, "kind": {"new name": "thing"}}. In refers, list each name from THINGS that the command talks about, even when the command uses other words, like "the old lamp" for "Grandma\'s lamp". List only the things the command itself names or points to. Do not list a thing because it is nearby. Do not list a thing because someone holds it. For "Ask the cook who took the key." list only the cook and the key. In same_as, give each name in NEW NAMES the name from THINGS that is the very same object, or "new" if it is a different object. A thing that is in, on or under another thing is a different object, like a key in a box. If a new name is a spot in a place from THINGS, like "the corner of the kitchen" for kitchen, give that place. A plain word like "corridor", "hall" or "room" is a spot in the place where PLAYER CHARACTER is now, so give that place. If a new name is a place that is not in THINGS and is not a spot in a place from THINGS, give "new". Give a person the name of someone in THINGS only when it is that same person. A guard or a prisoner who is not in THINGS is "new". Copy names from THINGS exactly. In kind, give one word for each name you called "new". Say "place" for a room, hall or other spot a person can walk into. Say "person" for one person. Say "group" for a group of people, like "prisoners". Say "thing" for anything else, like a box or a console.'
_SECOND_CALL_SYSTEM = 'You keep track of things in a story. Read THINGS, PLAYER and STORY. Return only JSON like {"item_facts": {"thing": {"place": "name", "condition": ["phrase"]}}}. List only the things in THINGS that STORY changed. For each one, give the name of who or what has it now and up to two short condition phrases. Example: if Sam picks up the lantern from the table and lights it, the lantern is {"place": "Sam", "condition": ["lit"]}. If STORY changed nothing, return {"item_facts": {}}.'


class ItemFactsProvider(CloudflareTurnProvider):
    allowed_reply_keys = CloudflareTurnProvider.allowed_reply_keys | {"item_facts", "embellishments"}
    opening_things_fact: bool = False

    def __init__(
        self,
        *,
        item_facts,
        mode,
        state_axes=None,
        seed_issues=None,
        seed_from_package=False,
        drop_rules=(),
        held_by=True,
        mark_fixed=False,
        opening_things_fact: bool = False,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.item_facts_seed_names = tuple(item_facts)
        self.item_facts_mode = mode
        self.item_facts_seed_issues = list(seed_issues or [])
        self.state_axes = copy.deepcopy(state_axes or {})
        self.seed_from_package = seed_from_package
        self.drop_rules = frozenset(drop_rules)
        self.held_by = held_by
        self.mark_fixed = mark_fixed
        self.mark_fixed_variant = fixed_marker_variant(mark_fixed)
        self.opening_things_fact = opening_things_fact
        self._pending_item_facts = None
        self._pending_item_facts_present = False
        self._pending_embellishments = None
        self._pending_embellishments_present = False
        self._held_item_facts = {}
        self._item_facts_issues = []
        self._changed_last_turn = set()
        self._selected_names = None
        self._referred_names = []
        self._referred_lines = []
        self._referred_person_ids = set()
        self._last_scene_seeded = None
        self._match_offered_names = set()
        self._schema_cache = {}
        self.prior_steps: tuple[str, ...] = ()
        self.pickup_ids: frozenset[str] = frozenset()
        self.prior_notice_steps: tuple[str, ...] = ()
        self.command_consumed = False
        self.observation_request: ObservationRequest | None = None
        self.observe_automatically: bool = True
        self.last_turn_engine_text = False
        self._last_item_facts_unplaced = []
        self._last_item_facts_refused = []
        self._fact_effect_snapshot = None
        self._last_item_facts_match = {
            "match_call": False,
            "match_raw": None,
            "match_issues": [],
            "resolutions": {},
            "place_resolutions": {},
            "engine_resolutions": {},
            "mapping_checks": [],
        }
        self.item_facts_match_calls = 0
        self.item_facts_axis_fixes = 0
        self.item_facts_lifted = 0
        self.item_facts_reply_keys = {"place": 0, "contents": 0, "under": 0}
        self.item_facts_call_memo: CallMemo | None = None
        self._ensure_hand_seeds(item_facts)
        self._ensure_scene_seeded()

    @property
    def item_facts(self):
        self._ensure_scene_seeded()
        return _view(self.state.package, self.state.facts, schema=self._schema())

    @classmethod
    def from_environment(
        cls,
        state,
        *,
        prompt_variant=None,
        item_facts,
        mode,
        state_axes=None,
        seed_issues=None,
        seed_from_package=False,
        drop_rules=(),
        held_by=True,
        mark_fixed=False,
        opening_things_fact: bool = False,
    ):
        base = CloudflareTurnProvider.from_environment(state, prompt_variant=prompt_variant)
        return cls(
            worker_url=base.worker_url,
            token=base.token,
            state=state,
            projector=base.projector,
            semantic_ask=base.semantic_ask,
            prompt_variant=prompt_variant,
            item_facts=item_facts,
            mode=mode,
            state_axes=state_axes,
            seed_issues=seed_issues,
            seed_from_package=seed_from_package,
            drop_rules=drop_rules,
            held_by=held_by,
            mark_fixed=mark_fixed,
            opening_things_fact=opening_things_fact,
        )

    def _world(self, *, axes=None):
        # RuntimeState can receive authored world-effect facts when the engine
        # advances a turn.  Apply those effects before rendering or resolving so
        # the view reflects the same world that the engine has just committed.
        apply_world_effects(self.state.package, self.state.facts)
        selected_axes = self.state_axes if axes is None else axes
        return World(self._schema(selected_axes), self.state.facts, make_fact=Fact)

    def _schema(self, axes=None):
        selected_axes = self.state_axes if axes is None else axes
        key = repr(selected_axes)
        if key not in self._schema_cache:
            self._schema_cache[key] = _schema_for(self.state.package, selected_axes, self.state.facts)
        return self._schema_cache[key]

    def _ensure_hand_seeds(self, seeds):
        world = self._world(axes={})
        for name, entry in seeds.items():
            if world.resolve(name):
                raise ValueError("item_facts seed names clash with package things")
            created = world.create(name)
            if not created.ok:
                raise ValueError(created.reason)
            world.set_unplaced(created.id, str(entry["place"]).strip()[:80])
            world.set_conditions(created.id, list(entry["condition"]))

    def _ensure_scene_seeded(self):
        scene_id = self.state.current_scene_id
        world = self._world()
        for name, poles in self.state_axes.items():
            entity_id = world.resolve(name)
            if entity_id is None or world.is_openable(entity_id):
                continue
            initial = next(iter(poles), None)
            definitions = world.axis_definitions(entity_id)
            if (
                initial is not None
                and any(initial in definition["poles"] for definition in definitions)
                and not any(definition["name"] in world.axis_values(entity_id) for definition in definitions)
            ):
                world.set_axis(entity_id, initial)
        if self._last_scene_seeded == scene_id:
            return
        _, issues, _ = _package_seed(self.state.package, self.state, scene_id)
        self.item_facts_seed_issues.extend(issues)
        self._last_scene_seeded = scene_id

    def _axis_match_id(self, world, entity_id, text):
        query = text.strip().casefold()
        for axis in world.axis_definitions(entity_id):
            for pole in axis["poles"]:
                if pole.casefold() == query:
                    return pole
            for alias, pole in axis["aliases"].items():
                if alias.casefold() == query:
                    return pole
        for name, poles in self.state_axes.items():
            if world.resolve(name) == entity_id:
                for pole, aliases in poles.items():
                    if query == pole.casefold() or query in {alias.casefold() for alias in aliases}:
                        return pole
        return None

    def _axis_match(self, name, text):
        world = self._world()
        entity_id = world.resolve(name)
        return self._axis_match_id(world, entity_id, text) if entity_id else None

    def _object_place_rule(self):
        return "Each thing starts at the place THINGS gives it."

    @staticmethod
    def _state_text(world, entity_id, *, narration, skip_axis=None):
        if not entity_id:
            return ""
        if world.is_a(entity_id, "character"):
            axes = world.declared_axes(entity_id)
        else:
            axes = world.axis_definitions(entity_id)
        axis_values = world.axis_values(entity_id)
        text = ""
        for axis in axes:
            if axis["name"] == skip_axis:
                continue
            current = axis_values.get(axis["name"])
            if not current:
                continue
            other = next(pole for pole in axis["poles"] if pole != current)
            if narration:
                text += f' State: {current}. If it changes, give "state": "{other}".'
            else:
                text += f" State: {current}. It can be: {other}."
        return text

    def _prepare_turn_visibility(self):
        super()._prepare_turn_visibility()
        self._ensure_scene_seeded()

    def _things_block(self, *, narration=False):
        names = self._thing_names()
        world = self._world()
        context = self._observation_context(world)
        observation_lines = []
        if context is not None:
            listed_names = set(names)
            for thing in context.visible_things:
                if thing.name in listed_names:
                    continue
                observation_lines.append(self._observation_thing_line(thing))
                listed_names.add(thing.name)
        protagonist_id = self.state.package.world.protagonist_id
        automatic_people = []
        if narration:
            excluded_people = set(self._referred_person_ids)
            excluded_people.update(entity_id for name in names if (entity_id := world.resolve(name)) is not None)
            if context is not None:
                excluded_people.update(
                    entity_id
                    for thing in context.visible_things
                    if (entity_id := world.resolve(thing.name)) is not None
                )
            npc_ids = {npc.id for npc in self.state.package.world.npcs}
            for entity_id in world.people_alongside(protagonist_id):
                if entity_id in npc_ids and entity_id not in excluded_people:
                    automatic_people.append(self._person_line(world, entity_id, narration=False))
        lines = (
            ["THINGS:"]
            if names or observation_lines or automatic_people or (narration and self._referred_lines)
            else []
        )
        protagonist_index = None
        for name in names:
            facts = self.item_facts[name]
            line = f"- {name}."
            place = facts["place"]
            entity_id = world.resolve(name)
            if place:
                parent_id = world.parent(entity_id) if entity_id else None
                label = "Held by" if self.held_by and parent_id and world.is_a(parent_id, "character") else "Place"
                line += f" {label}: {place.strip()}."
            if (
                narration
                and name in self._referred_names
                and entity_id
                and (description := world.description(entity_id))
            ):
                line += f" Description: {description}"
            if (
                self.opening_things_fact
                and narration
                and name in self._referred_names
                and entity_id
                and world.is_declared_a(entity_id, "opening")
            ):
                line += " It has no open or closed state and nothing inside."
            if facts["condition"]:
                axis_values = world.axis_values(entity_id) if entity_id else {}
                request = self.observation_request
                skip_open = request is not None and request.engine_opened and entity_id == request.focus
                line += self._state_text(
                    world,
                    entity_id,
                    narration=narration and name in self._referred_names,
                    skip_axis="open" if skip_open else None,
                )
                rendered = [condition for condition in facts["condition"] if condition not in axis_values.values()]
                if rendered:
                    line += f" Condition: {', '.join(rendered)}."
            if (
                self.mark_fixed_variant is not None
                and narration
                and entity_id
                and not world.is_a(entity_id, "area")
                and world.is_declared_fixed(entity_id)
            ):
                line += _FIXED_MARKERS[self.mark_fixed_variant]
            if narration and entity_id and world.is_a(entity_id, "group") and name in self._referred_names:
                members = [
                    member_id
                    for member_id in world.members(entity_id)
                    if member_id != self.state.package.world.protagonist_id
                ]
                line += " This is a group of people."
                if members:
                    member_names = [self._entity_label(world, member_id) for member_id in members]
                    if len(member_names) == 1:
                        answer = member_names[0]
                    elif len(member_names) == 2:
                        answer = f"{member_names[0]} or {member_names[1]}"
                    else:
                        answer = f"{', '.join(member_names[:-1])} or {member_names[-1]}"
                    line += f" If the player talks to them, {answer} answers."
                else:
                    line += " If the player talks to them, they say nothing."
            if narration and entity_id == protagonist_id:
                companions = tuple(
                    companion_id
                    for companion_id in world.companions(protagonist_id)
                    if world.alongside(protagonist_id, companion_id)
                )
                if companions:
                    labels = ", ".join(self._referred_entity_label(world, member_id) for member_id in companions)
                    line += f" With {name}: {labels}."
                protagonist_index = len(lines)
            lines.append(line)
        if automatic_people:
            insert_at = protagonist_index + 1 if protagonist_index is not None else len(lines)
            lines[insert_at:insert_at] = automatic_people
        lines.extend(observation_lines)
        if narration and self._referred_lines:
            insert_at = (
                protagonist_index + 1 + len(automatic_people) + len(observation_lines)
                if protagonist_index is not None
                else len(lines)
            )
            lines[insert_at:insert_at] = self._referred_lines
        return "\n".join(lines)

    def _thing_names(self):
        names = list(self._selected_names if self._selected_names is not None else self.dependency_names())
        world = self._world()

        def keep_observation_name(name):
            if self.observation_request is None:
                return True
            entity_id = world.resolve(name)
            return entity_id is None or not entity_is_protected(self.state, entity_id)

        names = [name for name in names if keep_observation_name(name)]
        selected_names = set(names)
        protagonist = _protagonist_name(self.state.package)
        if protagonist in self.item_facts and protagonist not in names:
            names.append(protagonist)
        index = 0
        while index < len(names):
            entity_id = world.resolve(names[index])
            if entity_id:
                for child_id in world.given_with(entity_id):
                    child_name = self._entity_label(world, child_id)
                    if child_name not in names and child_name in self.item_facts and keep_observation_name(child_name):
                        names.insert(index + 1, child_name)
                for seat_id in world.seats(entity_id):
                    seat_name = self._entity_label(world, seat_id)
                    if seat_name not in names and seat_name in self.item_facts and keep_observation_name(seat_name):
                        names.insert(index + 1, seat_name)
                parent_id = world.parent(entity_id)
                if parent_id and world.relation(entity_id) == "on":
                    for seat_id in world.seats(parent_id):
                        seat_name = self._entity_label(world, seat_id)
                        if seat_name not in names and seat_name in self.item_facts and keep_observation_name(seat_name):
                            names.insert(index + 1, seat_name)
            index += 1
        scene = next(
            scene for scene in self.state.package.scenes if scene.metadata.scene_id == self.state.current_scene_id
        )
        protagonist_id = self.state.package.world.protagonist_id
        seat_id = world.parent(protagonist_id)
        seated = world.current_seat(protagonist_id) is not None
        if not getattr(self, "_example_player_input", ""):
            if self._selected_names is None:
                protagonist_area = world.area(protagonist_id)
                if protagonist_area is not None:
                    for entity_id in world.visible_area_contents(protagonist_area):
                        if entity_id == protagonist_id:
                            continue
                        name = self._entity_label(world, entity_id)
                        if name in self.item_facts and name not in names:
                            names.append(name)
            return names
        command = self._example_player_input
        literal_names = {
            name.casefold()
            for name in names
            if (entity_id := world.resolve(name)) is not None and _command_names_thing(command, world.names(entity_id))
        }
        resolved_names = {name.casefold() for name in resolved_reference_names(self.state, command)}

        def keep_name(name):
            return (
                name == protagonist
                or name.casefold() in literal_names
                or name.casefold() in resolved_names
                or (
                    (entity_id := world.resolve(name)) is not None
                    and (
                        world.holder(entity_id) == protagonist_id
                        or together_or_unplaced(world, protagonist_id, entity_id)
                    )
                )
            )

        if not seated and together_or_unplaced(world, protagonist_id, scene.metadata.location_id):
            dependencies = set(self.dependency_names())
            return [
                name
                for name in names
                if name in dependencies
                or (name in selected_names and name not in self._referred_names)
                or keep_name(name)
            ]
        return [name for name in names if keep_name(name)]

    def _select_protagonist(self):
        if self._selected_names is not None:
            protagonist = _protagonist_name(self.state.package)
            if protagonist in self.item_facts and protagonist not in self._selected_names:
                self._selected_names.append(protagonist)

    def _player_lines(self, user):
        if self.observation_request is None:
            lines = super()._player_lines(user)
            if self.command_consumed:
                lines = [f"Just before this: {' '.join(self.prior_steps)}"] if self.prior_steps else []
            elif self.prior_steps and lines:
                lines.insert(0, f"Just before this: {' '.join(self.prior_steps)}")
            if self.recent_cue_referent_owner and lines and not self.command_consumed:
                lines[-1] = f"{lines[-1]} (meaning the {self.recent_cue_referent_owner})"
        else:
            completed_actions = self._observation_completed_actions()
            lines = (
                []
                if self.observation_request.kind == "enter" and completed_actions
                else [self.observation_request.action]
            )
            if completed_actions:
                lines.append(f"Already done: {' '.join(completed_actions)}")
        if not lines or "scene_setting" not in user:
            return lines
        player_lines = []
        world = self._world()
        for name in self._thing_names():
            place = self.item_facts[name]["place"]
            if not place:
                continue
            entity_id = world.resolve(name)
            parent_id = world.parent(entity_id) if entity_id else None
            label = "Held by" if self.held_by and parent_id and world.is_a(parent_id, "character") else "Place"
            player_lines.append(f"{name}. {label}: {place.strip()}.")
        return player_lines + lines

    def _observation_completed_actions(self):
        notices = list(self.prior_notice_steps)
        completed_actions = []
        for step in self.prior_steps:
            try:
                notices.remove(step)
            except ValueError:
                completed_actions.append(step)
        return tuple(completed_actions)

    def _observation_context(self, world=None) -> ObservationContext | None:
        request = self.observation_request
        if request is None:
            return None
        current_world = world if world is not None else self._world()
        scene = next(
            scene for scene in self.state.package.scenes if scene.metadata.scene_id == self.state.current_scene_id
        )
        context = build_observation_context(
            current_world,
            self.state.package.world.protagonist_id,
            request,
            label=self._entity_label,
            completed_actions=self._observation_completed_actions(),
            scene_location_id=scene.metadata.location_id,
        )

        def keep_name(name: str) -> bool:
            entity_id = current_world.resolve(name)
            return entity_id is None or not entity_is_protected(self.state, entity_id)

        return dataclasses.replace(
            context,
            visible_things=tuple(thing for thing in context.visible_things if keep_name(thing.name)),
            contingent_things=tuple(thing for thing in context.contingent_things if keep_name(thing.name)),
            required=tuple(name for name in context.required if keep_name(name)),
        )

    def _required_observation_names(self, context: ObservationContext) -> tuple[str, ...]:
        """Keep only required things that the narrator still needs to describe."""

        handoff = self.authored_handoff
        if handoff is None or not handoff.delivery_text.strip():
            return context.required
        delivery_text = handoff.delivery_text.casefold()
        world = self._world()
        remaining = []
        for name in context.required:
            entity_id = world.resolve(name)
            names = world.names(entity_id) if entity_id is not None else (name,)
            if not any(re.search(rf"(?<!\w){re.escape(alias.casefold())}(?!\w)", delivery_text) for alias in names):
                remaining.append(name)
        return tuple(remaining)

    def _observation_thing_line(self, thing) -> str:
        if self.held_by and thing.holder:
            return f"- {thing.name}. Held by: {thing.holder}."
        if thing.place:
            return f"- {thing.name}. Place: {thing.place}."
        return f"- {thing.name}."

    def _observation_scope_is_empty(self, world, context: ObservationContext) -> bool:
        if not context.scope_complete or context.required:
            return False
        request = self.observation_request
        focus_id = request.focus if request is not None else None
        if not focus_id:
            return False
        for thing in context.visible_things:
            entity_id = world.resolve(thing.name)
            if world.contains(focus_id, entity_id):
                return False
        return True

    def _observation_underside_is_exhausted(self, world, context: ObservationContext) -> bool:
        if context is None:
            return False
        request = self.observation_request
        focus_id = request.focus if request is not None else None
        if not focus_id:
            return False
        scene = next(
            scene for scene in self.state.package.scenes if scene.metadata.scene_id == self.state.current_scene_id
        )
        authored_items = tuple(
            item_id
            for item_id, placement in scene.metadata.item_placements.items()
            if isinstance(placement, ItemPlacement) and placement.parent == focus_id and placement.under
        )
        if not authored_items:
            return False
        for item_id in authored_items:
            if world.parent(item_id) == focus_id and world.relation(item_id) == "under":
                return False
        return not world.under_contents(focus_id)

    def _section_user_prompt(self, user):
        rendered = super()._section_user_prompt(user)
        world = self._world()
        context = self._observation_context(world)
        constraints = []
        if context is not None and context.required:
            required = self._required_observation_names(context)
            if required:
                constraints.append(f"- Show these in your reply: {', '.join(required)}.")
        request = self.observation_request
        if (
            context is not None
            and request is not None
            and request.kind == "open"
            and context.contingent_things
            and any(thing.name not in context.required for thing in context.contingent_things)
        ):
            focus_name = world.name(request.focus)
            contingent_names = ", ".join(thing.name for thing in context.contingent_things)
            constraints.append(f"- If the {focus_name} opens, show what is inside it: {contingent_names}.")
        if context is not None and self._observation_scope_is_empty(world, context):
            focus_id = self.observation_request.focus
            name = world.name(focus_id)
            constraints.append(f"- Nothing is left in or under the {name}. Searching the {name} finds nothing.")
        if context is not None and self._observation_underside_is_exhausted(world, context):
            focus_id = self.observation_request.focus
            name = world.name(focus_id)
            constraints.append(f"- Nothing else is under the {name}. Searching under the {name} finds nothing more.")
        if constraints:
            constraint_text = "\n".join(constraints)
            marker = "\n\nCONSTRAINTS:"
            rendered = (
                rendered.replace(marker, f"{marker}\n{constraint_text}", 1)
                if marker in rendered
                else f"{rendered}\n\nCONSTRAINTS:\n{constraint_text}"
            )
        things = self._things_block(narration=True)
        if not things:
            return rendered
        marker = "\n\nCONSTRAINTS:"
        return rendered.replace(marker, f"\n\n{things}{marker}", 1) if marker in rendered else f"{rendered}\n\n{things}"

    def _placement_rules(self):
        return []

    def _setting_fact_rules(self):
        return _package_seed(self.state.package, self.state, self.state.current_scene_id)[2]

    def __call__(self, player_input: str) -> object:
        self.last_turn_engine_text = False
        if self.observation_request is not None or not (self.command_consumed and self.prior_steps):
            return super().__call__(player_input)

        self.last_turn_engine_text = True
        self._rejection_note = None
        self.last_prompt = None
        self.discard_pending_item_facts()
        self.discard_pending_embellishments()
        self._held_item_facts = {}
        self._item_facts_issues = []
        self._changed_last_turn = set()
        self._selected_names = None
        self._referred_names = []
        self._referred_lines = []
        self._match_offered_names = set()
        self._last_item_facts_unplaced = []
        self._last_item_facts_refused = []
        self._fact_effect_snapshot = None
        self._last_item_facts_match = {
            "match_call": False,
            "match_raw": None,
            "match_issues": [],
            "resolutions": {},
            "place_resolutions": {},
            "engine_resolutions": {},
            "mapping_checks": [],
        }
        try:
            self.assemble_turn_prompt(player_input)
            response = {
                "segments": [
                    {
                        "kind": "narration",
                        "text": " ".join(self.prior_steps),
                    }
                ],
                "selected_knowledge_ids": [],
            }
            proposal = self._parse_eligible_proposal(response)
            return self._accept_proposal(response, proposal)
        except Exception:
            self.clear_authored_handoff()
            raise

    def _system_rules(self, opening):
        if self.prompt_variant and self.prompt_variant.get("constant_rules_in_system") is True:
            return self._constant_opening_rules() if opening else self._constant_turn_rules()
        return []

    def _output_example(self):
        example = super()._output_example()
        protagonist = _protagonist_name(self.state.package)
        return example.replace("{protagonist}", protagonist) if example and protagonist else example

    def _system_prompt(self, opening=False):
        system = super()._system_prompt(opening=opening)
        if self.item_facts_mode != "single_call":
            return system
        protagonist = _protagonist_name(self.state.package)
        rules = list(_single_call_rules(protagonist, drop_rules=self.drop_rules, held_by=self.held_by))
        if not opening and protagonist:
            start_place_rule_kept = START_PLACE_RULE_TEMPLATE not in self.drop_rules
            if start_place_rule_kept:
                rules.insert(2, START_PLACE_RULE_TEMPLATE.format(protagonist=protagonist))
            world = self._world()
            seat = world.current_seat(self.state.package.protagonist_id)
            if seat:
                rules.insert(
                    2 + start_place_rule_kept,
                    f"{protagonist} stays sitting in the {world.name(seat)}.",
                )
        return f"{system}\n{'\n'.join(rules)}"

    def _request(self, payload):
        self.discard_pending_embellishments()
        response = super()._request(payload)
        if isinstance(response, dict):
            if "segments" in response:
                item_facts = response.get("item_facts")
                lifted = {
                    name: entry
                    for name, entry in response.items()
                    if name not in self.allowed_reply_keys
                    and (not isinstance(item_facts, dict) or name not in item_facts)
                    and isinstance(entry, dict)
                    and ({"place", "condition", "contents"} & entry.keys())
                }
                if lifted:
                    response["item_facts"] = {**lifted, **(item_facts if isinstance(item_facts, dict) else {})}
                    item_facts = response["item_facts"]
                    self.item_facts_lifted += len(lifted)
                    for name in lifted:
                        del response[name]
            self._pending_item_facts_present = "item_facts" in response
            self._pending_item_facts = copy.deepcopy(response.get("item_facts"))
            self._pending_embellishments_present = "embellishments" in response
            self._pending_embellishments = copy.deepcopy(response.get("embellishments"))
            for entry in (response.get("item_facts") or {}).values():
                if isinstance(entry, dict):
                    for key in self.item_facts_reply_keys:
                        if key in entry:
                            self.item_facts_reply_keys[key] += 1
            cleaned = dict(response)
            cleaned.pop("item_facts", None)
            cleaned.pop("embellishments", None)
            return cleaned
        self._pending_item_facts_present = False
        self._pending_item_facts = copy.deepcopy(response)
        return response

    def pending_item_facts(self):
        return copy.deepcopy(self._pending_item_facts) if self._pending_item_facts_present else None

    def discard_pending_item_facts(self):
        self._pending_item_facts = None
        self._pending_item_facts_present = False

    def pending_embellishments(self):
        return copy.deepcopy(self._pending_embellishments) if self._pending_embellishments_present else None

    def discard_pending_embellishments(self):
        self._pending_embellishments = None
        self._pending_embellishments_present = False

    def last_item_facts_match(self):
        return copy.deepcopy(self._last_item_facts_match)

    def opening_subjects(self) -> tuple[str, ...]:
        """Return resolved command referents whose declared kind is an opening."""
        world = self._world()
        subjects = []
        for name in self._referred_names:
            entity_id = world.resolve(name)
            if world.is_declared_a(entity_id, OPENING_KIND):
                subjects.append(world.name(entity_id))
        return tuple(dict.fromkeys(subjects))

    def last_item_facts_unplaced(self):
        return copy.deepcopy(self._last_item_facts_unplaced)

    def last_item_facts_refused(self):
        return copy.deepcopy(self._last_item_facts_refused)

    def _record_refused_move(self, world, entity_id):
        if any(entry.get("id") == entity_id for entry in self._last_item_facts_refused):
            return
        self._last_item_facts_refused.append({"name": self._entity_label(world, entity_id), "id": entity_id})

    def dependency_names(self):
        ids = {
            dependency
            for transition in ProgressionValidator(self.state.package)._reachable_transitions(
                self.state.current_scene_id
            )
            for dependency in transition.required_dependencies
        }
        world = self._world()
        return [
            name
            for name in self.item_facts
            if world.resolve(name) in ids or name == _protagonist_name(self.state.package)
        ]

    def facts_for_names(self, names, *, structural=False):
        self._ensure_scene_seeded()
        view = _view(self.state.package, self.state.facts, schema=self._schema(), structural=structural)
        wanted = set(names)
        return {name: copy.deepcopy(facts) for name, facts in view.items() if name in wanted}

    def _valid_entry(self, value):
        if not isinstance(value, dict) or not value:
            return False
        if "contents" in value:
            return (
                isinstance(value["contents"], list)
                and bool(value["contents"])
                and all(isinstance(item, str) and item.strip() for item in value["contents"])
            )
        return (
            ("place" in value and isinstance(value["place"], str) and bool(value["place"].strip()))
            or (
                self.held_by
                and "held_by" in value
                and isinstance(value["held_by"], str)
                and bool(value["held_by"].strip())
            )
            or (
                "state" in value
                and (
                    (isinstance(value["state"], str) and bool(value["state"].strip()))
                    or (
                        isinstance(value["state"], list)
                        and any(isinstance(item, str) and item.strip() for item in value["state"])
                    )
                )
            )
            or (
                "condition" in value
                and isinstance(value["condition"], list)
                and all(isinstance(item, str) and item.strip() for item in value["condition"])
            )
        )

    def _resolve_name(self, world, key):
        target = world.resolve(key)
        if target:
            return target
        refer = _resolve_refer(key, [name for name in self.item_facts if self._name_in_scene_scope(world, name)])
        if refer:
            target = world.resolve(refer)
            if target:
                return target
        return self._resolve_scoped_entity(world, key)

    def _resolve_scoped_entity(self, world, name):
        scene = next(
            item for item in self.state.package.scenes if item.metadata.scene_id == self.state.current_scene_id
        )
        matches = scoped_alias_entity_ids(
            self.state.package.world,
            name,
            scene=scene,
            protagonist_id=self.state.package.world.protagonist_id,
            scope_world=world,
        )
        return matches[0] if matches else None

    def _resolve_scoped_group(self, world, name):
        """Resolve the legacy group-only entry point through the shared resolver."""

        entity_id = self._resolve_scoped_entity(world, name)
        if entity_id is not None and world.is_a(entity_id, "group"):
            return entity_id
        return None

    def _name_in_scene_scope(self, world, name):
        entity_id = world.resolve(name)
        if entity_id is None:
            return True

        package = self.state.package
        protagonist_id = package.world.protagonist_id
        scene = next(item for item in package.scenes if item.metadata.scene_id == self.state.current_scene_id)
        if entity_id in {protagonist_id, *scene.metadata.participant_ids, *scene.metadata.item_ids}:
            return True

        entity_area = world.area(entity_id)
        if entity_area is None:
            return True

        def at_or_below(area_id, ancestor_id):
            return area_id == ancestor_id or ancestor_id in world.chain(area_id)

        scene_area = world.area(scene.metadata.location_id)
        protagonist_area = world.area(protagonist_id)
        return any(
            ancestor_id is not None and at_or_below(entity_area, ancestor_id)
            for ancestor_id in (scene_area, protagonist_area)
        )

    def _entity_label(self, world, entity_id):
        if world.is_a(entity_id, "character"):
            label = self._character_label(world, entity_id, shortest=True)
            if label is not None:
                return label
        return world.name(entity_id)

    def _referred_entity_label(self, world, entity_id):
        if world.is_a(entity_id, "character"):
            label = self._character_label(world, entity_id)
            if label is not None:
                return label
        return world.name(entity_id)

    def _character_label(self, world, entity_id, *, shortest=False):
        npc = next((entity for entity in self.state.package.world.npcs if entity.id == entity_id), None)
        return _character_label(self.state.facts, npc, world.name(entity_id), shortest=shortest) if npc else None

    def _person_line(self, world, entity_id, *, narration):
        label = self._referred_entity_label(world, entity_id)
        line = f"- {label}."
        place = world.place_text(entity_id)
        if place is None:
            parent_id = world.parent(entity_id)
            if parent_id is not None:
                place = (
                    self._entity_label(world, parent_id)
                    if world.is_a(parent_id, "character")
                    else world.place_label(entity_id)
                )
        if place is not None:
            line += f" Place: {place}."
        return line + self._state_text(world, entity_id, narration=narration)

    def _existing_unnamed_person(self, world, key):
        wanted = _normalize_refer(key).split()
        if not wanted:
            return None
        protagonist_id = self.state.package.world.protagonist_id
        protagonist_area = world.area(protagonist_id)
        matches = []
        for npc in self.state.package.world.npcs:
            if (
                npc.id == protagonist_id
                or not npc.unnamed_label
                or not npc.named_by
                or _true(self.state.facts, npc.named_by)
                or not self._name_in_scene_scope(world, npc.name)
                or world.area(npc.id) != protagonist_area
            ):
                continue
            label_words = _normalize_refer(npc.unnamed_label).split()
            if label_words[: len(wanted)] == wanted:
                matches.append(npc.id)
        return matches[0] if len(matches) == 1 else None

    def _referred_lines_for_command(self, player_input):
        world = self._world()
        protagonist_id = self.state.package.world.protagonist_id
        existing_names = set(self._thing_names())
        command = player_input.replace("’", "'").casefold()

        def command_position(entity_id):
            positions = []
            for name in world.names(entity_id):
                normalized_name = name.replace("’", "'").casefold().strip()
                match = re.search(rf"(?<!\w){re.escape(normalized_name)}(?!\w)", command)
                if match:
                    positions.append(match.start())
                possessive = re.fullmatch(r"\w+'s\s+(.+)", normalized_name)
                if possessive:
                    match = re.search(
                        rf"(?<!\w){re.escape(possessive.group(1))}(?!\w)",
                        command,
                    )
                    if match:
                        positions.append(match.start())
            return min(positions, default=len(command))

        people = []
        self._referred_person_ids = set()
        for npc in self.state.package.world.npcs:
            entity_id = npc.id
            if (
                entity_id == protagonist_id
                or not world.is_visible(entity_id)
                or not together_or_unplaced(world, protagonist_id, entity_id)
            ):
                continue
            if not _command_names_thing(player_input, world.names(entity_id)):
                continue
            label = self._referred_entity_label(world, entity_id)
            if label in existing_names:
                continue
            self._referred_person_ids.add(entity_id)
            people.append((command_position(entity_id), self._person_line(world, entity_id, narration=True)))

        protagonist_area = world.area(protagonist_id)
        excluded_areas = {protagonist_area, *world.chain(protagonist_area)} if protagonist_area is not None else set()
        places = []
        for entity_id in world.entity_ids():
            if not world.is_a(entity_id, "area") or not world.is_visible(entity_id) or entity_id in excluded_areas:
                continue
            if not _command_names_thing(player_input, world.names(entity_id)):
                continue
            label = world.name(entity_id)
            if label in existing_names:
                continue
            places.append((command_position(entity_id), f"- {label}. This is a place."))

        people.sort(key=lambda item: item[0])
        places.sort(key=lambda item: item[0])
        return [line for _, line in (*people, *places)]

    @staticmethod
    def _mapping_name(name):
        return f'"{name}"'

    def _mapping_area_context(self, world, target_id):
        protagonist_id = self.state.package.world.protagonist_id
        player_area = world.area(protagonist_id)
        contrastive = (
            world.is_a(target_id, "area")
            and player_area is not None
            and target_id != player_area
            and player_area not in world.chain(target_id)
            and target_id not in world.chain(player_area)
        )
        return player_area, contrastive

    def _mapping_prompt(self, world, name, target_id, *, is_place):
        n = self._mapping_name(name)
        k = self._mapping_name(world.name(target_id))
        if is_place:
            if world.is_a(target_id, "area"):
                player_area, contrastive = self._mapping_area_context(world, target_id)
                if contrastive:
                    player = world.name(self.state.package.world.protagonist_id)
                    p = self._mapping_name(world.name(player_area))
                    return (
                        f"{player} is in {p}. Is the place called {n} really {k}, rather than a spot in {p}?",
                        f"the place called {n} is {k}, not a spot in {p}",
                    )
                return (
                    f"Is the place called {n} the same place as {k}, or inside it?",
                    f"the place called {n} is {k} or is inside it",
                )
            if world.is_a(target_id, "character"):
                return f"Is the place called {n} on {k}?", f"the place called {n} is on {k}"
            return f"Is the place called {n} at {k}?", f"the place called {n} is at {k}"
        if world.is_a(target_id, "character"):
            return f"Are {n} and {k} the same person?", f"{n} and {k} are the same person"
        return f"Are {n} and {k} the same thing?", f"{n} and {k} are the same thing"

    def _mapping_entity(self, world, entity_id):
        parent = world.parent(entity_id)
        holder = world.name(parent) if parent is not None and world.is_a(parent, "character") else None
        place = None if holder else world.name(parent) if parent is not None else None
        result = {"name": world.name(entity_id), "place": place, "held_by": holder}
        owner = world.owner(entity_id)
        if owner is not None:
            result["owner"] = world.name(owner)
        label = world.place_label(entity_id)
        if label and (place is None or label.casefold() != place.casefold()):
            result["place_text"] = label
        return result

    def _mapping_state(self, world, target_id):
        protagonist_id = self.state.package.world.protagonist_id
        player = self._mapping_entity(world, protagonist_id)
        if target_id == protagonist_id:
            return player, player
        known = self._mapping_entity(world, target_id)
        known["can_move"] = not world.is_a(target_id, "area") and not world.is_declared_fixed(target_id)
        return player, known

    def _match_payload(self, player_input, new_names, *, include_places=False, story=""):
        world = self._world()

        lines = []
        self._match_offered_names = set()
        for name, facts in self.item_facts.items():
            if not self._name_in_scene_scope(world, name):
                continue
            self._match_offered_names.add(name)
            line = f"- {name}."
            if facts.get("place"):
                line += f" Place: {facts['place'].strip()[:80]}."
            elif facts.get("condition"):
                line += f" Condition: {', '.join(facts['condition'])}."
            lines.append(line)
        if include_places:
            extra_ids = []
            roots = [world.resolve(_protagonist_name(self.state.package))]
            roots.extend(world.resolve(name) for name in self.item_facts)
            for root in roots:
                if root is not None:
                    extra_ids.extend(entity for entity in world.chain(root) if world.is_a(entity, "area"))
            protagonist = roots[0] if roots else None
            area_chain = (
                [entity for entity in world.chain(protagonist) if world.is_a(entity, "area")] if protagonist else []
            )
            top_area = (
                area_chain[-1]
                if area_chain
                else (protagonist if protagonist and world.is_a(protagonist, "area") else None)
            )
            if top_area:
                extra_ids.extend(
                    entity
                    for entity in world.entity_ids()
                    if world.is_a(entity, "area") and top_area in world.chain(entity)
                )
            extra_ids.extend(
                entity for entity in world.entity_ids() if world.is_a(entity, "character") and world.parent(entity)
            )
            existing = set(self.item_facts)
            for entity_id in extra_ids:
                label = self._entity_label(world, entity_id)
                if label not in existing and f"- {label}." not in lines:
                    self._match_offered_names.add(label)
                    line = f"- {label}."
                    if world.is_a(entity_id, "character"):
                        place = world.place_label(entity_id)
                        if place:
                            line += f" Place: {place.strip()[:80]}."
                    lines.append(line)
        story_sentences = [sentence.strip() for sentence in re.split(r"(?<=[.!?])\s+", story) if sentence.strip()]
        new_name_lines = []
        for name in new_names:
            sentence = next(
                (sentence for sentence in story_sentences if name.casefold() in sentence.casefold()),
                None,
            )
            if sentence is None:
                new_name_lines.append(f"- {name}")
                continue
            sentence = sentence.replace('"', "'")[:200]
            new_name_lines.append(f'- {name} (from: "{sentence}")')
        return {
            "system": _MATCH_SYSTEM,
            "user": (
                f"COMMAND:\n- {player_input}\n\nPLAYER CHARACTER:\n- {_protagonist_name(self.state.package)}\n\n"
                "THINGS:\n" + "\n".join(lines) + "\n\nNEW NAMES:\n" + "\n".join(new_name_lines)
            ),
            "max_tokens": 300,
            "response_format": {"type": "json_object"},
        }

    def _apply_move(self, world, entity_id, name, value, place_parent, issues):
        if place_parent is None or not isinstance(value.get("place"), str):
            return
        place = value["place"].strip()
        vehicle_id = None
        if entity_id == self.state.package.world.protagonist_id:
            vehicle_id = place_parent if world.is_a(place_parent, "vehicle") else world.vehicle_aboard(place_parent)
            current_parent = world.parent(entity_id)
            current_vehicle = (
                current_parent if world.is_a(current_parent, "vehicle") else world.vehicle_aboard(entity_id)
            )
            already_aboard = current_vehicle == vehicle_id
            if vehicle_id and not already_aboard:
                area = world.area(vehicle_id)
                issues.append(
                    f"item_facts for {name!r} placed her in the vehicle {world.name(vehicle_id)!r} "
                    "but the command did not board it; kept at the vehicle's area"
                )
                if area is None:
                    return
                place_parent = area
        if entity_id == self.state.package.world.protagonist_id and world.is_a(place_parent, "vehicle"):
            visible_seats = world.vehicle_seats(place_parent)
            if visible_seats:
                place_parent = visible_seats[0]
        under = value.get("under") is True
        dropped_under = under and (world.is_a(place_parent, "area") or world.is_a(place_parent, "character"))
        if dropped_under:
            under = False
        if entity_id == place_parent:
            return
        if entity_id == self.state.package.world.protagonist_id and world.restates_seated_place(
            entity_id, place_parent
        ):
            return
        current_parent = world.parent(entity_id)
        current_relation = world.relation(entity_id)
        if current_parent == place_parent and (current_relation == "under") == under:
            return
        if not under and not world.has_room(place_parent, entity_id):
            destination = world.seat_destination(entity_id, place_parent)
            if destination != place_parent:
                issues.append(
                    f"item_facts for {name!r} requested {world.name(place_parent)!r}, but that seat was taken; "
                    f"landed in {world.name(destination)!r}"
                )
                place_parent = destination
        result = world.move(entity_id, place_parent, under=under)
        if (
            not result.ok
            and world.is_a(entity_id, "character")
            and not world.is_a(place_parent, "group")
            and result.reason.startswith("characters can only be in")
        ):
            area = world.area(place_parent)
            if area:
                result = world.move(entity_id, area)
        if not result.ok and "cannot hold" in result.reason:
            result = world.set_unplaced(entity_id, place[:80])
            entry = {"name": name, "place": place[:80]}
            if entry not in self._last_item_facts_unplaced:
                self._last_item_facts_unplaced.append(entry)
            issues.append(f"item_facts for {name!r} left unplaced: {place!r} cannot hold things")
        if not result.ok:
            self._record_refused_move(world, entity_id)
            issues.append(f"item_facts for {name!r} refused place {place!r}: {result.reason}")

    def _apply_state(self, world, entity_id, name, value, place_pole, issues):
        current_poles = set(world.axis_values(entity_id).values())
        condition_poles = []
        state_pole = None
        free = []
        states = value.get("state")
        if isinstance(states, str):
            states = [states]
        if isinstance(states, list):
            for state in states:
                if not isinstance(state, str) or not state.strip():
                    continue
                state = state.strip()
                matched = self._axis_match_id(world, entity_id, state)
                if matched is not None and state_pole is None:
                    state_pole = matched
                elif matched is None:
                    free.append(state[:40])
        if "condition" in value and value["condition"]:
            conditions = value["condition"]
            if len(conditions) > 2:
                issues.append(f"item_facts for {name!r} has more than two condition phrases; kept the first two")
            condition_poles = [self._axis_match_id(world, entity_id, item) for item in conditions]
            free.extend(item.strip()[:40] for item, pole in zip(conditions, condition_poles, strict=True) if not pole)
        if free:
            policy = incidental_policy_for(self.state.package)
            if policy is None:
                world.set_conditions(entity_id, free[:2])
            else:
                routed = world.route_condition_phrases(policy, self.state.current_scene_id, entity_id, free)
                for phrase, reason in routed.refused:
                    issues.append(f"item_facts for {name!r} dropped {phrase!r}: {reason}")
                if world.is_incidental(entity_id):
                    for phrase in routed.leftover:
                        issues.append(
                            f"item_facts for {name!r} dropped {phrase!r}: incidental props only accept facets"
                        )
                elif routed.leftover or routed.refused:
                    world.set_conditions(entity_id, routed.leftover[:2])
        reply_poles = {pole for pole in (place_pole, state_pole, *condition_poles) if pole is not None}
        changed_pole = None
        if reply_poles and current_poles:
            differing = reply_poles - current_poles
            if len(differing) == 1:
                changed_pole = differing.pop()
        effective_pole = place_pole or changed_pole
        if effective_pole is not None:
            world.set_axis(entity_id, effective_pole)

    def _apply_entry(self, world, entity_id, name, value, issues, *, place_parent=None, place_pole=None):
        before = self.item_facts.get(name)
        self._apply_move(world, entity_id, name, value, place_parent, issues)
        self._apply_state(world, entity_id, name, value, place_pole, issues)
        return before != self.item_facts.get(name)

    def _fact_move_overrides(self, world):
        if self._fact_effect_snapshot is None:
            return {}
        newly_true = {
            fact_id
            for fact_id in self.state.package.world.fact_effects
            if _true(self.state.facts, fact_id) and fact_id not in self._fact_effect_snapshot
        }
        overrides = {}
        for fact_id in newly_true:
            for effect in self.state.package.world.fact_effects[fact_id]:
                moved_id = effect.move
                if moved_id is None:
                    continue
                moved_parent = world.parent(moved_id)
                overrides[moved_id] = (fact_id, moved_parent)
                for companion_id in world.companions(moved_id):
                    if world.is_a(companion_id, "character") and world.parent(companion_id) == moved_parent:
                        overrides[companion_id] = (fact_id, moved_parent)
        return overrides

    def _override_place(self, world, entity_id, name, value, place_parent, place_pole, overrides, issues):
        override = overrides.get(entity_id)
        if (
            not isinstance(value.get("place"), str)
            or override is None
            or place_pole is not None
            or place_parent == override[1]
        ):
            return value
        fact_id, final_parent = override
        final_place = world.place_label(entity_id) or (world.name(final_parent) if final_parent else "nowhere")
        place = value["place"].strip()
        issues.append(f"item_facts place for {name!r} ({place!r}) overridden by fact {fact_id}: stays in {final_place}")
        return {key: item for key, item in value.items() if key != "place"}

    def apply_item_facts(self, raw, *, player_input="(none)", story="", confirm=None):
        self._ensure_scene_seeded()
        previous = self.item_facts
        issues = []
        changed = set()
        self._last_item_facts_unplaced = []
        self._last_item_facts_refused = []
        if not isinstance(raw, dict):
            self._held_item_facts = {}
            self._changed_last_turn = set()
            self._fact_effect_snapshot = None
            issues.append(
                "narrator omitted item_facts"
                if raw is None
                else "item_facts must be an object mapping thing names to fact objects"
            )
            return previous, issues
        world = self._world()
        if self.held_by:
            raw = copy.deepcopy(raw)

            def resolve_precedence_place(place):
                if not isinstance(place, str) or not place.strip():
                    return None, place
                place = place.strip()
                place_id = self._resolve_name(world, place)
                if place_id is not None:
                    return place_id, place
                stripped = re.sub(
                    r"^(?:in|on|at|inside|into|onto|under)\s+(?:the\s+)?",
                    "",
                    place,
                    count=1,
                    flags=re.IGNORECASE,
                ).strip()
                if stripped != place:
                    place_id = self._resolve_name(world, stripped)
                    if place_id is not None:
                        return place_id, stripped
                return None, place

            for key, value in raw.items():
                if not isinstance(value, dict) or not isinstance(value.get("held_by"), str):
                    continue
                holder_name = value["held_by"].strip()
                holder_id = self._resolve_name(world, holder_name)
                entry_id = self._resolve_name(world, key)
                if (holder_id is not None and holder_id == entry_id) or (
                    (holder_id is None or entry_id is None)
                    and isinstance(key, str)
                    and holder_name.casefold() == key.strip().casefold()
                ):
                    value.pop("held_by")
                    continue
                place = value.get("place")
                place_id, resolved_place = resolve_precedence_place(place)
                current_parent = world.parent(entry_id) if entry_id is not None else None
                current_place_label = world.place_label(entry_id) if entry_id is not None else None
                current_parent_name = world.name(current_parent) if current_parent is not None else None
                place_matches_current_parent = current_parent is not None and (
                    place_id == current_parent
                    or (
                        isinstance(place, str)
                        and isinstance(current_place_label, str)
                        and place.strip().casefold() == current_place_label.casefold()
                    )
                )
                holder_matches_current_parent = holder_id == current_parent or (
                    holder_id is None
                    and isinstance(holder_name, str)
                    and isinstance(current_parent_name, str)
                    and holder_name.casefold() == current_parent_name.casefold()
                )
                protagonist_id = self.state.package.world.protagonist_id
                pickup_overrides_echo = entry_id in self.pickup_ids and holder_id == protagonist_id
                if (
                    holder_name
                    and place_matches_current_parent
                    and not holder_matches_current_parent
                    and not pickup_overrides_echo
                ):
                    value["place"] = world.name(current_parent)
                    value.pop("held_by")
                    continue
                holder_area = world.area(holder_id) if holder_id is not None else None
                holder_entry_place_id = None
                if holder_id is not None:
                    for key, holder_entry in raw.items():
                        if isinstance(holder_entry, dict) and self._resolve_name(world, key) == holder_id:
                            holder_entry_place_id, _ = resolve_precedence_place(holder_entry.get("place"))
                            break
                held_by_wins = (
                    holder_id is None
                    or not isinstance(place, str)
                    or place_id is None
                    or place_id == holder_id
                    or holder_entry_place_id == place_id
                    or (
                        holder_area is not None
                        and world.is_a(place_id, "area")
                        and (
                            place_id in {holder_area, *world.chain(holder_area)}
                            or holder_area in {place_id, *world.chain(place_id)}
                        )
                    )
                )
                if held_by_wins:
                    value["place"] = holder_name
                elif resolved_place != place:
                    value["place"] = resolved_place
                value.pop("held_by", None)
        fact_move_overrides = self._fact_move_overrides(world)
        entries = []
        explicit_keys = set(raw)
        explicit_ids = {
            resolved_id
            for explicit_key in explicit_keys
            if (resolved_id := self._resolve_name(world, explicit_key)) is not None
        }
        for key, value in raw.items():
            if isinstance(value, str) and value.strip():
                value = {"place": value.strip()}
            if isinstance(value, dict) and not value:
                issues.append(f"item_facts for {key!r} has an empty item_facts entry")
                continue
            if not self._valid_entry(value):
                if isinstance(value, dict) and "contents" in value:
                    issues.append(f"item_facts for {key!r} has invalid contents")
                else:
                    issues.append(f"item_facts for {key!r} has no valid place or condition")
                continue
            entries.append((key, value))
            contents = value.get("contents", [])
            for child in contents:
                child_id = self._resolve_name(world, child)
                if child not in explicit_keys and child_id not in explicit_ids:
                    entries.append((child, {"place": key}))
        match_called = False
        match_raw = None
        match_issues = []
        resolutions = {}
        engine_resolutions = {}
        mapping_checks = []
        unresolved = []
        resolved = []
        for key, value in entries:
            entity_id = self._resolve_name(world, key)
            if entity_id is None:
                unresolved.append((key, value))
                continue
            resolved.append((key, value, entity_id))

        prepared = []
        for key, value in unresolved:
            owner = value.get("owner") if isinstance(value, dict) else None
            owner_id = self._resolve_name(world, owner) if isinstance(owner, str) else None
            candidate = f"{owner}'s {key}" if isinstance(owner, str) else None
            entity_id = self._resolve_name(world, candidate) if candidate else None
            prepared.append({"key": key, "value": value, "owner_id": owner_id, "candidate": candidate, "id": entity_id})

        place_names = []
        for _key, value, _entity_id in resolved:
            if isinstance(value.get("place"), str):
                place = value["place"].strip()
                if place and (
                    not self._axis_match_id(world, _entity_id, place)
                    and not (
                        world.place_label(_entity_id) and world.place_label(_entity_id).casefold() == place.casefold()
                    )
                    and self._resolve_name(world, place) is None
                ):
                    place_names.append(place)
        for item in prepared:
            if isinstance(item["value"].get("place"), str):
                place = item["value"]["place"].strip()
                if place and self._resolve_name(world, place) is None:
                    place_names.append(place)
        match_names = []
        for item in prepared:
            if item["id"] is None and item["owner_id"] is None:
                match_names.append(item["key"])
        match_names.extend(place_names)
        match_names = list(dict.fromkeys(match_names))

        match_reply = None
        if match_names:
            match_called = True
            self.item_facts_match_calls += 1
            payload = self._match_payload(player_input, match_names, include_places=bool(place_names), story=story)
            try:
                if self.item_facts_call_memo is None:
                    match_reply = CloudflareTurnProvider._request_item_facts(self, payload)
                else:
                    match_reply = self.item_facts_call_memo.remember(
                        "match",
                        payload,
                        lambda: CloudflareTurnProvider._request_item_facts(self, payload),
                    )
            except Exception as error:
                if _is_item_facts_budget_error(error):
                    raise
                match_issues.append(f"item_facts match failed: {error}")
                issues.append(match_issues[-1])
            match_raw = copy.deepcopy(match_reply)
            if not isinstance(match_reply, dict) or not isinstance(match_reply.get("same_as"), dict):
                match_issues.append("invalid item_facts match reply")

        same_as = match_reply.get("same_as", {}) if isinstance(match_reply, dict) else {}
        kind_reply = match_reply.get("kind", {}) if isinstance(match_reply, dict) else {}
        if not isinstance(kind_reply, dict):
            kind_reply = {}

        def new_kind(name, *, place=False, reply_key=False):
            raw_kind = next(
                (
                    value
                    for key, value in kind_reply.items()
                    if isinstance(key, str) and key.casefold() == name.casefold()
                ),
                None,
            )
            normalized = raw_kind.strip().casefold() if isinstance(raw_kind, str) else ""
            kind = {
                "place": "area",
                "person": "character",
                "group": "group",
                "thing": "container" if reply_key else "thing",
            }.get(normalized)
            if kind is None and name in kind_required_names:
                fallback = "container" if place or reply_key else "thing"
                issues.append(f"item_facts match gave no kind for {name!r}; made a thing")
                return fallback
            if kind is None:
                return "container" if place or reply_key else "thing"
            return kind

        if isinstance(same_as, dict):
            offered = {name.strip().casefold() for name in self._match_offered_names}
            same_as = dict(same_as)
            for name, target in same_as.items():
                target_id = self._resolve_name(world, target) if isinstance(target, str) else None
                offered_target = any(
                    self._resolve_name(world, offered_name) == target_id for offered_name in self._match_offered_names
                )
                if (
                    isinstance(target, str)
                    and target != "new"
                    and target.strip().casefold() not in offered
                    and (target_id is None or not offered_target)
                ):
                    issue = f"item_facts match named {target!r} for {name!r}, which was not in THINGS; kept as new"
                    issues.append(issue)
                    match_issues.append(issue)
                    same_as[name] = "new"
        kind_required_names = {
            name
            for name, target in same_as.items()
            if isinstance(name, str) and isinstance(target, str) and target.strip().casefold() == "new"
        }
        protagonist_id = self.state.package.world.protagonist_id
        player_character_names = {
            item["key"]
            for item in prepared
            if isinstance(same_as, dict)
            and isinstance(same_as.get(item["key"]), str)
            and same_as[item["key"]] != "new"
            and self._resolve_name(world, same_as[item["key"]]) == protagonist_id
        }
        place_ids = {}
        place_resolutions = {}
        mapping_answers = {}
        mapping_contrastive = {}
        mapping_player_areas = {}

        def check_mapping(name, target_id, kind):
            pair = (name, target_id)
            if pair in mapping_answers:
                return mapping_answers[pair]
            player_area, contrastive = self._mapping_area_context(world, target_id)
            is_place = kind == "place" and not (world.is_a(target_id, "character") and new_kind(name) == "character")
            contrastive = contrastive and is_place
            question, statement = self._mapping_prompt(world, name, target_id, is_place=is_place)
            player, known = self._mapping_state(world, target_id)
            answer = confirm(player_input, story, question, statement, player, known)
            mapping_checks.append(
                {
                    "name": name,
                    "target": world.name(target_id),
                    "kind": kind,
                    "question": question,
                    "player": player,
                    "known": known,
                    "answer": answer,
                    "contrastive": contrastive,
                }
            )
            if answer is None:
                issues.append(f"item_facts mapping check for {name!r} unavailable")
            mapping_answers[pair] = answer
            mapping_contrastive[pair] = contrastive
            mapping_player_areas[pair] = player_area
            return answer

        for place in place_names:
            target = same_as.get(place) if isinstance(same_as, dict) else None
            if isinstance(target, str) and target != "new":
                place_ids[place] = self._resolve_name(world, target)
                if place_ids[place] is not None and confirm is not None:
                    target_id = place_ids[place]
                    exact = (
                        place.casefold() == world.name(target_id).casefold()
                        or self._resolve_name(world, place) == target_id
                    )
                    if not exact:
                        answer = check_mapping(place, target_id, "place")
                        if answer is False:
                            pair = (place, target_id)
                            if mapping_contrastive.get(pair):
                                player_area = mapping_player_areas[pair]
                                place_ids[place] = player_area
                                place_resolutions[place] = world.name(player_area)
                            else:
                                place_ids.pop(place, None)
                                place_resolutions[place] = "new"
                                kind_required_names.add(place)
                            continue
                if (
                    place_ids[place] is not None
                    and place not in player_character_names
                    and not world.is_a(place_ids[place], "area")
                ):
                    world.add_alias(place_ids[place], place)
            place_id = place_ids.get(place)
            place_resolutions[place] = world.name(place_id) if place_id is not None else "new"

        def create_new_place(place):
            player_area = world.area(protagonist_id)
            player_parent = world.parent(protagonist_id)
            if player_parent and world.is_a(player_parent, "group"):
                player_parent = world.parent(player_parent)
            if place in place_ids or place not in kind_required_names:
                return
            kind = new_kind(place, place=True)
            if kind == "area":
                parent = player_area
            elif kind in ("character", "group"):
                parent = (
                    player_parent
                    if player_parent and (world.is_a(player_parent, "area") or world.is_enterable(player_parent))
                    else player_area
                )
            else:
                kind = "container"
                parent = (
                    player_parent
                    if player_parent
                    and (
                        world.is_a(player_parent, "area")
                        or world.is_a(player_parent, "container")
                        or world.is_a(player_parent, "supporter")
                    )
                    else player_area
                )
            created = world.create(place, parent=parent, kind=kind)
            if created.ok:
                place_ids[place] = created.id
                place_resolutions[place] = "new"
            else:
                issues.append(f"item_facts for {place!r} could not be created: {created.reason}")

        player_move_place = None
        for _key, value, entity_id in resolved:
            if entity_id == protagonist_id and isinstance(value.get("place"), str):
                player_move_place = value["place"].strip()
                break
        if player_move_place in place_names:
            create_new_place(player_move_place)

        player_move_applied = False
        overridden_keys = set()
        for _key, value, entity_id in resolved:
            if entity_id != protagonist_id or "place" not in value:
                continue
            place = value["place"].strip() if isinstance(value["place"], str) else None
            place_pole = self._axis_match_id(world, entity_id, place) if place else None
            place_parent = place_ids.get(place) if place and not place_pole else None
            if place and not place_pole and place_parent is None:
                place_parent = self._resolve_name(world, place)
            effective_value = self._override_place(
                world,
                entity_id,
                _key,
                value,
                place_parent,
                place_pole,
                fact_move_overrides,
                issues,
            )
            if effective_value is not value:
                overridden_keys.add(_key)
                value = effective_value
                place_parent = None
                place_pole = None
            self._apply_move(world, entity_id, self._entity_label(world, entity_id), value, place_parent, issues)
            player_move_applied = True
            break

        for place in place_names:
            create_new_place(place)

        for item in prepared:
            key, value = item["key"], item["value"]
            entity_id = item["id"]
            if entity_id is None and item["owner_id"] is None and isinstance(same_as, dict):
                target = same_as.get(key)
                if isinstance(target, str) and target != "new":
                    entity_id = self._resolve_name(world, target)
                    if entity_id == protagonist_id:
                        issues.append(f"item_facts match mapped {key!r} to the player character; kept as new")
                        entity_id = None
                    elif entity_id is not None:
                        answer = check_mapping(key, entity_id, "thing") if confirm is not None else True
                        if answer is False:
                            entity_id = None
                            resolutions[key] = "new"
                        else:
                            if not world.is_a(entity_id, "area"):
                                world.add_alias(entity_id, key)
                            resolutions[key] = world.name(entity_id)
                            if target != world.name(entity_id):
                                engine_resolutions[target] = world.name(entity_id)
            if entity_id is None:
                existing_id = self._existing_unnamed_person(world, key)
                if existing_id is not None:
                    entity_id = existing_id
                    resolutions[key] = world.name(entity_id)
                    issues.append(f"item_facts name {key!r} mapped to existing {world.name(entity_id)!r}; not created")
                else:
                    kind = new_kind(key, reply_key=True)
                    player_area = world.area(protagonist_id)
                    parent = player_area if kind == "area" else None
                    created = world.create(key, parent=parent, kind=kind, owner=item["owner_id"])
                    if not created.ok:
                        issues.append(f"item_facts for {key!r} could not be created: {created.reason}")
                        continue
                    entity_id = created.id
                    resolutions[key] = "new"
                    if key in player_character_names:
                        place_ids[key] = entity_id
            elif item["candidate"] and key not in resolutions:
                resolutions[key] = world.name(entity_id)
                if key != world.name(entity_id):
                    engine_resolutions[key] = world.name(entity_id)
            resolved.append((key, value, entity_id))

        moves = []
        states = []
        for key, value, entity_id in resolved:
            name = self._entity_label(world, entity_id)
            if world.is_a(entity_id, "area"):
                issues.append(f"item_facts name {key!r} resolved to an area")
                continue
            if world.is_hidden(entity_id):
                issues.append(f"item_facts for {key!r} refused because it is hidden")
                continue
            if entity_id == self.state.package.world.protagonist_id and "condition" in value:
                short_name = _protagonist_name(self.state.package)
                issues.append(f"item_facts condition for {short_name} ignored")
                value = {k: v for k, v in value.items() if k != "condition"}
            if key in overridden_keys:
                value = {item_key: item for item_key, item in value.items() if item_key != "place"}
            place = value.get("place").strip() if isinstance(value.get("place"), str) else None
            place_pole = self._axis_match_id(world, entity_id, place) if place else None
            if place_pole:
                self.item_facts_axis_fixes += 1
            place_parent = place_ids.get(place) if place and not place_pole else None
            if place and not place_pole and place_parent is None:
                place_parent = self._resolve_name(world, place)
            character_at_character_no_move = False
            character_inside_character = (
                place
                and not place_pole
                and world.is_a(entity_id, "character")
                and place_parent is not None
                and world.is_a(place_parent, "character")
            )
            if character_inside_character:
                target_area = world.area(place_parent)
                if place_parent == entity_id or target_area is None:
                    place_parent = None
                    character_at_character_no_move = True
                    issues.append(f"item_facts match mapped place {place!r} to a character; {name} not moved")
                else:
                    place_parent = target_area
                    issues.append(
                        f"item_facts match mapped place {place!r} to a character; "
                        f"{name} placed in {world.name(target_area)}"
                    )
            if place_parent and world.is_a(place_parent, "group") and not world.is_a(entity_id, "character"):
                place_parent = world.parent(place_parent)
            if key not in overridden_keys:
                value = self._override_place(
                    world,
                    entity_id,
                    key,
                    value,
                    place_parent,
                    place_pole,
                    fact_move_overrides,
                    issues,
                )
                if value is not None and "place" not in value:
                    place = None
                    place_pole = None
                    place_parent = None
            declared_seat = world.declared_seat_of(entity_id)
            own_seat_place = bool(declared_seat and place_parent == declared_seat)
            if own_seat_place:
                place_parent = None
            unresolved_place = (
                place
                and not place_pole
                and place_parent is None
                and not own_seat_place
                and not character_at_character_no_move
                and not (world.place_label(entity_id) and world.place_label(entity_id).casefold() == place.casefold())
            )
            if unresolved_place:
                if world.is_declared_fixed(entity_id):
                    self._record_refused_move(world, entity_id)
                    issues.append(f"item_facts for {name!r} refused place {place!r}: fixed things cannot move")
                else:
                    world.set_unplaced(entity_id, place[:80])
                    self._last_item_facts_unplaced.append({"name": name, "place": place[:80]})
            moves.append((entity_id, name, value, place_parent, place_pole))
            states.append((entity_id, name, value, place_pole))
        for entity_id, name, value, place_parent, _place_pole in moves:
            if entity_id == protagonist_id and player_move_applied:
                continue
            self._apply_move(world, entity_id, name, value, place_parent, issues)
        for entity_id, name, value, place_pole in states:
            self._apply_state(world, entity_id, name, value, place_pole, issues)
            if name in self.item_facts and previous.get(name) != self.item_facts.get(name):
                changed.add(name)
        self._changed_last_turn = changed
        self._last_item_facts_match = {
            "match_call": match_called,
            "match_raw": match_raw,
            "match_issues": match_issues,
            "resolutions": resolutions,
            "place_resolutions": place_resolutions,
            "engine_resolutions": engine_resolutions,
            "mapping_checks": mapping_checks,
        }
        self._fact_effect_snapshot = None
        return self.item_facts, issues

    def prepare_turn(self, player_input):
        self._fact_effect_snapshot = {
            fact_id for fact_id in self.state.package.world.fact_effects if _true(self.state.facts, fact_id)
        }
        self._referred_names = []
        self._referred_person_ids = set()
        self._referred_lines = self._referred_lines_for_command(player_input)
        reference_request = build_reference_request(self.state, player_input) if player_input.strip() else None
        self.turn_reference_request = reference_request
        self.turn_reference = unresolved_reference(self.state, player_input)
        dependencies = self.dependency_names()
        candidates = [name for name in self.item_facts if name not in dependencies]
        if not candidates and reference_request is None:
            self._selected_names = dependencies
            self._select_protagonist()
            result = {
                "match_call": False,
                "match_raw": None,
                "match_issues": [],
                "resolutions": {},
                "place_resolutions": {},
                "engine_resolutions": {},
                "mapping_checks": [],
            }
            self._last_item_facts_match = copy.deepcopy(result)
            return result
        self.item_facts_match_calls += 1
        payload = self._match_payload(player_input, [])
        if reference_request is not None:
            payload = {
                **payload,
                "system": payload["system"] + " " + REFERENCE_RULES,
                "user": payload["user"] + "\n\n" + reference_prompt_section(reference_request),
                "max_tokens": 512,
            }
        issues = []
        request_failed = False
        try:
            reply = CloudflareTurnProvider._request_item_facts(self, payload)
        except Exception as error:
            if _is_item_facts_budget_error(error):
                raise
            reply = None
            request_failed = True
            issues.append(f"item_facts match failed: {error}")
            if reference_request is not None:
                self.turn_reference = unresolved_reference(self.state, player_input, "transport")
        if reference_request is not None and not request_failed and not isinstance(reply, dict):
            self.turn_reference = unresolved_reference(self.state, player_input, "malformed")
        valid = (
            isinstance(reply, dict) and isinstance(reply.get("refers"), list) and isinstance(reply.get("same_as"), dict)
        )
        if reference_request is not None and isinstance(reply, dict) and valid:
            self.turn_reference = validate_reference_reply(reference_request, reply.get("reference"))
        if reference_request is not None and self.turn_reference.rejection is not None:
            issues.append(f"reference {self.turn_reference.rejection}")
        engine_resolutions = {}
        if not valid:
            self._selected_names = dependencies
        else:
            refers = []
            for name in reply["refers"]:
                if not isinstance(name, str):
                    continue
                resolved = _resolve_refer(name, self.item_facts)
                if resolved is None:
                    entity_id = self._resolve_scoped_entity(self._world(), name)
                    if entity_id is not None:
                        tracked_name = self._world().name(entity_id)
                        if tracked_name in self.item_facts:
                            resolved = tracked_name
                if resolved is not None and resolved not in refers:
                    refers.append(resolved)
                if resolved is not None and resolved != name:
                    engine_resolutions[name] = resolved
            self._referred_names = refers
            selected = set(dependencies) | set(refers)
            self._selected_names = [name for name in self.item_facts if name in selected]
        self._select_protagonist()
        result = {
            "match_call": True,
            "match_raw": copy.deepcopy(reply),
            "match_issues": issues,
            "resolutions": {},
            "place_resolutions": {},
            "engine_resolutions": engine_resolutions if valid else {},
            "mapping_checks": [],
        }
        self._last_item_facts_match = copy.deepcopy(result)
        return result

    def second_call_update(self, player_input, narration):
        things = self._things_block()
        payload = {
            "system": _SECOND_CALL_SYSTEM,
            "user": f"{things}\n\nPLAYER:\n- {player_input}\n\nSTORY:\n{narration}",
            "max_tokens": 400,
            "response_format": {"type": "json_object"},
        }
        try:
            response = self._request_allowing_one_transient_retry(payload)
        except NarrationProviderError:
            raise
        except (HTTPError, URLError, OSError, TimeoutError, ValueError) as error:
            raise NarrationProviderError("narration service is unavailable") from error
        return copy.deepcopy(self._pending_item_facts) if self._pending_item_facts_present else response


def _is_item_facts_budget_error(error: Exception) -> bool:
    return isinstance(error, NarrationProviderError) and error.error_code == "ITEM_FACTS_REQUEST_BUDGET_EXHAUSTED"


def validate_item_facts(value, *, known_names=None):
    if not isinstance(value, dict):
        raise ValueError("item_facts must be an object with mode and seed")
    mode = value.get("mode")
    if mode not in {"single_call", "second_call"}:
        raise ValueError("item_facts must have mode single_call or second_call")
    seed_from_package = value.get("seed_from_package", False)
    if not isinstance(seed_from_package, bool):
        raise ValueError("item_facts seed_from_package must be a boolean")
    drop_rules = value.get("drop_rules", [])
    if not isinstance(drop_rules, list) or not all(isinstance(rule, str) for rule in drop_rules):
        raise ValueError(f"item_facts drop_rules must be a list of strings; got {drop_rules!r}")
    for rule in drop_rules:
        if rule not in (*_SINGLE_CALL_RULES, START_PLACE_RULE_TEMPLATE):
            raise ValueError(f"item_facts drop_rules contains unknown rule {rule!r}")
    held_by = value.get("held_by", False)
    if not isinstance(held_by, bool):
        raise ValueError("item_facts held_by must be a boolean")
    mark_fixed = value.get("mark_fixed", False)
    fixed_marker_variant(mark_fixed)
    seed = value.get("seed", {})
    if not isinstance(seed, dict) or (not seed and not seed_from_package):
        raise ValueError("item_facts must have a non-empty seed unless seed_from_package is enabled")
    copied = {}
    for name, facts in seed.items():
        if (
            not isinstance(name, str)
            or not name.strip()
            or not isinstance(facts, dict)
            or not isinstance(facts.get("place"), str)
            or not facts["place"].strip()
            or len(facts["place"].strip()) > 80
            or not isinstance(facts.get("condition"), list)
            or len(facts["condition"]) > 2
            or not all(isinstance(c, str) and c.strip() and len(c.strip()) <= 40 for c in facts["condition"])
        ):
            raise ValueError(
                f"item_facts seed for {name!r} must have a place and zero to two non-empty condition phrases"
            )
        copied[name] = {"place": facts["place"].strip(), "condition": [c.strip() for c in facts["condition"]]}
    axes = value.get("state_axes", {})
    if not isinstance(axes, dict):
        raise ValueError("item_facts state_axes must be an object")
    copied_axes = {}
    for name, poles in axes.items():
        if not isinstance(name, str) or not name.strip() or (known_names is not None and name not in known_names):
            raise ValueError(f"item_facts state_axes names an unknown thing {name!r}")
        if not isinstance(poles, dict) or len(poles) != 2:
            raise ValueError(f"item_facts state_axes for {name!r} must have exactly two poles")
        words = set()
        copied_axes[name] = {}
        for pole, aliases in poles.items():
            if (
                not isinstance(pole, str)
                or not pole.strip()
                or not isinstance(aliases, list)
                or any(not isinstance(word, str) or not word.strip() for word in [pole, *aliases])
            ):
                raise ValueError(f"item_facts state axis for {name!r} has an invalid pole or aliases")
            folded = {word.strip().casefold() for word in [pole, *aliases]}
            if words & folded:
                raise ValueError(f"item_facts state axis for {name!r} repeats a word under both poles")
            words |= folded
            copied_axes[name][pole.strip()] = [a.strip() for a in aliases]
    return mode, copied, copied_axes
