"""Fact-backed schema and world operations."""

import re
from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any, Protocol

from .incidental import IncidentalWorldMixin
from .memory import MemoryWorldMixin
from .names import everyday_name as everyday_name_for

BASE_KINDS = {
    "entity": (),
    "area": ("entity",),
    "character": ("entity",),
    "group": ("entity",),
    "thing": ("entity",),
    "container": ("thing",),
    "supporter": ("thing",),
    "furniture": ("thing",),
    "opening": ("thing",),
    "vehicle": ("container",),
}

BACKGROUND_PRESETS = {
    "kitchen": (
        ("kitchen counter", "supporter", ("counter",), False, False),
        ("kitchen sink", "container", ("sink",), False, False),
        ("kitchen stove", "supporter", ("stove",), False, False),
        ("kitchen cupboard", "container", ("cupboard",), True, False),
        ("kitchen table", "supporter", ("table",), False, False),
    ),
    "park": (
        ("park lawn", "thing", ("lawn", "grass"), False, False),
        ("park path", "thing", ("path",), False, False),
        ("park trees", "thing", ("trees",), False, False),
        ("park lamp post", "thing", ("lamp post",), False, False),
        ("park trash can", "container", ("trash can", "bin"), False, False),
    ),
}

BACKGROUND_CONTENTS = {
    "kitchen sink": (("sponge", ()),),
    "kitchen cupboard": (("dishes", ("plates", "bowls")), ("cooking pots", ("pots", "pans"))),
    "park trash can": (("litter", ("trash", "garbage")),),
}


@dataclass(frozen=True)
class Fact:
    """An immutable world fact."""

    predicate: str
    subject: str
    object: str | None = None
    value: str | None = None


@dataclass(frozen=True)
class ViewEntry:
    """Read-only presentation of one entity in an observer's scene."""

    entity_id: str
    parent_id: str | None
    relation: str | None
    axes: tuple[tuple[str, str, tuple[str, ...]], ...]
    status: str | None
    conditions: tuple[str, ...]
    seats: tuple[tuple[str | None, str | None], ...]


class FactLike(Protocol):
    predicate: str
    subject: str
    object: str | None
    value: str | None


class FactBackend(Protocol):
    """Storage interface used by :class:`World`."""

    def matching(self, predicate: str, subject: str | None = None) -> tuple[FactLike, ...]: ...
    def assert_fact(self, fact) -> None: ...
    def retract_fact(self, fact) -> None: ...
    def clone(self): ...


class MemoryBackend:
    """Store facts in a process-local set."""

    def __init__(self):
        self._facts: set[Fact] = set()

    def matching(self, predicate, subject=None):
        """Return facts matching predicate and optional subject."""
        return tuple(
            fact for fact in self._facts if fact.predicate == predicate and (subject is None or fact.subject == subject)
        )

    def matching_all(self):
        """Return all stored facts."""
        return tuple(self._facts)

    def clone(self):
        """Return an independent copy of this fact store."""
        copy = type(self)()
        copy._facts = set(self._facts)
        return copy

    def assert_fact(self, fact):
        """Store a fact."""
        self._facts.add(fact)

    def retract_fact(self, fact):
        """Remove a fact when present."""
        self._facts.discard(fact)


class SchemaError(ValueError):
    """An invalid schema declaration."""


@dataclass
class OpResult:
    """The success, refusal reason, and optional ID of an operation."""

    ok: bool
    reason: str = ""
    id: str | None = None


@dataclass(frozen=True)
class BatchItem:
    """One temporary reference and its requested creation parameters."""

    ref: str
    name: str
    kind: str = "thing"
    parent_id: str | None = None
    parent_ref: str | None = None
    under: bool = False
    fixed: bool = False


@dataclass(frozen=True)
class BatchResult:
    """The result of an all-or-nothing batch creation."""

    ok: bool
    reason: str = ""
    ref: str | None = None
    ids: dict[str, str] = field(default_factory=dict)


@dataclass
class _Entity:
    id: str
    name: str
    kind: str
    aliases: tuple[str, ...] = ()
    owner: str | None = None
    parent: str | None = None
    fixed: bool = False
    openable: bool = False
    open: bool = False
    captive: bool = False
    hidden: bool = False
    axes: tuple[dict[str, Any], ...] = ()
    enterable: bool | None = None
    enter_pole: str | None = None
    seat_for: str | None = None
    opens: tuple[str, ...] = ()
    positions: tuple[str, ...] = ()
    view: tuple[dict[str, Any], ...] = ()
    contents_complete: bool = False
    description: str | None = None
    scoped_aliases: tuple[str, ...] = ()
    background: bool = False


def _slug(text):
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def _ancestors(kinds, kind):
    result = {kind}
    for parent_kind in kinds[kind]:
        result |= _ancestors(kinds, parent_kind)
    return result


class WorldSchema:
    """Hold static kinds and declared entities."""

    def __init__(self, kinds, entities, kind_enterable=None):
        self.kinds, self.entities = kinds, entities
        self.kind_enterable = dict(kind_enterable or {})
        self._ancestor_cache = {}

    def ancestors(self, kind: str) -> frozenset[str]:
        """Return the kind and all of its ancestors, cached for this schema."""
        if kind not in self._ancestor_cache:
            self._ancestor_cache[kind] = frozenset(_ancestors(self.kinds, kind))
        return self._ancestor_cache[kind]

    def kind_is(self, kind: str, ancestor: str) -> bool:
        """Return whether a known kind is or descends from an ancestor kind."""
        return kind in self.kinds and ancestor in self.ancestors(kind)

    def can_represent(self, relation: str, subject_kind: str, object_kind: str | None = None) -> OpResult:
        """Return whether the schema can represent a relation between entities of the given kinds."""
        relations = {"exist", "hold", "reach", "hidden", "seated", "companion", "axis", "know"}
        if relation not in relations:
            return OpResult(False, f"unknown relation {relation}")
        for kind in (subject_kind, object_kind):
            if kind is not None and kind not in self.kinds:
                return OpResult(False, f"unknown kind {kind}")

        if relation == "exist" or relation == "axis":
            return OpResult(True)
        if relation == "hold":
            if object_kind is None:
                return OpResult(False, "hold needs an object kind")
            if not self.kind_is(subject_kind, "thing"):
                return OpResult(False, "hold needs a thing subject")
            if not self.kind_is(object_kind, "character"):
                return OpResult(False, "hold needs a character object")
        elif relation == "reach":
            if object_kind is None:
                return OpResult(False, "reach needs an object kind")
            if not self.kind_is(subject_kind, "character"):
                return OpResult(False, "reach needs a character subject")
            if not self.kind_is(object_kind, "area"):
                return OpResult(False, "reach needs an area object")
        elif relation == "hidden":
            if object_kind is None:
                return OpResult(False, "hidden needs an object kind")
            if not self.kind_is(subject_kind, "thing"):
                return OpResult(False, "hidden needs a thing subject")
            if not self.kind_is(object_kind, "thing"):
                return OpResult(False, "hidden needs a thing object")
        elif relation == "seated":
            if object_kind is None:
                return OpResult(False, "seated needs an object kind")
            if not self.kind_is(subject_kind, "character"):
                return OpResult(False, "seated needs a character subject")
            if not (
                self.kind_is(object_kind, "container")
                or self.kind_is(object_kind, "supporter")
                or self.kind_enterable.get(object_kind, False)
            ):
                return OpResult(False, "seated needs an enterable object")
        elif relation == "companion":
            if object_kind is None:
                return OpResult(False, "companion needs an object kind")
            if not self.kind_is(subject_kind, "character"):
                return OpResult(False, "companion needs a character subject")
            if not self.kind_is(object_kind, "character"):
                return OpResult(False, "companion needs a character object")
        elif relation == "know" and not self.kind_is(subject_kind, "character"):
            return OpResult(False, "know needs a character subject")
        return OpResult(True)

    def is_fixed(self, entity_id: str) -> bool:
        """Return an entity's effective fixed flag."""
        entity = self.entities.get(entity_id)
        return bool(entity and entity.fixed)

    def related_areas(self, area_id: str) -> frozenset[str]:
        """Return an area, its declared ancestors, and its declared descendants."""
        area_entities = tuple(entity for entity in self.entities.values() if self.kind_is(entity.kind, "area"))
        related = {area_id}
        current = self.entities.get(area_id)
        seen = set()
        while current is not None and current.parent is not None and current.id not in seen:
            seen.add(current.id)
            related.add(current.parent)
            current = self.entities.get(current.parent)

        descendants = {area_id}
        changed = True
        while changed:
            changed = False
            for entity in area_entities:
                if entity.parent in descendants and entity.id not in descendants:
                    descendants.add(entity.id)
                    changed = True
        related.update(descendants)
        return frozenset(related)

    def area_ancestors(self, area_id: str) -> frozenset[str]:
        """Return declared area parents, excluding the requested area itself."""
        ancestors = set()
        current = self.entities.get(area_id)
        seen = set()
        while current is not None and current.parent is not None and current.id not in seen:
            seen.add(current.id)
            ancestors.add(current.parent)
            current = self.entities.get(current.parent)
        ancestors.discard(area_id)
        return frozenset(ancestors)

    @classmethod
    def from_data(cls, data: Mapping):
        """Validate mappings and return a schema, or raise :class:`SchemaError`."""
        kinds = dict(BASE_KINDS)
        kind_enterable = {"vehicle": True}
        kind_fixed = {}
        kind_ids = set()
        for kind_data in data.get("kinds", []):
            kind_id = kind_data.get("id")
            if not kind_id or kind_id in kinds or kind_id in kind_ids:
                raise SchemaError("invalid or duplicate story kind")
            kind_ids.add(kind_id)
            kinds[kind_id] = tuple(kind_data.get("is", []))
            kind_enterable[kind_id] = bool(kind_data.get("enterable", False))
            if "fixed" in kind_data:
                if not isinstance(kind_data["fixed"], bool):
                    raise SchemaError("kind fixed must be boolean")
                kind_fixed[kind_id] = kind_data["fixed"]
        if any(parent not in kinds for parents in kinds.values() for parent in parents):
            raise SchemaError("unknown kind parent")

        def visit(kind, path=()):
            if kind in path:
                raise SchemaError("cycle among kinds")
            for parent_kind in kinds[kind]:
                visit(parent_kind, path + (kind,))

        for kind in kinds:
            visit(kind)
        schema = cls(kinds, {}, kind_enterable)
        for kind, enterable in kind_enterable.items():
            if enterable and not any(ancestor in schema.ancestors(kind) for ancestor in ("container", "supporter")):
                raise SchemaError("enterable kinds must be containers or supporters")
        entities = {}
        raw_entities = list(data.get("entities", []))
        for entity_data in raw_entities:
            entity_id, kind = entity_data.get("id"), entity_data.get("kind")
            if not entity_id or entity_id in entities or kind not in kinds:
                raise SchemaError("invalid entity declaration")
            raw_view = entity_data.get("view", [])
            if not isinstance(raw_view, list):
                raise SchemaError("view must be a list")
            view = []
            for view_data in raw_view:
                if not isinstance(view_data, Mapping):
                    raise SchemaError("view entries must be mappings")
                from_id = view_data.get("from")
                if not isinstance(from_id, str) or not from_id:
                    raise SchemaError("view from must name an entity")
                blocked_by = view_data.get("blocked_by")
                if blocked_by is not None:
                    if not isinstance(blocked_by, Mapping):
                        raise SchemaError("view blocked_by must be a mapping")
                    axis_name, pole = blocked_by.get("axis"), blocked_by.get("pole")
                    if not isinstance(axis_name, str) or not axis_name:
                        raise SchemaError("view blocked_by axis must name an axis")
                    if not isinstance(pole, str) or not pole:
                        raise SchemaError("view blocked_by pole must name a pole")
                    blocked_by = {"axis": axis_name, "pole": pole}
                view.append({"from": from_id, "blocked_by": blocked_by})
            contents_complete = entity_data.get("contents_complete", False)
            if not isinstance(contents_complete, bool):
                raise SchemaError("contents_complete must be boolean")
            description = entity_data.get("description")
            if description is not None and (
                not isinstance(description, str) or not description.strip() or not 1 <= len(description) <= 300
            ):
                raise SchemaError("description must be 1 to 300 non-blank characters")
            axes = []
            for axis_data in entity_data.get("axes", []):
                poles = axis_data.get("poles", [])
                if len(poles) != 2 or poles[0] == poles[1]:
                    raise SchemaError("axis needs two distinct poles")
                axes.append(
                    {
                        "name": poles[0],
                        "poles": tuple(poles),
                        "aliases": dict(axis_data.get("aliases", {})),
                        "initial": axis_data.get("initial", poles[0]),
                    }
                )
            fixed = entity_data.get("fixed")
            if fixed is None:

                def declared_fixed(current, seen=()):
                    if current in seen:
                        return None
                    if current in kind_fixed:
                        return kind_fixed[current]
                    for parent in kinds[current]:
                        value = declared_fixed(parent, (*seen, current))
                        if value is not None:
                            return value
                    return None

                fixed = declared_fixed(kind)
            if fixed is None:
                fixed = any(default_kind in schema.ancestors(kind) for default_kind in ("furniture", "opening"))
            opens = entity_data.get("opens", [])
            if not isinstance(opens, (list, tuple)):
                raise SchemaError(f"entity '{entity_id}' opens must be a list")
            if any(not isinstance(target_id, str) or not target_id for target_id in opens):
                raise SchemaError(f"entity '{entity_id}' opens contains an invalid entity id")
            entities[entity_id] = _Entity(
                entity_id,
                entity_data.get("name", ""),
                kind,
                tuple(entity_data.get("aliases", [])),
                entity_data.get("owner"),
                entity_data.get("parent"),
                fixed,
                entity_data.get("openable", False),
                entity_data.get("open", False),
                entity_data.get("captive", False),
                entity_data.get("hidden", False),
                tuple(axes),
                entity_data.get("enterable"),
                entity_data.get("enter_pole"),
                entity_data.get("seat_for"),
                tuple(opens),
                (),
                tuple(view),
                contents_complete,
                description,
                tuple(entity_data.get("scoped_aliases", ())),
                False,
            )
        for entity in list(entities.values()):
            if entity.parent and (
                "area" not in schema.ancestors(entity.kind)
                or entity.parent not in entities
                or "area" not in schema.ancestors(entities[entity.parent].kind)
            ):
                raise SchemaError("area parent is not an area")
            if entity.owner and (
                entity.owner not in entities or "character" not in schema.ancestors(entities[entity.owner].kind)
            ):
                raise SchemaError("unknown owner")
            source = next(item for item in raw_entities if item.get("id") == entity.id)
            if "positions" in source:
                positions = source["positions"]
                if (
                    not isinstance(positions, (list, tuple))
                    or not positions
                    or any(not isinstance(position, str) or not position for position in positions)
                    or len(set(positions)) != len(positions)
                    or not schema.kind_is(entity.kind, "supporter")
                ):
                    raise SchemaError("invalid seat positions")
                entity.positions = tuple(positions)
            if entity.enterable is True and not any(
                entity_kind in schema.ancestors(entity.kind) for entity_kind in ("container", "supporter")
            ):
                raise SchemaError("enterable entities must be containers or supporters")
            if entity.enter_pole is not None:
                if not (
                    entity.enterable
                    if entity.enterable is not None
                    else any(kind_enterable.get(ancestor, False) for ancestor in schema.ancestors(entity.kind))
                ):
                    raise SchemaError("enter_pole requires an enterable entity")
                if entity.enter_pole not in {pole for axis in entity.axes for pole in axis["poles"]}:
                    raise SchemaError("enter_pole must name a pole of an entity axis")
            if entity.seat_for is not None:
                if entity.seat_for not in entities:
                    raise SchemaError("seat_for names an unknown entity")
                if not (
                    entity.enterable
                    if entity.enterable is not None
                    else any(kind_enterable.get(ancestor, False) for ancestor in schema.ancestors(entity.kind))
                ):
                    raise SchemaError("seat_for requires an enterable entity")
            for content_name in source.get("contents", []):
                content_id = f"{entity.id}_{_slug(content_name)}"
                if content_id in entities:
                    raise SchemaError("duplicate expanded content")
                entities[content_id] = _Entity(content_id, content_name, "thing", parent=entity.id)
        authored_forms = {
            form.casefold()
            for entity_data in raw_entities
            for form in (
                entity_data.get("name", ""),
                *entity_data.get("aliases", ()),
                *entity_data.get("scoped_aliases", ()),
            )
        }
        for area in tuple(entities.values()):
            if not schema.kind_is(area.kind, "area"):
                continue
            room_kind = next((source.get("room_kind") for source in raw_entities if source.get("id") == area.id), None)
            if room_kind not in BACKGROUND_PRESETS:
                continue
            removed = {
                str(value).casefold()
                for value in next(
                    (source.get("background_remove", ()) for source in raw_entities if source.get("id") == area.id),
                    (),
                )
            }
            for name, kind, aliases, openable, open in BACKGROUND_PRESETS[room_kind]:
                if name.casefold() in authored_forms or name.casefold() in removed:
                    continue
                available_aliases = tuple(
                    alias
                    for alias in aliases
                    if alias.casefold() not in authored_forms and alias.casefold() not in removed
                )
                entity_id = f"__background_{_slug(name)}_{area.id}"
                if entity_id in entities:
                    raise SchemaError("duplicate background entity")
                entities[entity_id] = _Entity(
                    entity_id,
                    name,
                    kind,
                    scoped_aliases=available_aliases,
                    parent=area.id,
                    fixed=True,
                    openable=openable,
                    open=open,
                    background=True,
                )
                for content_name, content_aliases in BACKGROUND_CONTENTS.get(name, ()):
                    if content_name.casefold() in authored_forms or content_name.casefold() in removed:
                        continue
                    content_id = f"{entity_id}_{_slug(content_name)}"
                    entities[content_id] = _Entity(
                        content_id,
                        content_name,
                        "thing",
                        scoped_aliases=tuple(
                            alias for alias in content_aliases if alias.casefold() not in authored_forms | removed
                        ),
                        parent=entity_id,
                        background=True,
                    )
        for entity in entities.values():
            for target_id in entity.opens:
                if target_id == entity.id:
                    raise SchemaError(f"entity '{entity.id}' opens itself '{target_id}'")
                target = entities.get(target_id)
                if target is None:
                    raise SchemaError(f"entity '{entity.id}' opens an unknown entity '{target_id}'")
                if not any(set(axis["poles"]) == {"locked", "unlocked"} for axis in target.axes):
                    raise SchemaError(f"entity '{entity.id}' opens non-lockable entity '{target_id}'")
        axis_poles = {}
        for entity in entities.values():
            if entity.openable:
                axis_poles.setdefault("open", set()).update(("open", "closed"))
                axis_poles.setdefault(entity.id, set()).update(("open", "closed"))
            if entity.axes:
                axis_poles.setdefault(entity.id, set()).update(pole for axis in entity.axes for pole in axis["poles"])
            for axis in entity.axes:
                axis_poles.setdefault(axis["name"], set()).update(axis["poles"])
        for entity in entities.values():
            for view_data in entity.view:
                if view_data["from"] not in entities:
                    raise SchemaError(f"view from references unknown entity: {view_data['from']}")
                blocked_by = view_data["blocked_by"]
                if blocked_by is not None:
                    axis_name, pole = blocked_by["axis"], blocked_by["pole"]
                    if axis_name not in axis_poles:
                        raise SchemaError(f"view blocked_by references unknown axis: {axis_name}")
                    if pole not in axis_poles[axis_name]:
                        raise SchemaError(f"view blocked_by references unknown pole: {pole}")
        schema.entities = entities
        return schema


class World(MemoryWorldMixin, IncidentalWorldMixin):
    """Read and mutate a world whose only mutable state is in its backend."""

    def __init__(self, schema, backend, *, make_fact=Fact, resolver: Callable | None = None):
        self.schema, self.backend, self.make_fact, self.resolver = schema, backend, make_fact, resolver
        self._name_index_cache = None
        self._name_index_cache_backend = None
        self._name_index_cache_version = None

    def export_state(self) -> dict:
        """Return the deterministic, world-only state snapshot."""
        from .state_export import export_state

        return export_state(self)

    def import_state(self, state: dict) -> OpResult:
        """Replace world facts with a validated state snapshot."""
        from .state_export import import_state

        return import_state(self, state)

    def entry_problems(self, protagonist_id: str, location_id: str) -> tuple[str, ...]:
        """Return violations of the invariants required for scene entry."""
        from .state_export import entry_problems

        return entry_problems(self, protagonist_id, location_id)

    # Encoding: identity and free text are values; short keys are objects.
    def _fact(self, predicate, subject, object_value=None, value=None):
        return self.make_fact(predicate=predicate, subject=subject, object=object_value, value=value)

    def _facts(self, predicate, subject=None):
        return tuple(fact for fact in self.backend.matching(predicate, subject) if fact.predicate.startswith("wk_"))

    def _value(self, predicate, subject):
        facts = self._facts(predicate, subject)
        return facts[0].value if facts else None

    def _replace(self, predicate, subject, object_value=None, value=None):
        for fact in self._facts(predicate, subject):
            self.backend.retract_fact(fact)
        self.backend.assert_fact(self._fact(predicate, subject, object_value, value))

    def _replace_if_absent(self, predicate, subject, object_value=None, value=None):
        if not self._facts(predicate, subject):
            self.backend.assert_fact(self._fact(predicate, subject, object_value, value))

    def _replace_axis(self, entity_id, axis_name, pole):
        for fact in self._facts("wk_axis", entity_id):
            if fact.object == axis_name:
                self.backend.retract_fact(fact)
        self.backend.assert_fact(self._fact("wk_axis", entity_id, axis_name, pole))

    def _add(self, predicate, subject, object_value=None, value=None):
        if not any(fact.object == object_value and fact.value == value for fact in self._facts(predicate, subject)):
            self.backend.assert_fact(self._fact(predicate, subject, object_value, value))

    def _entity(self, entity_id):
        if entity_id in self.schema.entities:
            return self.schema.entities[entity_id]
        if entity_id in self._fact_ids():
            return _Entity(
                entity_id,
                self._value("wk_name", entity_id) or "",
                self._value("wk_kind", entity_id) or "thing",
                owner=self._value("wk_owner", entity_id),
                parent=self._value("wk_parent", entity_id),
                fixed=bool(self._facts("wk_fixed", entity_id)),
            )
        return None

    def _is_a(self, entity_id, kind):
        entity = self._entity(entity_id)
        return bool(entity and kind in self.schema.ancestors(entity.kind))

    def _fact_ids(self):
        return {fact.subject for fact in self._facts("wk_kind")}

    def _ids(self):
        return set(self.schema.entities) | self._fact_ids()

    def _axes(self, entity_id):
        entity = self._entity(entity_id)
        if not entity:
            return ()
        axes = []
        if entity.openable:
            axes.append({"name": "open", "poles": ("open", "closed"), "aliases": {}})
        if self._is_a(entity_id, "character"):
            axes.append({"name": "captive", "poles": ("captive", "free"), "aliases": {}})
        axes.extend(entity.axes)
        return tuple(axes)

    def entity_ids(self):
        """Return all declared and dynamically created entity IDs in order."""
        return tuple(sorted(self._ids()))

    def matching_ids(self, name) -> tuple[str, ...]:
        """Return every entity whose name forms match without consulting a resolver."""
        if not isinstance(name, str) or not name.strip():
            return ()
        return tuple(self._matching_ids(name))

    def matching_ids_loose(self, name):
        """Exact name matches; when there are none, the matches for the name with a final plural s added or removed on its last word."""
        matches = self.matching_ids(name)
        if matches or not isinstance(name, str) or not name.strip():
            return matches

        words = name.split()
        last_word = words[-1]
        variants = []
        if len(last_word) > 2 and last_word.endswith("s"):
            variants.append(last_word[:-1])
        if not last_word.endswith("s") or variants:
            variants.append(last_word + "s")
        for variant in variants:
            matches = self.matching_ids(" ".join((*words[:-1], variant)))
            if matches:
                return matches
        return ()

    def extended_name_match(self, name, candidate_ids):
        """Match a shortened, re-worded name to exactly one candidate entity."""

        def normalized_words(value):
            if not isinstance(value, str):
                return ()
            words = value.casefold().replace("-", " ").split()
            if words and words[0] in {"a", "an", "the"}:
                words = words[1:]
            if words and words[0].endswith("'s"):
                words = words[1:]
            return tuple(words)

        player_words = normalized_words(name)
        if len(player_words) < 2:
            return None

        def same_last_word(left, right):
            if left == right:
                return True
            return (len(left) > 2 and left.endswith("s") and left[:-1] == right) or (
                len(right) > 2 and right.endswith("s") and right[:-1] == left
            )

        def is_subsequence(words):
            position = 0
            for word in words[:-1]:
                if position == len(player_words) - 1:
                    break
                if word == player_words[position]:
                    position += 1
            return position == len(player_words) - 1

        matches = set()
        for entity_id in candidate_ids:
            for entity_name in self.names(entity_id):
                entity_words = normalized_words(entity_name)
                if entity_words and same_last_word(player_words[-1], entity_words[-1]) and is_subsequence(entity_words):
                    matches.add(entity_id)
                    break
            if len(matches) > 1:
                return None
        return next(iter(matches), None) if len(matches) == 1 else None

    def perceivable_ids(self, observer_id) -> frozenset[str]:
        """Return the entities available to a character observer."""
        if not self.exists(observer_id) or not self.is_a(observer_id, "character"):
            return frozenset()
        visible = set()
        for entity_id in self.entity_ids():
            if entity_id != observer_id and not (
                self.can_reach(observer_id, entity_id).ok or observer_id in self.chain(entity_id)
            ):
                continue
            if entity_id != observer_id and any(
                self.is_hidden(ancestor) or self.status(ancestor) == "missing"
                for ancestor in (entity_id, *self.chain(entity_id))
                if ancestor != observer_id
            ):
                continue
            visible.add(entity_id)
        visible.add(observer_id)
        return frozenset(visible)

    def scene_view(self, observer_id) -> tuple[ViewEntry, ...]:
        """Return the sorted, non-area scene entries available to an observer."""
        entries = []
        visible_ids = set(self.perceivable_ids(observer_id))
        observer_area = self.area(observer_id)
        if observer_area is not None:
            visible_ids.update(
                entity_id
                for entity_id in self.entity_ids()
                if self.is_a(entity_id, "thing")
                and self.area(entity_id) == observer_area
                and self.is_known_shut_away(entity_id)
            )
        for entity_id in sorted(visible_ids):
            if self.is_a(entity_id, "area"):
                continue
            values = self.axis_values(entity_id)
            axes = tuple(
                (axis["name"], values[axis["name"]], axis["poles"])
                for axis in sorted(self.axis_definitions(entity_id), key=lambda axis: axis["name"])
                if axis["name"] in values
            )
            seats = ()
            if self._is_seat(entity_id):
                occupants = sorted(self._seat_occupants(entity_id))
                seats = tuple(
                    (position, next((occupant for occupant in occupants if self.seat_side(occupant) == position), None))
                    for position in self._seat_slots(entity_id)
                )
            entries.append(
                ViewEntry(
                    entity_id,
                    self.parent(entity_id),
                    self.relation(entity_id),
                    axes,
                    self.status(entity_id),
                    self.conditions(entity_id),
                    seats,
                )
            )
        return tuple(entries)

    def placed_people(self, observer_id) -> tuple[tuple[str, str], ...]:
        return tuple(
            (entry.entity_id, text)
            for entry in self.scene_view(observer_id)
            if (self.is_a(entry.entity_id, "character") or self.is_a(entry.entity_id, "group"))
            and isinstance(text := self.place_text(entry.entity_id), str)
            and text
        )

    def has_free_place(self, entity_id) -> bool:
        """Return whether an entity offers an unoccupied place to sit or enter."""
        if not self.exists(entity_id) or self.is_hidden(entity_id):
            return False
        if self._is_seat(entity_id):
            return len(self._seat_occupants(entity_id)) < len(self._seat_slots(entity_id))
        if self._is_a(entity_id, "vehicle"):
            seats = self._all_vehicle_seats(entity_id)
            return not seats or any(self.has_free_place(seat_id) for seat_id in seats)
        return False

    def can_change_hands(self, thing_id, observer_id, fixed_ids=()) -> bool:
        """Return whether an observer can plausibly pass or take a thing."""
        if (
            not self.is_a(thing_id, "thing")
            or self.is_a(thing_id, "vehicle")
            or thing_id not in self.perceivable_ids(observer_id)
            or self.is_hidden(thing_id)
            or self.relation(thing_id) == "part_of"
            or self.fixed_in_view(thing_id, observer_id, fixed_ids)
        ):
            return False
        holder = self.holder(thing_id)
        if holder is None:
            return True
        return any(
            candidate != holder and self.is_a(candidate, "character") and not self.is_a(candidate, "group")
            for candidate in self.perceivable_ids(observer_id)
        )

    def named_in(self, text, ids, *, extra_names=None, replaced_names=None) -> frozenset[str]:
        """Return known IDs whose whole names occur in text."""
        extra_names = {} if extra_names is None else extra_names
        replaced_names = {} if replaced_names is None else replaced_names
        normalized_text = re.sub(r"\s+", " ", str(text).replace("’", "'")).casefold()
        occurrences = []
        for entity_id in ids:
            if not self.exists(entity_id):
                continue
            names = replaced_names.get(entity_id, self.names(entity_id))
            names = (*names, *extra_names.get(entity_id, ()))
            for name in names:
                normalized_name = re.sub(r"\s+", " ", str(name).replace("’", "'")).strip().casefold()
                if not normalized_name:
                    continue
                variants = [normalized_name]
                if self._is_a(entity_id, "character") or self._is_a(entity_id, "group"):
                    words = normalized_name.split(maxsplit=1)
                    if words and words[0] in {"a", "an", "the"} and len(words) == 2 and len(words[1]) >= 3:
                        variants.append(words[1])
                for variant in variants:
                    plural = (
                        r"(?P<plural>s|es)?"
                        if self._is_a(entity_id, "character") or self._is_a(entity_id, "group")
                        else ""
                    )
                    pattern = rf"(?<![\w]){re.escape(variant)}{plural}(?P<possessive>'s)?(?![\w'])"
                    for match in re.finditer(pattern, normalized_text):
                        name_end = match.start() + len(variant) + len(match.groupdict().get("plural") or "")
                        occurrences.append((entity_id, match.start(), match.end(), name_end))
        return frozenset(
            entity_id
            for entity_id, start, end, name_end in occurrences
            if not any(
                other_id != entity_id
                and other_start <= start
                and end <= other_end
                and (other_start < start or end < other_end)
                and not (other_start == start and normalized_text[name_end : name_end + 2] == "'s")
                for other_id, other_start, other_end, _other_name_end in occurrences
            )
        )

    def left_things_on_named_places(self, command, initial_world, observer_id, published_text=""):
        """Return visible things newly left on a place named by the command."""
        place_ids = self.named_in(
            command,
            (
                entity_id
                for entity_id in self.entity_ids()
                if self.is_a(entity_id, "area") or self.is_a(entity_id, "furniture")
            ),
        )
        named_text = str(published_text).casefold()
        result = []
        for place_id in sorted(place_ids):
            for thing_id in self.contents(place_id):
                if (
                    not self.is_a(thing_id, "thing")
                    or self.is_hidden(thing_id)
                    or not self.is_visible(thing_id)
                    or thing_id not in self.perceivable_ids(observer_id)
                    or (initial_world.exists(thing_id) and initial_world.parent(thing_id) == place_id)
                    or any(name.casefold() in named_text for name in self.names(thing_id))
                ):
                    continue
                result.append((self.name(thing_id), self.name(place_id)))
        return tuple(result)

    def people_elsewhere(self, observer_id, ids, areas) -> frozenset[str]:
        """Return visible people in the given areas other than the observer's area."""
        observer_area = self.area(observer_id)
        observer_ancestors = self.chain(observer_area)
        return frozenset(
            entity_id
            for entity_id in ids
            if self.exists(entity_id)
            and (self._is_a(entity_id, "character") or self._is_a(entity_id, "group"))
            and not self.is_hidden(entity_id)
            and (area := self.area(entity_id)) in areas
            and area != observer_area
            and area not in observer_ancestors
        )

    def with_contents(self, ids, among) -> frozenset[str]:
        """Return IDs and members of ``among`` nested inside any of them."""
        known = {entity_id for entity_id in ids if self.exists(entity_id)}
        return frozenset(
            known | {entity_id for entity_id in among if any(parent in known for parent in self.chain(entity_id))}
        )

    def custody(self, entity_ids) -> tuple[tuple[str, str], ...]:
        """Return visible, held things and their containing character."""
        result = {}
        for entity_id in entity_ids:
            if (
                not self.exists(entity_id)
                or self.is_a(entity_id, "character")
                or self.is_a(entity_id, "area")
                or any(
                    self.is_hidden(item) or self.status(item) == "missing"
                    for item in (entity_id, *self.chain(entity_id))
                )
            ):
                continue
            holder = self.holder(entity_id)
            if holder is not None:
                result[entity_id] = holder
        return tuple(sorted(result.items()))

    def areas_by_closeness(self, origin_id, area_ids) -> tuple[str, ...]:
        """Return candidate areas ordered by their tree distance from an origin area."""
        if not self.is_a(origin_id, "area"):
            return ()
        origin_path = (origin_id,) + self.chain(origin_id)
        candidates = {area_id for area_id in area_ids if self.is_a(area_id, "area") and area_id != origin_id}
        distances = []
        for candidate in candidates:
            candidate_path = (candidate,) + self.chain(candidate)
            common = next((index for index, ancestor in enumerate(origin_path) if ancestor in candidate_path), None)
            if common is None:
                distances.append((float("inf"), candidate))
            else:
                distances.append((common + candidate_path.index(origin_path[common]), candidate))
        return tuple(candidate for _, candidate in sorted(distances, key=lambda item: (item[0], item[1])))

    def axis_definitions(self, entity_id):
        """Return the named axes, poles, and aliases declared for an entity."""
        return tuple(
            {
                "name": axis["name"],
                "poles": tuple(axis["poles"]),
                "aliases": dict(axis["aliases"]),
            }
            for axis in self._axes(entity_id)
        )

    def is_openable(self, entity_id):
        """Return whether an entity can be opened and closed."""
        entity = self._entity(entity_id)
        return bool(entity and entity.openable)

    def opens(self, entity_id) -> tuple[str, ...]:
        """Return the declared and dynamic targets opened by an entity."""
        entity = self._entity(entity_id)
        if entity is None:
            return ()
        dynamic = (fact.object for fact in self._facts("wk_opens", entity_id) if fact.object is not None)
        return tuple(sorted({*entity.opens, *dynamic}))

    def keys_for(self, target_id) -> tuple[str, ...]:
        """Return entities that open a target, in ID order."""
        declared = {entity.id for entity in self.schema.entities.values() if target_id in entity.opens}
        dynamic = {fact.subject for fact in self._facts("wk_opens") if fact.object == target_id}
        return tuple(sorted(declared | dynamic))

    def key_held_for(self, target_id, by) -> str | None:
        """Return the first tied key held by an entity for a target."""
        if by is None or not self.exists(target_id) or not self.exists(by):
            return None
        return next((key_id for key_id in self.keys_for(target_id) if self.holds(by, key_id)), None)

    def is_lockable(self, entity_id) -> bool:
        """Return whether an entity declares a locked/unlocked axis."""
        return any(set(axis["poles"]) == {"locked", "unlocked"} for axis in self._axes(entity_id))

    def set_opens(self, key_id, target_id) -> OpResult:
        """Tie an entity to a lockable target it may open."""
        if not self.exists(key_id):
            return self._bad("unknown key")
        if not self.exists(target_id):
            return self._bad("unknown target")
        if key_id == target_id:
            return self._bad("key cannot open itself")
        if not self.is_lockable(target_id):
            return self._bad("target is not lockable")
        self._add("wk_opens", key_id, object_value=target_id)
        return OpResult(True, id=key_id)

    def lock_state(self, entity_id) -> str | None:
        """Return a lockable entity's current locked/unlocked pole."""
        if not self.is_lockable(entity_id):
            return None
        axis = next(axis for axis in self._axes(entity_id) if set(axis["poles"]) == {"locked", "unlocked"})
        state = self.axis_values(entity_id).get(axis["name"])
        return state if state in {"locked", "unlocked"} else None

    def unlock(self, key_id, target_id, *, by) -> OpResult:
        """Unlock a tied lockable target with a held key."""
        if not self.exists(key_id) or target_id not in self.opens(key_id):
            return self._bad("key does not open that")
        if not self.is_lockable(target_id):
            return self._bad("target is not lockable")
        if self.holder(key_id) != by:
            return self._bad("key is not held")
        if self.lock_state(target_id) == "unlocked":
            return self._bad("already unlocked")
        if self.lock_state(target_id) != "locked":
            return self._bad("target state is unknown")
        return self.set_axis(target_id, "unlocked")

    def lock(self, key_id, target_id, *, by) -> OpResult:
        """Lock a tied lockable target with a held key."""
        if not self.exists(key_id) or target_id not in self.opens(key_id):
            return self._bad("key does not open that")
        if not self.is_lockable(target_id):
            return self._bad("target is not lockable")
        if self.holder(key_id) != by:
            return self._bad("key is not held")
        if self.lock_state(target_id) == "locked":
            return self._bad("already locked")
        if self.lock_state(target_id) != "unlocked":
            return self._bad("target state is unknown")
        return self.set_axis(target_id, "locked")

    def seed(self):
        """Write missing initial facts without overwriting played state."""
        first_seed = not self._facts("wk_seeded", "__world__")
        for entity in self.schema.entities.values():
            self._seed_entity(entity, first_seed)
        self._replace_if_absent("wk_seeded", "__world__", value="true")
        return OpResult(True)

    def _seed_entity(self, entity, first_seed):
        """Write one declaration's initial facts, preserving existing facts."""
        if first_seed and entity.hidden:
            self._replace_if_absent("wk_hidden", entity.id, "true")
        if entity.parent:
            self._replace_if_absent("wk_parent", entity.id, value=entity.parent)
            self._replace_if_absent("wk_relation", entity.id, value="in")
        if entity.openable:
            self._seed_axis(entity.id, "open", "open" if entity.open else "closed")
        if self._is_a(entity.id, "character"):
            self._seed_axis(entity.id, "captive", "captive" if entity.captive else "free")
        for axis in entity.axes:
            self._seed_axis(entity.id, axis["name"], axis["initial"])

    def retire_things(self, root_ids, open_area_ids) -> tuple[str, ...]:
        """Reset or remove placed things that are no longer in the live world."""
        thing_ids = {
            entity_id
            for entity_id in self._ids()
            if self._is_a(entity_id, "thing")
            and not any(self._is_a(entity_id, kind) for kind in ("area", "character", "group"))
        }

        def has_place(entity_id):
            return bool(
                self._facts("wk_parent", entity_id)
                or self._facts("wk_place_text", entity_id)
                or self._facts("wk_unplaced", entity_id)
            )

        placed = {entity_id for entity_id in thing_ids if has_place(entity_id)}
        roots = set(root_ids) & thing_ids
        open_areas = set(open_area_ids) & {entity_id for entity_id in self._ids() if self._is_a(entity_id, "area")}
        actors = {
            entity_id
            for entity_id in self._ids()
            if self._is_a(entity_id, "character") or self._is_a(entity_id, "group")
        }
        placed_actors = {entity_id for entity_id in actors if has_place(entity_id)}
        changed = True
        while changed:
            changed = False
            companions = {
                fact.subject
                for fact in self._facts("wk_companion")
                if fact.object in placed_actors and fact.subject in actors
            }
            if not companions <= placed_actors:
                placed_actors.update(companions)
                changed = True

        base = set(roots)
        for entity_id in placed:
            chain = self.chain(entity_id)
            if any(ancestor in placed_actors for ancestor in chain) or self.area(entity_id) in open_areas:
                base.add(entity_id)
        for actor_id in placed_actors:
            base.update(
                ancestor
                for ancestor in self.chain(actor_id)
                if ancestor in thing_ids and not self._is_a(ancestor, "area")
            )

        kept = set(base)
        for entity_id in tuple(base):
            kept.update(descendant for descendant in self.descendants(entity_id) if descendant in thing_ids)
        for entity_id in tuple(kept):
            kept.update(ancestor for ancestor in self.chain(entity_id) if ancestor in thing_ids)

        retired = sorted(placed - kept)
        if not retired:
            return ()
        before = {entity_id: set(self._facts_for_subject(entity_id)) for entity_id in retired}
        deleted = set()
        for entity_id in retired:
            if self._facts("wk_kind", entity_id):
                deleted.add(entity_id)
                for fact in self._facts_for_subject(entity_id):
                    self.backend.retract_fact(fact)
                for fact in self._facts("wk_memory", "__world__"):
                    if fact.value == f"addition:{entity_id}":
                        self.backend.retract_fact(fact)
                continue
            entity = self.schema.entities.get(entity_id)
            if entity is None:
                continue
            for fact in before[entity_id]:
                self.backend.retract_fact(fact)
            self._seed_entity(entity, True)

        for fact in tuple(self.backend.matching("wk_parent")):
            if fact.value in deleted:
                self.backend.retract_fact(fact)
                for relation in self._facts("wk_relation", fact.subject):
                    self.backend.retract_fact(relation)

        return tuple(
            entity_id
            for entity_id in retired
            if entity_id in deleted or set(self._facts_for_subject(entity_id)) != before[entity_id]
        )

    def _facts_for_subject(self, entity_id):
        """Return all world facts belonging to one subject."""
        return tuple(
            fact
            for fact in self.backend.matching_all()
            if fact.subject == entity_id and fact.predicate.startswith("wk_")
        )

    def _seed_axis(self, entity_id, axis_name, initial):
        if not any(fact.object == axis_name for fact in self._facts("wk_axis", entity_id)):
            self._replace_axis(entity_id, axis_name, initial)

    def exists(self, entity_id):
        """Return whether an entity is declared or backed by a creation fact."""
        return self._entity(entity_id) is not None

    def unplaceable_move_reason(self, mover_id, target_id) -> str | None:
        """Return why a person cannot be put on or in that target, leaving her where she is."""
        if not (self.is_a(mover_id, "character") or self.is_a(mover_id, "group")):
            return None
        if target_id is None or not self.exists(target_id):
            return "no_such_place"
        if (
            self.is_a(target_id, "thing")
            and self.area(target_id) == self.area(mover_id)
            and not self.is_enterable(target_id)
        ):
            return "cannot_hold_person"
        return None

    def kind(self, entity_id):
        """Return an entity kind, or empty text for an unknown ID."""
        entity = self._entity(entity_id)
        return entity.kind if entity else ""

    def is_a(self, entity_id, kind):
        """Return whether an entity is of a kind or its ancestor."""
        return self._is_a(entity_id, kind)

    def declared_seat_of(self, entity_id) -> str | None:
        """Return the declared seat's supported entity, if any."""
        entity = self.schema.entities.get(entity_id)
        return entity.seat_for if entity else None

    def declared_enter_pole(self, entity_id) -> str | None:
        """Return the declared entity's enter pole, if any."""
        entity = self.schema.entities.get(entity_id)
        return entity.enter_pole if entity else None

    def is_declared_fixed(self, entity_id) -> bool:
        """Return whether a declared entity is fixed."""
        entity = self.schema.entities.get(entity_id)
        return bool(entity and entity.fixed)

    def is_fixed(self, entity_id) -> bool:
        """Return whether a declared or created entity is fixed."""
        entity = self._entity(entity_id)
        return bool(entity and entity.fixed)

    def is_declared_a(self, entity_id, kind) -> bool:
        """Return whether a declared entity is of a kind or its ancestor."""
        entity = self.schema.entities.get(entity_id)
        return bool(entity and self.schema.kind_is(entity.kind, kind))

    def declared_axes(self, entity_id):
        """Return the axes declared for an entity."""
        entity = self.schema.entities.get(entity_id)
        return entity.axes if entity else ()

    def declared_seat_ids(self) -> frozenset[str]:
        """Return IDs of all declared entities that have a seat target."""
        return frozenset(entity.id for entity in self.schema.entities.values() if entity.seat_for)

    def is_enterable(self, entity_id):
        """Return whether an entity can contain a character."""
        entity = self._entity(entity_id)
        if not entity or not self._is_a(entity_id, "thing"):
            return False
        if entity.enterable is not None:
            return entity.enterable
        return any(self.schema.kind_enterable.get(kind, False) for kind in self.schema.ancestors(entity.kind))

    def _is_seat(self, entity_id):
        return self._is_a(entity_id, "supporter") and self.is_enterable(entity_id)

    def seat_positions(self, seat_id) -> tuple[str, ...]:
        """Return explicitly named positions on a seat."""
        entity = self.schema.entities.get(seat_id)
        return tuple(entity.positions) if entity is not None and self._is_seat(seat_id) else ()

    def _seat_slots(self, seat_id):
        positions = self.seat_positions(seat_id)
        return positions or (None,)

    def _seat_occupants(self, seat_id):
        return tuple(
            entity_id
            for entity_id in self._ids()
            if (self._is_a(entity_id, "character") or self._is_a(entity_id, "group"))
            and self.parent(entity_id) == seat_id
        )

    def has_room(self, target_id, entity_id) -> bool:
        """Return whether an entity can take a position at a seat."""
        if self._is_a(target_id, "vehicle") and self._all_vehicle_seats(target_id):
            if self._is_a(entity_id, "character") and self.vehicle_aboard(entity_id) == target_id:
                return self.current_seat(entity_id) is not None
            return self._free_vehicle_seat(target_id, entity_id) is not None
        if not self._is_seat(target_id) or not (self._is_a(entity_id, "character") or self._is_a(entity_id, "group")):
            return True
        if self.parent(entity_id) == target_id:
            return True
        return len(self._seat_occupants(target_id)) < len(self._seat_slots(target_id))

    def _free_seat(self, holder_id, *, exclude_operating=False):
        candidates = []
        for seat_id in self.descendants(holder_id):
            if not self._is_seat(seat_id) or self.is_hidden(seat_id):
                continue
            if len(self._seat_occupants(seat_id)) >= len(self._seat_slots(seat_id)):
                continue
            if exclude_operating and self.declared_seat_of(seat_id) == holder_id:
                continue
            candidates.append(seat_id)
        return min(candidates) if candidates else None

    def _all_vehicle_seats(self, vehicle_id):
        return tuple(entity_id for entity_id in self.descendants(vehicle_id) if self._is_seat(entity_id))

    def _free_vehicle_seat(self, vehicle_id, entity_id, *, companions=False):
        seats = [seat for seat in self._all_vehicle_seats(vehicle_id) if not self.is_hidden(seat)]
        free = [
            seat
            for seat in seats
            if (
                self.has_room(seat, entity_id)
                if self.exists(entity_id)
                else len(self._seat_occupants(seat)) < len(self._seat_slots(seat))
            )
        ]
        operator = [seat for seat in free if self.declared_seat_of(seat) == vehicle_id]
        passengers = [seat for seat in free if self.declared_seat_of(seat) != vehicle_id]
        if companions or (self.owner(vehicle_id) is not None and self.owner(vehicle_id) != entity_id):
            ordered = sorted(passengers) + sorted(operator)
        else:
            ordered = sorted(operator) + sorted(passengers)
        return ordered[0] if ordered else None

    def seat_destination(self, entity_id, target_id) -> str | None:
        """Return a companion's best destination when a seat is full."""
        if self._is_a(target_id, "vehicle") and self._all_vehicle_seats(target_id):
            current = self.current_seat(entity_id)
            if current and self.vehicle_aboard(entity_id) == target_id:
                return current
            return self._free_vehicle_seat(target_id, entity_id) or self.area(target_id)
        if not self._is_seat(target_id) or self.has_room(target_id, entity_id):
            return target_id
        holder = next(
            (
                ancestor
                for ancestor in self.chain(target_id)
                if not self._is_seat(ancestor) and (self._is_a(ancestor, "area") or self.is_enterable(ancestor))
            ),
            None,
        )
        if holder is None or self._is_a(holder, "area"):
            return holder
        current = self.current_seat(entity_id)
        if self._is_a(holder, "vehicle") and current and self.vehicle_aboard(entity_id) == holder:
            return current
        destination = self._free_seat(holder, exclude_operating=True) or self._free_seat(holder)
        if destination:
            return destination
        return self.area(holder) if self._is_a(holder, "vehicle") else holder

    def vehicle_aboard(self, entity_id) -> str | None:
        """Return the nearest vehicle containing an entity."""
        if not self.exists(entity_id):
            return None
        return next((ancestor for ancestor in self.chain(entity_id) if self._is_a(ancestor, "vehicle")), None)

    def seat_side(self, entity_id) -> str | None:
        """Return the named side occupied by an entity, if it is seated."""
        seat_id = self.parent(entity_id)
        if not self._is_seat(seat_id):
            return None
        return next((fact.value for fact in self._facts("wk_side", entity_id) if fact.object == seat_id), None)

    def seats(self, entity_id):
        """Return visible enterable entities declared as seats for an entity."""
        return tuple(
            candidate.id
            for candidate in self.schema.entities.values()
            if candidate.seat_for == entity_id and self.is_visible(candidate.id)
        )

    def vehicle_seats(self, vehicle_id):
        """Return visible enterable supporter seats inside a vehicle."""
        seats = [entity_id for entity_id in self._all_vehicle_seats(vehicle_id) if self.is_visible(entity_id)]
        return tuple(sorted(seats, key=lambda seat: (self.declared_seat_of(seat) != vehicle_id, seat)))

    def move_to_vehicle(self, entity_id, vehicle_id, reachable_areas, *, seat_id=None):
        """Travel an eligible person to a reachable vehicle and take a free seat."""
        if not self._is_a(entity_id, "character") or not self._is_a(vehicle_id, "vehicle"):
            return self._bad("vehicle boarding needs a person and a vehicle")
        destination_area = self.area(vehicle_id)
        if destination_area not in set(reachable_areas):
            return self._bad("place_unreachable")
        target = seat_id or vehicle_id
        if seat_id is not None and self.seat_anchor(seat_id) != vehicle_id:
            return self._bad("seat is not in that vehicle")
        return self.move(entity_id, target)

    def name(self, entity_id):
        """Return an entity name, or empty text for an unknown ID."""
        entity = self._entity(entity_id)
        return entity.name if entity else ""

    def everyday_name(self, entity_id):
        """Return a safe everyday name for a declared character."""
        entity = self._entity(entity_id)
        if not entity or not self._is_a(entity_id, "character"):
            return entity.name if entity else ""
        return everyday_name_for(entity.name, entity.aliases)

    def names(self, entity_id) -> tuple[str, ...]:
        """Return the declared and learned names for an entity."""
        entity = self._entity(entity_id)
        if not entity:
            return ()
        return tuple(
            dict.fromkeys(
                (entity.name,)
                + entity.aliases
                + tuple(fact.value for fact in self._facts("wk_alias", entity_id) if fact.value)
            )
        )

    def owner(self, entity_id):
        """Return an entity owner, if recorded."""
        entity = self._entity(entity_id)
        return entity.owner if entity else None

    def parent(self, entity_id):
        """Return an entity parent, or no parent."""
        entity = self._entity(entity_id)
        if entity is None:
            return None
        return entity.parent if self._is_a(entity_id, "area") else self._value("wk_parent", entity_id) or entity.parent

    def scoped_aliases(self, entity_id) -> tuple[str, ...]:
        """Return aliases that require scene scope rather than global resolution."""
        entity = self._entity(entity_id)
        return entity.scoped_aliases if entity else ()

    def scoped_alias_ids(self, alias, area_id) -> tuple[str, ...]:
        """Return entities using a scoped alias in one containing area."""
        if not isinstance(alias, str) or not alias.strip() or not self.exists(area_id):
            return ()
        wanted = self._normalize(alias)
        return tuple(
            entity_id
            for entity_id in self.entity_ids()
            if self.area(entity_id) == area_id
            and any(self._normalize(candidate) == wanted for candidate in self.scoped_aliases(entity_id))
        )

    def is_background(self, entity_id) -> bool:
        """Return whether an entity is a fixed room-kind preset."""
        entity = self._entity(entity_id)
        return bool(entity and entity.background)

    def is_moved(self, entity_id) -> bool:
        """Return whether an entity has been moved from its authored placement."""
        return bool(self._facts("wk_moved", entity_id))

    def background_ordinary(self, entity_id) -> bool:
        """Return whether a background thing still has its untouched state."""
        if not self.is_background(entity_id):
            return False
        axis_values = {
            axis: pole
            for axis, pole in self.axis_values(entity_id).items()
            if not (axis == "open" and pole == "closed")
        }
        return not (
            self._facts("wk_parent", entity_id)
            and (
                self._facts("wk_moved", entity_id)
                or self._facts("wk_place_text", entity_id)
                or any(not self.background_ordinary(content_id) for content_id in self.contents(entity_id))
                or self.conditions(entity_id)
                or axis_values
            )
        )

    def is_model_listed(self, entity_id) -> bool:
        """Return whether an entity belongs in an unqualified model-facing listing."""
        return not self.background_ordinary(entity_id)

    def holding_destination(self, entity_id, parent_id, *, under=False):
        """Where entity_id may actually be placed when asked to go to parent_id."""
        if (
            under
            or self._is_a(entity_id, "character")
            or self._is_a(entity_id, "group")
            or not self._is_a(parent_id, "thing")
            or entity_id == parent_id
            or entity_id in self.chain(parent_id)
            or self.is_hidden(parent_id)
            or (self.is_background(parent_id) and self.schema.is_fixed(parent_id))
            or any(self._is_a(parent_id, kind) for kind in ("area", "container", "supporter", "character"))
        ):
            return parent_id
        holding_parents = tuple(fact.value for fact in self._facts("wk_parent", parent_id)) or (self.parent(parent_id),)
        if any(
            holding_parent is None
            or self.is_shut_away(holding_parent)
            or not (
                self._is_a(holding_parent, "area")
                or self._is_a(holding_parent, "supporter")
                or (self._is_a(holding_parent, "container") and self.open_state(holding_parent) == "open")
            )
            for holding_parent in holding_parents
        ):
            return parent_id
        return holding_parents[0]

    def relation(self, entity_id):
        """Return an entity's relation to its parent."""
        return (
            "in" if self._is_a(entity_id, "area") and self.parent(entity_id) else self._value("wk_relation", entity_id)
        )

    def chain(self, entity_id):
        """Return parent IDs from nearest to farthest."""
        chain, seen_ids, current_parent = [], set(), self.parent(entity_id)
        while current_parent and current_parent not in seen_ids:
            chain.append(current_parent)
            seen_ids.add(current_parent)
            current_parent = self.parent(current_parent)
        return tuple(chain)

    def route(self, origin_id, target_id, reached_through):
        """Return the ordered areas walked through from origin to target."""
        if not self._is_a(origin_id, "area") or not self._is_a(target_id, "area") or origin_id == target_id:
            return ()

        route, seen, active = [], set(), set()

        def add(area_id):
            if area_id not in seen:
                seen.add(area_id)
                route.append(area_id)

        def visit(area_id):
            if area_id in active:
                return
            active.add(area_id)

            through_id = reached_through.get(area_id)
            if (
                through_id is not None
                and through_id != origin_id
                and not self.contains(through_id, origin_id)
                and self._is_a(through_id, "area")
            ):
                visit(through_id)

            for ancestor_id in reversed(self.chain(area_id)):
                if (
                    self._is_a(ancestor_id, "area")
                    and ancestor_id != origin_id
                    and not self.contains(ancestor_id, origin_id)
                ):
                    add(ancestor_id)
            add(area_id)
            active.remove(area_id)

        visit(target_id)
        return tuple(route)

    def walk_stop(self, origin_id, hops, *, closed, blockers):
        """Return the last entered hop and the first reason a walk stopped."""
        last_id = origin_id
        for hop_id in hops:
            if hop_id in closed:
                return last_id, "closed", hop_id
            blocking_ids = [blocker_id for blocker_id in blockers if self.area(blocker_id) == hop_id]
            if blocking_ids:
                return last_id, "person", min(blocking_ids)
            last_id = hop_id
        return last_id, None, None

    def descendants(self, entity_id) -> tuple[str, ...]:
        """Return each direct or indirect child once in breadth-first order."""
        found = []
        pending = list(self.contents(entity_id))
        seen = {entity_id}
        while pending:
            child_id = pending.pop(0)
            if child_id in seen:
                continue
            seen.add(child_id)
            found.append(child_id)
            pending.extend(self.contents(child_id))
        return tuple(found)

    def carried_characters(self, thing_id) -> tuple[str, ...]:
        """Return every character or group nested inside an entity."""
        if not self.exists(thing_id):
            return ()
        return tuple(
            sorted(
                candidate
                for candidate in self.descendants(thing_id)
                if self._is_a(candidate, "character") or self._is_a(candidate, "group")
            )
        )

    def contains(self, ancestor_id, entity_id) -> bool:
        """Return whether an entity is the ancestor itself or below it."""
        return entity_id == ancestor_id or ancestor_id in self.chain(entity_id)

    def under_contents(self, entity_id) -> tuple[str, ...]:
        """Return direct children below a supporter in contents order."""
        return tuple(child_id for child_id in self.contents(entity_id) if self.relation(child_id) == "under")

    def open_state(self, entity_id: str | None) -> str | None:
        """Return a container's supported open state, if it has one."""
        if entity_id is None or not self.is_openable(entity_id):
            return None
        state = self.axis_values(entity_id).get("open")
        return state if state in {"open", "closed"} else None

    def is_item(self, entity_id) -> bool:
        """Return whether an entity is a non-container, non-fixture thing."""
        return self.is_a(entity_id, "thing") and not any(
            self.is_a(entity_id, kind) for kind in ("container", "supporter", "furniture", "vehicle")
        )

    def observable_items(self, observer_id, focus_id) -> tuple[str, ...]:
        """Return item candidates for an observation, preserving world ordering."""
        if not focus_id or not self.exists(focus_id):
            observer_area = self.area(observer_id)
            return tuple(
                entity_id
                for entity_id in self.entity_ids()
                if self.is_item(entity_id) and self.is_model_listed(entity_id) and self.area(entity_id) == observer_area
            )
        if self.is_a(focus_id, "area"):
            return tuple(
                entity_id
                for entity_id in self.entity_ids()
                if self.is_item(entity_id) and self.is_model_listed(entity_id) and self.area(entity_id) == focus_id
            )
        if self.is_a(focus_id, "container") or self.is_a(focus_id, "supporter"):
            return tuple(entity_id for entity_id in self.descendants(focus_id) if self.is_model_listed(entity_id))
        if self.is_item(focus_id) and self.is_model_listed(focus_id):
            return (focus_id,)
        return ()

    def required_observations(
        self, observer_id, focus_id, visible_ids: Collection[str], kind: str = "look"
    ) -> set[str]:
        """Return visible item IDs required by a focused observation."""
        if not focus_id or not self.exists(focus_id):
            return set()
        if kind == "under":
            return {
                entity_id
                for entity_id in visible_ids
                if self.is_item(entity_id)
                and self.sees(observer_id, entity_id)
                and self.parent(entity_id) == focus_id
                and self.relation(entity_id) == "under"
            }
        required = set()
        if self.is_item(focus_id) and focus_id in visible_ids:
            required.add(focus_id)
        if self.is_a(focus_id, "container") or self.is_a(focus_id, "supporter"):
            for entity_id in self.descendants(focus_id):
                if entity_id in visible_ids and self.is_item(entity_id) and self.sees(observer_id, entity_id):
                    required.add(entity_id)
        return required

    def moved_since(
        self, before_parents: Mapping[str, str | None], excluded_ids: Collection[str] = ()
    ) -> tuple[str, ...]:
        """Return moved thing IDs in the order used by storygame names."""
        excluded = set(excluded_ids)
        moved = []
        for entity_id, old_parent in before_parents.items():
            if entity_id in excluded or not self.is_a(entity_id, "thing"):
                continue
            new_parent = self.parent(entity_id)
            if old_parent is not None and new_parent is not None and old_parent != new_parent:
                moved.append(entity_id)
        return tuple(sorted(set(moved), key=lambda current: (self.name(current), current)))

    def current_seat(self, entity_id) -> str | None:
        """Return the seat currently holding an entity, if any."""
        seat_id = self.parent(entity_id)
        if seat_id and self._is_seat(seat_id) and self.seat_anchor(seat_id) is not None:
            return seat_id
        return None

    def seat_anchor(self, seat_id) -> str | None:
        """Return the declared or containing-vehicle anchor for a seat."""
        declared = self.declared_seat_of(seat_id)
        if declared:
            return declared
        return (
            next(
                (ancestor for ancestor in self.chain(seat_id) if self._is_a(ancestor, "vehicle")),
                None,
            )
            if self._is_seat(seat_id)
            else None
        )

    def reachable_from_seat(self, seat_id, holder_id) -> tuple[str, ...]:
        """Return entity IDs reachable from a seat for a holder's departure question."""
        anchor = self.seat_anchor(seat_id)
        if anchor is None:
            return ()
        return tuple(
            entity_id
            for entity_id in self.entity_ids()
            if entity_id in {seat_id, anchor}
            or (self.is_visible(entity_id) and (anchor in self.chain(entity_id) or self.holder(entity_id) == holder_id))
        )

    def out_of_reach_from_seat(self, seat_id, holder_id) -> tuple[str, ...]:
        """Return visible non-place entities in the holder's area outside seat reach."""
        anchor = self.seat_anchor(seat_id)
        holder_area = self.area(holder_id)
        if anchor is None or holder_area is None:
            return ()
        reachable = set(self.reachable_from_seat(seat_id, holder_id))
        return tuple(
            entity_id
            for entity_id in self.entity_ids()
            if entity_id not in reachable
            and entity_id not in {holder_id, seat_id}
            and self.is_visible(entity_id)
            and self.area(entity_id) == holder_area
            and not self.is_a(entity_id, "place")
            and not self.is_a(entity_id, "area")
            and anchor not in self.chain(entity_id)
            and entity_id != anchor
            and self.holder(entity_id) != holder_id
        )

    def takeable_items(
        self, item_ids: Iterable[str], protagonist_id, fixed_ids: Collection[str] = ()
    ) -> tuple[str, ...]:
        """Return visible, eligible package or schema-declared item IDs for the take prompt."""
        protagonist_area = self.area(protagonist_id)
        fixed = set(fixed_ids)
        supplied_ids = tuple(item_ids)
        candidates_to_check = supplied_ids + tuple(
            entity_id for entity_id in self.schema.entities if entity_id not in supplied_ids and self.is_item(entity_id)
        )
        candidates = [
            item_id
            for item_id in candidates_to_check
            if self.is_visible(item_id)
            and not self.is_a(item_id, "vehicle")
            and not self.schema.is_fixed(item_id)
            and item_id not in fixed
            and self.holder(item_id) != protagonist_id
            and protagonist_area is not None
            and self.area(item_id) is not None
            and self.area(item_id) == protagonist_area
        ]
        return tuple(sorted(candidates))

    def fixed_visible_items(
        self,
        item_ids: Iterable[str],
        protagonist_id,
        fixed_ids: Collection[str] = (),
        scope_ids: Collection[str] | None = None,
    ) -> tuple[str, ...]:
        """Return fixed visible non-area item IDs in the requested scope."""
        fixed = set(fixed_ids)
        scope = set(scope_ids) if scope_ids is not None else None
        protagonist_area = self.area(protagonist_id)
        candidates = [
            item_id
            for item_id in item_ids
            if (self.schema.is_fixed(item_id) or item_id in fixed)
            and self.is_model_listed(item_id)
            and self.is_visible(item_id)
            and not self.is_a(item_id, "area")
            and (
                item_id in scope
                if scope is not None
                else protagonist_area is not None
                and self.area(item_id) is not None
                and self.area(item_id) == protagonist_area
            )
        ]
        return tuple(sorted(candidates))

    def fixed_in_view(self, entity_id, observer_id, fixed_ids: Collection[str] = ()) -> bool:
        """Return whether a fixed non-area entity is visible in the observer's area."""
        entity = self._entity(entity_id)
        if (
            entity is None
            or self.is_a(entity_id, "area")
            or not self.is_model_listed(entity_id)
            or not self.is_visible(entity_id)
        ):
            return False
        if not self.exists(observer_id):
            return False
        observer_area = self.area(observer_id)
        return (
            observer_area is not None
            and self.area(entity_id) == observer_area
            and (entity.fixed or entity_id in fixed_ids)
        )

    def visible_vehicle_seats(self, vehicle_ids: Iterable[str]) -> tuple[tuple[str, tuple[str, ...]], ...]:
        """Return visible vehicles and their visible declared seats."""
        return tuple(
            (vehicle_id, tuple(sorted(self.seats(vehicle_id))))
            for vehicle_id in vehicle_ids
            if self.is_a(vehicle_id, "vehicle") and self.is_visible(vehicle_id)
        )

    def area(self, entity_id):
        """Return the containing area, if placed."""
        return (
            entity_id
            if self._is_a(entity_id, "area")
            else next((ancestor for ancestor in self.chain(entity_id) if self._is_a(ancestor, "area")), None)
        )

    def floor_area(self, entity_id):
        """Return the area that holds an entity, or the area itself."""
        return self.area(entity_id)

    def areas_within(self, area_id) -> tuple[str, ...]:
        """Return an area and every descendant area, in sorted order."""
        if not self._is_a(area_id, "area"):
            return ()
        return tuple(
            sorted(
                candidate
                for candidate in self._ids()
                if self._is_a(candidate, "area") and (candidate == area_id or area_id in self.chain(candidate))
            )
        )

    def smallest_common_area(self, first_id, second_id) -> str | None:
        """Return the nearest area on the first entity's chain containing the second."""
        if not self.exists(first_id) or not self.exists(second_id):
            return None
        first_area, second_area = self.area(first_id), self.area(second_id)
        if first_area is None or second_area is None:
            return None
        for candidate in (first_area, *self.chain(first_area)):
            if candidate == second_area or candidate in self.chain(second_area):
                return candidate
        return None

    def reachable_areas(self, root_id, routes, mover_id, closed=frozenset()) -> tuple[frozenset[str], frozenset[str]]:
        """Return areas reachable from a root and gated areas currently shut."""
        if not self.is_a(root_id, "area"):
            return frozenset(), frozenset()

        valid_routes = tuple(
            (from_id, to_id, state)
            for from_id, to_id, state in routes
            if state in {"free", "open", "shut"} and self.is_a(from_id, "area") and self.is_a(to_id, "area")
        )
        gated = {to_id for _, to_id, state in valid_routes if state in {"open", "shut"}}
        unlocked_by_mover = {area_id for area_id in gated if self.exists(mover_id) and self.contains(area_id, mover_id)}
        reachable: set[str] = set()
        unlocked: set[str] = set(unlocked_by_mover)
        while True:
            candidates = set(self.areas_within(root_id))
            candidates.update(
                area_id
                for from_id, to_id, state in valid_routes
                if state in {"free", "open"} and from_id in reachable
                for area_id in self.areas_within(to_id)
            )
            candidates.update(made for made, to_id in self.connections() if to_id in reachable)
            unlocked = set(unlocked_by_mover)
            unlocked.update(to_id for from_id, to_id, state in valid_routes if state == "open" and from_id in reachable)
            next_reachable = {
                area_id
                for area_id in candidates
                if area_id not in closed and not (({area_id, *self.chain(area_id)} - set(closed)) & gated - unlocked)
            }
            if next_reachable == reachable:
                break
            reachable = next_reachable

        shut = {
            area_id
            for from_id, to_id, state in valid_routes
            if state == "shut" and from_id in reachable and to_id not in unlocked
            for area_id in self.areas_within(to_id)
            if area_id not in reachable and area_id not in closed
        }
        return frozenset(reachable), frozenset(shut)

    def add_connection(self, area_id, to_id):
        """Connect a created area to an existing authored or created area."""
        if not self.exists(area_id) or not self.exists(to_id):
            return self._bad("unknown area")
        if not self._is_a(area_id, "area") or not self._is_a(to_id, "area"):
            return self._bad("connections need areas")
        if area_id in self.schema.entities:
            return self._bad("only created areas may be connected")
        if area_id == to_id:
            return self._bad("an area cannot connect to itself")
        if any(
            self.is_hidden(candidate)
            for endpoint in (area_id, to_id)
            for candidate in (endpoint, *self.chain(endpoint))
        ):
            return self._bad("hidden areas cannot be connected")
        if any(
            (fact.subject, fact.object) in {(area_id, to_id), (to_id, area_id)} for fact in self._facts("wk_connection")
        ):
            return self._bad("areas are already connected")
        self._add("wk_connection", area_id, object_value=to_id)
        return OpResult(True, id=area_id)

    def connections(self):
        """Return created-area connections in deterministic order."""
        return tuple(sorted((fact.subject, fact.object) for fact in self._facts("wk_connection") if fact.object))

    def spot(self, entity_id):
        """Return the nearest area or container containing an entity."""
        if self._is_a(entity_id, "area"):
            return entity_id
        return next(
            (
                ancestor
                for ancestor in self.chain(entity_id)
                if self._is_a(ancestor, "area") or self._is_a(ancestor, "container")
            ),
            None,
        )

    def alongside(self, first_id, second_id):
        """Return whether two entities share the same area or container."""
        first_spot, second_spot = self.spot(first_id), self.spot(second_id)
        return first_spot is not None and first_spot == second_spot

    def holder(self, entity_id):
        """Return the containing character, if held."""
        return next((ancestor for ancestor in self.chain(entity_id) if self._is_a(ancestor, "character")), None)

    def holds(self, holder_id, entity_id):
        """Return whether a character holds an entity, directly or nested in what it holds."""
        return holder_id is not None and self.holder(entity_id) == holder_id

    def together(self, first_id, second_id):
        """Return whether two entities are in the same area or nested areas."""
        first_area, second_area = self.area(first_id), self.area(second_id)
        if first_area is None or second_area is None:
            return False
        return (
            first_area == second_area or first_area in self.chain(second_area) or second_area in self.chain(first_area)
        )

    def characters_together(self, entity_id):
        """Return the sorted ids of other characters in the same or nested areas as an entity."""
        return tuple(
            sorted(
                candidate
                for candidate in self.entity_ids()
                if candidate != entity_id and self.is_a(candidate, "character") and self.together(entity_id, candidate)
            )
        )

    def apart(self, first_id, second_id):
        """Return whether both entities are placed in areas and are not together."""
        return (
            self.area(first_id) is not None
            and self.area(second_id) is not None
            and not self.together(first_id, second_id)
        )

    def contents(self, entity_id):
        """Return direct child IDs in sorted order."""
        return tuple(sorted(candidate for candidate in self._ids() if self.parent(candidate) == entity_id))

    def visible_area_contents(self, area_id):
        """Return visible, non-area direct child IDs in sorted order."""
        return tuple(
            candidate
            for candidate in self.contents(area_id)
            if not self.is_a(candidate, "area") and self.is_model_listed(candidate) and self.is_visible(candidate)
        )

    def listed_area_contents(self, area_id):
        """Return direct visible contents and moved things shut away below an area."""
        return tuple(
            candidate
            for candidate in self.entity_ids()
            if not self.is_a(candidate, "area")
            and self.is_model_listed(candidate)
            and (
                (self.parent(candidate) == area_id and self.is_visible(candidate))
                or (self.area(candidate) == area_id and self.is_shut_away(candidate) and self.is_moved(candidate))
            )
        )

    def contents_complete(self, entity_id):
        """Return whether an entity's declared direct contents are complete."""
        entity = self._entity(entity_id)
        return bool(entity and entity.contents_complete)

    def sees(self, observer_id, entity_id):
        """Return whether an observer can see an entity through declared boundaries."""
        if not self.exists(observer_id) or not self.is_visible(entity_id):
            return False
        observer_chain = self.chain(observer_id)
        observer_places = {self.area(observer_id), *observer_chain}
        for ancestor in self.chain(entity_id):
            if not self.is_enterable(ancestor):
                continue
            if ancestor in observer_chain:
                continue
            if any(
                boundary in observer_chain and boundary in self.chain(ancestor)
                for boundary in observer_chain
                if self.is_enterable(boundary)
            ):
                continue
            entity = self._entity(ancestor)
            if not entity or not any(
                view_data["from"] in observer_places and not self._view_blocked(view_data["blocked_by"])
                for view_data in entity.view
            ):
                return False
        return True

    def _view_blocked(self, blocked_by):
        if blocked_by is None:
            return False
        if self.exists(blocked_by["axis"]):
            return blocked_by["pole"] in self.axis_values(blocked_by["axis"]).values()
        return any(
            self.axis_values(candidate).get(blocked_by["axis"]) == blocked_by["pole"] for candidate in self.entity_ids()
        )

    def is_hidden(self, entity_id):
        """Return whether an entity is hidden."""
        return bool(self._facts("wk_hidden", entity_id))

    def was_hidden(self, entity_id):
        """Return whether an entity was revealed after being hidden."""
        return bool(self._facts("wk_was_hidden", entity_id))

    def status(self, entity_id):
        """Return an entity status, if set."""
        return self._value("wk_status", entity_id)

    def axis_values(self, entity_id):
        """Return axis names mapped to their poles."""
        return {fact.object: fact.value for fact in self._facts("wk_axis", entity_id)}

    def is_visible(self, entity_id):
        """Return whether an entity is currently visible."""
        if not self.exists(entity_id) or self.is_hidden(entity_id) or self.status(entity_id) == "missing":
            return False
        return not any(self._closed_in(entity) for entity in (entity_id,) + self.chain(entity_id))

    def is_known_shut_away(self, entity_id) -> bool:
        """Return whether a shut-away thing is one the player put there or would expect there."""
        return self.is_shut_away(entity_id) and (self.is_moved(entity_id) or self.is_background(entity_id))

    def is_shut_away(self, entity_id):
        """Return whether an entity is hidden only by closed containers."""
        if (
            not self.exists(entity_id)
            or any(self.is_hidden(ancestor) for ancestor in (entity_id,) + self.chain(entity_id))
            or self.status(entity_id) == "missing"
            or self.is_visible(entity_id)
        ):
            return False
        return any(self._closed_in(entity) for entity in (entity_id,) + self.chain(entity_id))

    def _closed_in(self, entity_id):
        parent_id = self.parent(entity_id)
        return bool(
            self.relation(entity_id) == "in"
            and parent_id
            and self._entity(parent_id).openable
            and self.axis_values(parent_id).get("open") == "closed"
        )

    def _reach_context(self, actor_id, target_id):
        if (
            not self.exists(actor_id)
            or not self.exists(target_id)
            or not any(self.is_a(actor_id, kind) for kind in ("character", "group"))
        ):
            return None
        if actor_id == target_id:
            return True, frozenset(), frozenset()
        if any(
            candidate != actor_id and self.status(candidate) == "missing"
            for candidate in (target_id, *self.chain(target_id))
        ):
            return None
        if any(
            candidate != actor_id and self.is_hidden(candidate) for candidate in (target_id, *self.chain(target_id))
        ):
            return None

        target_is_held = self.is_a(actor_id, "character") and actor_id in self.chain(target_id)
        if self.is_a(target_id, "area"):
            if self.area(actor_id) != target_id:
                return None
        elif not target_is_held:
            actor_area, target_area = self.area(actor_id), self.area(target_id)
            if actor_area is None or target_area is None or actor_area != target_area:
                return None

        def closed_containers(entity_id):
            return {self.parent(current) for current in (entity_id, *self.chain(entity_id)) if self._closed_in(current)}

        return False, closed_containers(actor_id), closed_containers(target_id)

    def can_reach(self, actor_id, target_id):
        """Return whether an actor can act on a target from its current state."""
        reason = "that is out of reach"
        context = self._reach_context(actor_id, target_id)
        if context is None:
            return OpResult(False, reason)
        actor_is_target, actor_closed, target_closed = context
        if actor_is_target:
            return OpResult(True)
        if (actor_closed - {target_id}) != target_closed:
            return OpResult(False, reason)
        return OpResult(True)

    def containers_to_open(self, actor_id, target_id):
        """Return closed containers that block an otherwise reachable target."""
        if self.can_reach(actor_id, target_id).ok:
            return ()
        context = self._reach_context(actor_id, target_id)
        if context is None:
            return None
        _, actor_closed, target_closed = context
        if not (actor_closed - {target_id}).issubset(target_closed):
            return None

        blocked = target_closed - actor_closed
        ordered = []
        for current in reversed((target_id, *self.chain(target_id))):
            if self._closed_in(current):
                container_id = self.parent(current)
                if container_id in blocked and container_id not in ordered:
                    ordered.append(container_id)
        return tuple(ordered) if set(ordered) == blocked else None

    def _closed_containers_surrounding(self, entity_id):
        return {self.parent(current) for current in (entity_id, *self.chain(entity_id)) if self._closed_in(current)}

    def containers_to_open_for_move(self, actor_id, thing_id, parent_id, *, under=False):
        """Return closed containers that must be opened before a move."""
        thing_openings = self.containers_to_open(actor_id, thing_id)
        destination_openings = self.containers_to_open(actor_id, parent_id)
        if thing_openings is None or destination_openings is None:
            return None

        ordered = list(dict.fromkeys((*thing_openings, *destination_openings)))
        relation = self._relation(parent_id, under)
        actor_inside = any(
            self.parent(current) == parent_id and self.relation(current) == "in"
            for current in (actor_id, *self.chain(actor_id))
        )
        if (
            relation == "in"
            and parent_id not in ordered
            and self.is_openable(parent_id)
            and self.axis_values(parent_id).get("open") == "closed"
            and parent_id != actor_id
            and not actor_inside
        ):
            ordered.append(parent_id)

        return tuple(ordered)

    def given_with(self, entity_id):
        """Return visible direct contents of containers and supporters."""
        if self._is_a(entity_id, "supporter"):
            return tuple(
                child
                for child in self.contents(entity_id)
                if self.relation(child) in {"on", "under"} and self.is_visible(child)
            )
        if not self._is_a(entity_id, "container"):
            return ()
        return tuple(
            child
            for child in self.contents(entity_id)
            if self.relation(child) == "in" and (self.is_visible(child) or self.is_shut_away(child))
        )

    def conditions(self, entity_id):
        """Return conditions in the order supplied to :meth:`set_conditions`."""
        facts = sorted(self._facts("wk_condition", entity_id), key=lambda fact: int(fact.object or 0))
        return tuple(fact.value for fact in facts)

    def unplaced_name(self, entity_id):
        """Return an entity's unplaced free-text location."""
        return self._value("wk_unplaced", entity_id)

    def companions(self, entity_id):
        """Return companions following an entity."""
        return tuple(sorted(fact.subject for fact in self._facts("wk_companion") if fact.object == entity_id))

    def people_alongside(self, entity_id):
        """Return visible non-companion characters in the entity's exact spot."""
        companions = set(self.companions(entity_id))
        return tuple(
            sorted(
                candidate
                for candidate in self._ids()
                if candidate != entity_id
                and self.is_a(candidate, "character")
                and self.is_visible(candidate)
                and self.alongside(entity_id, candidate)
                and candidate not in companions
                and not self.is_a(self.parent(candidate), "group")
            )
        )

    def members(self, group_id):
        """Return the character IDs whose parent is this group."""
        if not self._is_a(group_id, "group"):
            return ()
        return tuple(
            sorted(
                candidate
                for candidate in self._ids()
                if self._is_a(candidate, "character") and self.parent(candidate) == group_id
            )
        )

    def place_label(self, entity_id):
        """Return authored placement text, parent name, or unplaced name."""
        if not self.exists(entity_id):
            return None
        text = self.place_text(entity_id)
        if text is not None:
            return text
        return self.name(self.parent(entity_id)) if self.parent(entity_id) else self.unplaced_name(entity_id)

    def place_text(self, entity_id) -> str | None:
        """Return authored placement text while the entity's holder is unmoved."""
        if not self.exists(entity_id):
            return None
        moved = any(self._facts("wk_moved", ancestor) for ancestor in (entity_id,) + self.chain(entity_id))
        return self._value("wk_place_text", entity_id) if not moved else None

    def resolve(self, name):
        """Resolve names, aliases, part forms, or a resolver-selected ambiguity."""
        unique_matches = self._matching_ids(name)
        if len(unique_matches) == 1:
            return unique_matches[0]
        if self.resolver:
            selected = self.resolver(name, tuple(unique_matches) if unique_matches else tuple(self._ids()))
            return selected if selected in self._ids() else None
        return None

    def _matching_ids(self, name):
        query = self._normalize(name)
        return list(self._name_index().get(query, ()))

    def _name_index(self):
        version = getattr(self.backend, "version", None)
        if version is None:
            self._name_index_cache = None
            self._name_index_cache_backend = None
            self._name_index_cache_version = None
        if (
            version is not None
            and self._name_index_cache_backend is self.backend
            and self._name_index_cache_version == version
        ):
            return self._name_index_cache

        index = {}

        def add(form, entity_id):
            normalized = self._normalize(form)
            ids = index.setdefault(normalized, [])
            if entity_id not in ids:
                ids.append(entity_id)

        for entity_id in self._ids():
            names = self.names(entity_id)
            for candidate in names:
                add(candidate, entity_id)
            owner_id = self.owner(entity_id)
            if owner_id:
                owner = self._entity(owner_id)
                owner_names = (owner.name,) + owner.aliases
                for owner_name in owner_names:
                    for candidate in names:
                        add(f"{owner_name}'s {candidate}", entity_id)
            if self._is_a(entity_id, "area"):
                for candidate in names:
                    normalized = self._normalize(candidate)
                    add(normalized + " floor", entity_id)
                    add("floor of " + normalized, entity_id)
            if self._is_a(entity_id, "character"):
                for candidate in names:
                    normalized = self._normalize(candidate)
                    add(normalized + "'s hand", entity_id)
                    add(normalized + "'s hands", entity_id)

        if version is not None:
            self._name_index_cache = index
            self._name_index_cache_backend = self.backend
            self._name_index_cache_version = version
        return index

    def add_alias(self, entity_id, name):
        """Record a learned name for an entity, refusing conflicting names."""
        if not self.exists(entity_id):
            return self._bad("unknown entity")
        if not isinstance(name, str) or not name.strip():
            return self._bad("alias name must not be empty")
        alias = name.strip()
        normalized = self._normalize(alias)
        declared_matches = []
        for candidate_id in self._ids():
            entity = self._entity(candidate_id)
            names = (
                (entity.name,)
                + entity.aliases
                + tuple(fact.value for fact in self._facts("wk_alias", candidate_id) if fact.value)
            )
            if any(self._normalize(candidate) == normalized for candidate in names):
                declared_matches.append(candidate_id)
        unique_matches = list(dict.fromkeys(declared_matches))
        if unique_matches and any(candidate_id != entity_id for candidate_id in unique_matches):
            return self._bad("alias already resolves to a different entity")
        if entity_id in unique_matches:
            return OpResult(True, id=entity_id)
        self._add("wk_alias", entity_id, value=alias)
        return OpResult(True, id=entity_id)

    @staticmethod
    def _normalize(text):
        return re.sub(r"^(the|a|an)\s+", "", text.strip().lower())

    def _bad(self, reason):
        return OpResult(False, reason)

    def _check(self, entity_id, parent_id, under=False, authorized=False):
        if not self.exists(entity_id) or not self.exists(parent_id):
            return "unknown entity"
        if entity_id == parent_id or entity_id in self.chain(parent_id):
            return "that would create a cycle"
        if self._is_a(entity_id, "area"):
            return "areas cannot be moved"
        entity = self._entity(entity_id)
        if not authorized and entity.fixed:
            return "fixed things cannot move"
        if not authorized and self.is_hidden(entity_id):
            return "hidden things cannot move"
        if under and (
            not self._is_a(parent_id, "thing") or self._is_a(parent_id, "character") or self._is_a(parent_id, "area")
        ):
            return "under needs a thing parent"
        if self._is_a(entity_id, "character") and self._is_a(parent_id, "group"):
            return None
        if (self._is_a(entity_id, "character") or self._is_a(entity_id, "group")) and not (
            self._is_a(parent_id, "area") or self.is_enterable(parent_id)
        ):
            return "characters can only be in areas or enterable things"
        if (
            not self._is_a(entity_id, "character")
            and not any(
                self._is_a(parent_id, candidate) for candidate in ("area", "container", "supporter", "character")
            )
            and not (self.is_background(parent_id) and self.schema.is_fixed(parent_id))
        ):
            return "that parent cannot hold things"
        return None

    def _placement_reason(self, entity_id, parent_id, under=False, side=None):
        positions = self.seat_positions(parent_id)
        if side is not None and side not in positions:
            return "invalid seat position"
        if (
            under
            or not self._is_seat(parent_id)
            or not (self._is_a(entity_id, "character") or self._is_a(entity_id, "group"))
        ):
            return None
        if not self.has_room(parent_id, entity_id):
            return "seat has no free position"
        if side is not None:
            occupant = next(
                (occupant for occupant in self._seat_occupants(parent_id) if self.seat_side(occupant) == side),
                None,
            )
            if occupant is not None and occupant != entity_id:
                return "seat position is occupied"
        return None

    def _relation(self, parent_id, under=False):
        if under:
            return "under"
        if self._is_a(parent_id, "character"):
            return "carried_by"
        if self._is_a(parent_id, "supporter"):
            return "on"
        return "in"

    def first_place(self, entity_id):
        """Return the parent and relation a thing had before it was first moved in play."""
        parent_id = self._value("wk_first_parent", entity_id)
        return (parent_id, self._value("wk_first_relation", entity_id)) if parent_id else None

    def first_place_container(self, entity_id):
        """Return the fixed thing that first held an entity's original parent, if any."""
        first = self.first_place(entity_id)
        if first is None:
            return None
        parent_id = first[0]
        container_id = self.parent(parent_id)
        return container_id if self.is_fixed(parent_id) and container_id and self.is_a(container_id, "thing") else None

    def _keep_first_place(self, entity_id):
        if self._is_a(entity_id, "thing") and self.parent(entity_id) and not self._facts("wk_first_parent", entity_id):
            self._replace("wk_first_parent", entity_id, value=self.parent(entity_id))
            self._replace("wk_first_relation", entity_id, value=self.relation(entity_id))

    def _write_placement(self, entity_id, parent_id, relation, side=None):
        old_parent = self.parent(entity_id)
        old_side = self.seat_side(entity_id)
        self._replace("wk_parent", entity_id, value=parent_id)
        self._replace("wk_relation", entity_id, value=relation)
        for fact in self._facts("wk_side", entity_id):
            self.backend.retract_fact(fact)
        if self._is_seat(parent_id) and (self._is_a(entity_id, "character") or self._is_a(entity_id, "group")):
            positions = self.seat_positions(parent_id)
            if positions:
                chosen = side if side is not None else old_side if old_parent == parent_id else None
                if chosen is None:
                    chosen = next(
                        position
                        for position in positions
                        if not any(self.seat_side(occupant) == position for occupant in self._seat_occupants(parent_id))
                    )
                self._replace("wk_side", entity_id, object_value=parent_id, value=chosen)
        self._replace("wk_moved", entity_id, "true")

    def _transfer_open(self, old_parent, new_parent, old_relation, new_relation, skipped=()):
        for parent_id, relation in ((old_parent, old_relation), (new_parent, new_relation)):
            if (
                relation == "in"
                and parent_id
                and parent_id not in skipped
                and self._entity(parent_id).openable
                and self.axis_values(parent_id).get("open") == "closed"
            ):
                self._replace_axis(parent_id, "open", "open")

    def _seated_destination(self, entity_id, parent_id, *, under=False):
        if (
            not under
            and self._is_a(entity_id, "character")
            and self._is_a(parent_id, "vehicle")
            and self._all_vehicle_seats(parent_id)
        ):
            destination = self.current_seat(entity_id)
            if not destination or self.vehicle_aboard(entity_id) != parent_id:
                destination = self._free_vehicle_seat(parent_id, entity_id)
            return destination
        return parent_id

    def move(self, entity_id, parent_id, *, under=False, by=None, leave=(), side=None):
        """Move a normal entity, refusing invalid, hidden, fixed, or cyclic moves."""
        if by is not None and not self.exists(by):
            return self._bad("unknown entity")
        parent_id = self._seated_destination(entity_id, parent_id, under=under)
        if parent_id is None:
            return self._bad("vehicle has no free seat")
        reason = self._check(entity_id, parent_id, under)
        if reason:
            return self._bad(reason)
        reason = self._placement_reason(entity_id, parent_id, under, side)
        if reason:
            return self._bad(reason)
        old_parent, old_relation = self.parent(entity_id), self.relation(entity_id)
        new_relation = self._relation(parent_id, under)
        skipped = ()
        if by is not None and by != entity_id:
            skipped = self._closed_containers_surrounding(by)
        followers = ()
        if self._is_a(entity_id, "character"):
            excluded = set(leave)
            followers = tuple(
                companion_id
                for companion_id in self.companions(entity_id)
                if companion_id not in excluded and self.alongside(companion_id, entity_id)
            )
        self._keep_first_place(entity_id)
        self._write_placement(entity_id, parent_id, new_relation, side)
        if followers:
            self._move_companions(entity_id, old_parent, parent_id, leave, followers)
        self._transfer_open(old_parent, parent_id, old_relation, new_relation, skipped)
        if self._is_a(entity_id, "character"):
            self._enter(parent_id)
        return OpResult(True, id=entity_id)

    def _move_companions(self, entity_id, old_parent, parent_id, leave=(), followers=None):
        if old_parent is None:
            return
        excluded = set(leave)
        for companion_id in followers if followers is not None else self.companions(entity_id):
            if companion_id in excluded:
                continue
            if self._is_seat(parent_id):
                holder = next(
                    (
                        ancestor
                        for ancestor in self.chain(parent_id)
                        if not self._is_seat(ancestor) and (self._is_a(ancestor, "area") or self.is_enterable(ancestor))
                    ),
                    None,
                )
                if holder and self.contains(holder, companion_id) and self._is_seat(self.parent(companion_id)):
                    continue
                destination = self.seat_destination(companion_id, parent_id)
            elif self._is_a(parent_id, "vehicle") and self._all_vehicle_seats(parent_id):
                if self.contains(parent_id, companion_id) and self.current_seat(companion_id):
                    continue
                destination = self._free_vehicle_seat(parent_id, companion_id, companions=True)
                if destination is None:
                    destination = self.area(parent_id) if self.area(companion_id) != self.area(parent_id) else None
            elif self.is_enterable(parent_id) and not self._is_a(parent_id, "area"):
                if self.contains(parent_id, companion_id):
                    continue
                destination = self._free_seat(parent_id, exclude_operating=True) or parent_id
            else:
                destination = parent_id
            if destination is None:
                continue
            if self.parent(companion_id) == destination:
                continue
            self._write_placement(companion_id, destination, self._relation(destination))

    def place(self, entity_id, parent_id, *, text=None, under=False, part_of=False, side=None):
        """Place setup content, permitting fixed and hidden entities."""
        if not self.exists(entity_id) or not self.exists(parent_id):
            return self._bad("unknown entity")
        parent_id = self._seated_destination(entity_id, parent_id, under=under)
        if parent_id is None:
            return self._bad("vehicle has no free seat")
        if self._is_a(entity_id, "area"):
            return self._bad("areas cannot be placed")
        if part_of and not self._is_a(parent_id, "thing"):
            return self._bad("part_of needs a thing parent")
        reason = self._check(entity_id, parent_id, under, True)
        if reason:
            return self._bad(reason)
        reason = self._placement_reason(entity_id, parent_id, under, side)
        if reason:
            return self._bad(reason)
        self._write_placement(
            entity_id,
            parent_id,
            "part_of" if part_of else self._relation(parent_id, under),
            side,
        )
        if text is not None:
            self._replace("wk_place_text", entity_id, value=text)
        else:
            for fact in self._facts("wk_place_text", entity_id):
                self.backend.retract_fact(fact)
        for fact in self._facts("wk_moved", entity_id):
            self.backend.retract_fact(fact)
        return OpResult(True, id=entity_id)

    def _enter(self, parent_id):
        parent = self._entity(parent_id)
        if parent and parent.enter_pole:
            self.set_axis(parent_id, parent.enter_pole)

    def set_unplaced(self, entity_id, place_name):
        """Remove an entity's parent and record a free-text location."""
        if not self.exists(entity_id):
            return self._bad("unknown entity")
        for predicate in ("wk_parent", "wk_relation"):
            for fact in self._facts(predicate, entity_id):
                self.backend.retract_fact(fact)
        for fact in self._facts("wk_side", entity_id):
            self.backend.retract_fact(fact)
        self._replace("wk_unplaced", entity_id, value=place_name)
        self._replace("wk_moved", entity_id, "true")
        return OpResult(True, id=entity_id)

    def create(self, name, parent=None, *, kind="thing", under=False, owner=None, fixed=False, player_turn=False):
        """Create a thing, refusing invalid names, kinds, owners, and parents."""
        if not name or len(name) > 80:
            return self._bad("name must be 1 to 80 characters")
        if player_turn:
            if self._matching_ids(name):
                return self._bad("that name is not available")
        elif self.resolve(name):
            return self._bad("an entity already has that name")
        if kind not in self.schema.kinds:
            return self._bad("kind must be a kind of thing")
        if kind == "area":
            if parent is None:
                return self._bad("areas need an area parent")
            if not self.exists(parent) or not self._is_a(parent, "area"):
                return self._bad("area parent must be an area")
            if under:
                return self._bad("under needs a thing parent")
        elif kind == "character":
            if parent is not None and not (
                self._is_a(parent, "area") or self._is_a(parent, "group") or self.is_enterable(parent)
            ):
                return self._bad("characters can only be in areas or enterable things")
        elif kind == "group":
            if parent is not None and not (self._is_a(parent, "area") or self.is_enterable(parent)):
                return self._bad("characters can only be in areas or enterable things")
        elif "thing" not in self.schema.ancestors(kind):
            return self._bad("kind must be a kind of thing")
        if owner is not None and not self._is_a(owner, "character"):
            return self._bad("owner must be a character")
        if parent is not None:
            if not self.exists(parent):
                return self._bad("unknown entity")
            if player_turn and any(self.is_hidden(ancestor) for ancestor in (parent, *self.chain(parent))):
                return self._bad("that place is not available")
            if kind == "area" or kind in ("character", "group"):
                pass
            elif not any(
                self._is_a(parent, candidate) for candidate in ("area", "container", "supporter", "character")
            ):
                return self._bad("that parent cannot hold things")
            if under and not self._is_a(parent, "thing"):
                return self._bad("under needs a thing parent")
            if kind == "character" and not under and self._is_a(parent, "vehicle") and self._all_vehicle_seats(parent):
                destination = self._free_vehicle_seat(parent, owner or "")
                if destination is None:
                    return self._bad("vehicle has no free seat")
                parent = destination
        base_id, suffix = f"n_{_slug(name)}_", 1
        while f"{base_id}{suffix}" in self._ids():
            suffix += 1
        entity_id = f"{base_id}{suffix}"
        self._replace("wk_name", entity_id, value=name)
        self._replace("wk_kind", entity_id, value=kind)
        if fixed:
            self._replace("wk_fixed", entity_id, value="true")
        if owner:
            self._replace("wk_owner", entity_id, value=owner)
        if parent:
            self._write_placement(entity_id, parent, "in" if kind == "area" else self._relation(parent, under))
        if player_turn:
            self._record_memory(self._next_memory_sequence(), "addition", entity_id)
        return OpResult(True, id=entity_id)

    def _validate_batch(self, items):
        by_ref = {}
        for item in items:
            if item.ref in by_ref:
                return BatchResult(False, "ref is used more than once", item.ref), None
            by_ref[item.ref] = item
        for item in items:
            has_parent_id = item.parent_id is not None
            has_parent_ref = item.parent_ref is not None
            if has_parent_id == has_parent_ref:
                return BatchResult(False, "exactly one parent is required", item.ref), None
            if has_parent_ref and item.parent_ref not in by_ref:
                return BatchResult(False, "unknown parent ref", item.ref), None
            if has_parent_id and not self.exists(item.parent_id):
                return BatchResult(False, "unknown parent entity", item.ref), None
        return None, by_ref

    def _batch_order(self, items, by_ref):
        visiting, visited, order = set(), set(), []

        def visit(ref):
            if ref in visiting:
                return ref
            if ref in visited:
                return None
            visiting.add(ref)
            parent_ref = by_ref[ref].parent_ref
            if parent_ref is not None:
                cycle_ref = visit(parent_ref)
                if cycle_ref is not None:
                    return cycle_ref
            visiting.remove(ref)
            visited.add(ref)
            order.append(ref)
            return None

        for item in items:
            cycle_ref = visit(item.ref)
            if cycle_ref is not None:
                return BatchResult(False, "parent refs contain a cycle", cycle_ref), None
        return None, order

    def _create_batch(self, by_ref, creation_order):
        ids = {}
        for ref in creation_order:
            item = by_ref[ref]
            parent = ids[item.parent_ref] if item.parent_ref is not None else item.parent_id
            result = self.create(
                item.name,
                parent,
                kind=item.kind,
                under=item.under,
                fixed=item.fixed,
                player_turn=True,
            )
            if not result.ok:
                return BatchResult(False, result.reason, item.ref)
            ids[ref] = result.id
        return BatchResult(True, ids=ids)

    def create_batch(self, items):
        """Create mutually referring entities atomically on a cloned backend."""
        items = tuple(items)
        if not items:
            return BatchResult(True)
        refusal, by_ref = self._validate_batch(items)
        if refusal is not None:
            return refusal
        refusal, creation_order = self._batch_order(items, by_ref)
        if refusal is not None:
            return refusal
        candidate = type(self)(self.schema, self.backend.clone(), make_fact=self.make_fact)
        trial = candidate._create_batch(by_ref, creation_order)
        if not trial.ok:
            return trial
        committed = self._create_batch(by_ref, creation_order)
        return BatchResult(True, ids={item.ref: committed.ids[item.ref] for item in items})

    def stays_shut_away(self, parent_id, before, *, under=False):
        """Return whether a new placement is closed away in both world states."""
        if not before.exists(parent_id):
            return False

        def shut_away(world):
            relation = world._relation(parent_id, under)
            for current in (parent_id, *world.chain(parent_id)):
                if (
                    relation == "in"
                    and world.is_openable(current)
                    and world.axis_values(current).get("open") == "closed"
                ):
                    return True
                relation = world.relation(current)
            return False

        return shut_away(before) and shut_away(self)

    def unavailable_ids(self, unavailable_poles=None):
        """Return entities unavailable by facts, status, or declared unavailable poles."""
        unavailable = {
            fact.subject for predicate in ("destroyed", "incapacitated") for fact in self.backend.matching(predicate)
        }
        unavailable |= {
            entity_id for entity_id in self._ids() if self.status(entity_id) in {"destroyed", "incapacitated"}
        }
        for entity_id, pole in (unavailable_poles or {}).items():
            if any(
                pole in axis["poles"] and self.axis_values(entity_id).get(axis["name"]) == pole
                for axis in self.axis_definitions(entity_id)
            ):
                unavailable.add(entity_id)
        return frozenset(unavailable)

    def axis_for_value(self, entity_id, value) -> tuple[str, str] | None:
        """Return the axis and pole named by a text value, if declared."""
        if not self.exists(entity_id) or not isinstance(value, str):
            return None
        query = value.strip().casefold()
        for axis in self._axes(entity_id):
            for pole in axis["poles"]:
                if pole.casefold() == query:
                    return axis["name"], pole
            for alias, pole in axis["aliases"].items():
                if alias.casefold() == query:
                    return axis["name"], pole
        return None

    def set_axis(self, entity_id, value):
        """Set one axis pole while preserving all other axes."""
        if not self.exists(entity_id):
            return self._bad("unknown entity")
        match = self.axis_for_value(entity_id, value)
        if match:
            axis_name, pole = match
            self._replace_axis(entity_id, axis_name, pole)
            return OpResult(True, id=entity_id)
        return self._bad("value does not match an axis")

    def set_conditions(self, entity_id, phrases):
        """Set at most two short ordered conditions, refusing invalid phrases."""
        if not self.exists(entity_id):
            return self._bad("unknown entity")
        cleaned = [str(phrase).strip() for phrase in phrases]
        if len(cleaned) > 2 or any(not phrase or len(phrase) > 40 for phrase in cleaned):
            return self._bad("at most two short conditions are allowed")
        for fact in self._facts("wk_condition", entity_id):
            self.backend.retract_fact(fact)
        for index, phrase in enumerate(cleaned):
            self._add("wk_condition", entity_id, str(index), phrase)
        return OpResult(True, id=entity_id)

    def set_status(self, entity_id, status):
        """Set a supported status, refusing unknown status values."""
        if not self.exists(entity_id):
            return self._bad("unknown entity")
        if status not in {"missing", "destroyed", "incapacitated"}:
            return self._bad("unknown status")
        self._replace("wk_status", entity_id, value=status)
        if status == "missing":
            self.set_unplaced(entity_id, self.unplaced_name(entity_id) or "")
        return OpResult(True, id=entity_id)

    def reveal(self, entity_id):
        """Reveal an entity, refusing unknown IDs."""
        if not self.exists(entity_id):
            return self._bad("unknown entity")
        hidden_facts = self._facts("wk_hidden", entity_id)
        for fact in hidden_facts:
            self.backend.retract_fact(fact)
        if hidden_facts:
            self._replace("wk_was_hidden", entity_id, value="true")
        return OpResult(True, id=entity_id)

    def set_companion(self, companion_id, leader_id):
        """Set a companion's leader, refusing non-character pairs."""
        if (
            not self._is_a(companion_id, "character")
            or not self._is_a(leader_id, "character")
            or companion_id == leader_id
        ):
            return self._bad("companions must be different characters")
        self._replace("wk_companion", companion_id, leader_id)
        return OpResult(True, id=companion_id)

    def clear_companion(self, companion_id):
        """Clear a companion's leader, refusing non-characters."""
        if not self._is_a(companion_id, "character"):
            return self._bad("companion must be a character")
        for fact in self._facts("wk_companion", companion_id):
            self.backend.retract_fact(fact)
        return OpResult(True, id=companion_id)

    def apply_effects(self, effects):
        """Apply supported move, reveal, companion, and axis effects."""
        results = []
        for effect in effects:
            if "move" in effect and "parent" in effect:
                results.append(self._effect_move(effect))
            elif "reveal" in effect:
                results.append(self.reveal(effect["reveal"]))
            elif "accompany" in effect and "with" in effect:
                results.append(self.set_companion(effect["accompany"], effect["with"]))
            elif "set_axis" in effect and "value" in effect:
                results.append(self.set_axis(effect["set_axis"], effect["value"]))
            else:
                results.append(self._bad("unknown story effect"))
        return results

    def _effect_move(self, effect):
        entity_id, parent_id, under, side = (
            effect["move"],
            effect["parent"],
            effect.get("under", False),
            effect.get("side"),
        )
        if not self.exists(entity_id) or not self.exists(parent_id):
            return self._bad("unknown entity")
        parent_id = self._seated_destination(entity_id, parent_id, under=under)
        if parent_id is None:
            return self._bad("vehicle has no free seat")
        reason = self._check(entity_id, parent_id, under, True)
        if reason:
            return self._bad(reason)
        reason = self._placement_reason(entity_id, parent_id, under, side)
        if reason:
            return self._bad(reason)
        old_parent, old_relation = self.parent(entity_id), self.relation(entity_id)
        followers = ()
        new_relation = self._relation(parent_id, under)
        if self._is_a(entity_id, "character"):
            followers = tuple(
                companion_id for companion_id in self.companions(entity_id) if self.alongside(companion_id, entity_id)
            )
        self._keep_first_place(entity_id)
        self._write_placement(entity_id, parent_id, new_relation, side)
        if followers:
            self._move_companions(entity_id, old_parent, parent_id, followers=followers)
        self._transfer_open(old_parent, parent_id, old_relation, new_relation)
        if self._is_a(entity_id, "character"):
            self._enter(parent_id)
        if effect.get("text") is not None:
            self._replace("wk_place_text", entity_id, value=effect["text"])
            for fact in self._facts("wk_moved", entity_id):
                self.backend.retract_fact(fact)
        return OpResult(True, id=entity_id)
