"""Immutable contracts for a Markdown story package."""

from __future__ import annotations

import re
from collections.abc import Collection, Mapping
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictStr, field_validator, model_validator

_ID = r"^[a-z][a-z0-9_]*$"
_SCENE_ID = r"^[1-9][A-Z]$"


class _FrozenSpeakerText(dict[str, str]):
    """Hashable mapping for authored speech that cannot be mutated after loading."""

    def __reduce__(self):
        return type(self), (dict(self),)

    def __hash__(self) -> int:
        return hash(frozenset(self.items()))

    def _immutable(self, *args, **kwargs):
        raise TypeError("speaker_text is immutable")

    __delitem__ = __setitem__ = clear = pop = popitem = setdefault = update = _immutable


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class FactPredicate(_Model):
    """A declarative predicate over a committed fact."""

    fact_id: str = Field(pattern=_ID)
    equals: str | bool | int | None = None


class ActivationRule(_Model):
    all_facts_true: tuple[str, ...] = ()
    any_of: tuple[str, ...] = ()
    at_least: int = 0

    def is_satisfied(self, true_facts):
        return all(fact_id in true_facts for fact_id in self.all_facts_true) and (
            not self.any_of or sum(fact_id in true_facts for fact_id in self.any_of) >= self.at_least
        )

    def minimal_undelivered_facts(self, true_facts):
        """Return the smallest stable set of facts which completes this rule."""

        known = set(true_facts)
        selected: list[str] = []
        for fact_id in self.all_facts_true:
            if fact_id not in known and fact_id not in selected:
                selected.append(fact_id)
        pool_count = sum(fact_id in known for fact_id in self.any_of)
        pool_count += sum(fact_id in self.any_of for fact_id in selected)
        needed = max(0, self.at_least - pool_count)
        for fact_id in self.any_of:
            if needed == 0:
                break
            if fact_id not in known and fact_id not in selected:
                selected.append(fact_id)
                needed -= 1
        return tuple(selected)


class FactDefinition(_Model):
    """A named world predicate and its authoring purpose."""

    id: str = Field(pattern=_ID)
    purpose: str = Field(min_length=1)


class Audience(_Model):
    """The only audiences a declarative revelation may address."""

    kind: Literal["public", "characters", "world_only"]
    character_ids: tuple[str, ...] = ()
    player_visible: bool = False

    @model_validator(mode="after")
    def explicit_character_scope(self) -> Audience:
        if self.kind == "characters" and not self.character_ids:
            raise ValueError("character audience requires character_ids")
        if self.kind != "characters" and self.character_ids:
            raise ValueError("only character audiences may name character_ids")
        if self.kind == "world_only" and self.player_visible:
            raise ValueError("world-only knowledge cannot be player-visible")
        return self


class RevealSource(_Model):
    """One package-owned route that may establish knowledge."""

    kind: Literal["storylet_realization", "canonical_route_event", "scene_entry"]
    storylet_id: str | None = None
    realization_id: str | None = None
    canonical_event_id: str | None = None

    @model_validator(mode="after")
    def complete_route_reference(self) -> RevealSource:
        route_fields = (self.storylet_id, self.realization_id)
        if self.kind == "storylet_realization" and not all(route_fields):
            raise ValueError("storylet realization source requires storylet_id and realization_id")
        if self.kind == "storylet_realization" and self.canonical_event_id:
            raise ValueError("storylet realization source cannot name a canonical route event")
        if self.kind == "canonical_route_event" and (not self.canonical_event_id or any(route_fields)):
            raise ValueError("canonical route event source requires only canonical_event_id")
        if self.kind == "scene_entry" and (any(route_fields) or self.canonical_event_id):
            raise ValueError("scene entry source cannot name another source")
        return self


class Relevance(_Model):
    entity_ids: tuple[str, ...] = ()
    priority: int = 0


class ActionContract(_Model):
    """A semantic description of the player action that can earn a reveal.

    Eligibility still comes from the knowledge record's ``requires`` field.
    The contract does not repeat prerequisites and cannot assert facts.
    """

    targets: tuple[str, ...] = Field(min_length=1)
    act: str = Field(min_length=1)
    positive: tuple[str, ...] = Field(min_length=1)
    near_miss: tuple[str, ...] = Field(min_length=1)

    @field_validator("targets", "positive", "near_miss")
    @classmethod
    def non_empty_values(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if any(not item.strip() for item in value):
            raise ValueError("action contract examples and targets must be non-empty")
        return value

    @field_validator("act")
    @classmethod
    def non_blank_act(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("action contract act must be non-empty")
        return value

    @model_validator(mode="after")
    def distinct_examples(self) -> ActionContract:
        positive = {item.casefold() for item in self.positive}
        if positive & {item.casefold() for item in self.near_miss}:
            raise ValueError("action contract near_miss entries must differ from positive entries")
        return self


class DeliveryVariant(_Model):
    """One fact-qualified replacement for a knowledge delivery sentence."""

    requires: tuple[str, ...] = Field(min_length=1)
    text: str

    @field_validator("requires")
    @classmethod
    def valid_fact_ids(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        invalid = next((fact_id for fact_id in value if re.fullmatch(_ID, fact_id) is None), None)
        if invalid is not None:
            raise ValueError(f"delivery variant requires invalid fact id '{invalid}'")
        return value

    @field_validator("text")
    @classmethod
    def non_blank_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("delivery variant text must not be blank")
        return value


class KnowledgeDefinition(_Model):
    """A player-safe claim whose truth is derived only from its fact effects."""

    id: str = Field(pattern=_ID)
    statement: str = Field(min_length=1)
    entity_ids: tuple[str, ...] = ()
    reach_entity_ids: tuple[str, ...] = ()
    aliases: tuple[str, ...] = Field(min_length=1)
    audience: Audience
    available_in_scenes: tuple[str, ...] = Field(min_length=1)
    requires: tuple[FactPredicate, ...] = ()
    establishes: tuple[RouteOperation, ...] = Field(min_length=1)
    source: RevealSource
    relevance: Relevance = Field(default_factory=Relevance)
    earn_when: str | None = Field(default=None, min_length=1)
    not_yet_known: str | None = Field(default=None, min_length=1, exclude_if=lambda value: value is None)
    action_evidence: tuple[tuple[str, ...], ...] = ()
    must_convey: tuple[tuple[str, ...], ...] = ()
    leak_terms: tuple[str, ...] | None = None
    delivery_text: str | None = None
    draft_exact_handoff: StrictBool = Field(default=False, exclude_if=lambda value: not value)
    authored_only: StrictBool = Field(default=False, exclude_if=lambda value: not value)
    delivery_variants: tuple[DeliveryVariant, ...] = Field(default=(), exclude_if=lambda value: not value)
    speaker_text: Mapping[str, StrictStr] = Field(
        default_factory=_FrozenSpeakerText, exclude_if=lambda value: not value
    )
    action_contract: ActionContract | None = None
    voiceable: StrictBool = Field(default=True, exclude_if=lambda value: value is True)
    repeatable: StrictBool = Field(default=False, exclude_if=lambda value: value is False)
    shown_once: bool = Field(default=False, exclude_if=lambda value: value is False)
    recalled_by: tuple[str, ...] = Field(default=(), exclude_if=lambda value: not value)

    @field_validator("speaker_text")
    @classmethod
    def non_blank_speaker_text(cls, value: Mapping[str, StrictStr]) -> Mapping[str, StrictStr]:
        for speaker_id, text in value.items():
            if re.fullmatch(_ID, speaker_id) is None:
                raise ValueError(f"speaker_text has malformed speaker id '{speaker_id}'")
            if not text.strip():
                raise ValueError(f"speaker_text for '{speaker_id}' must not be blank")
        return _FrozenSpeakerText(value)

    @model_validator(mode="after")
    def exact_handoff_requires_delivery(self) -> KnowledgeDefinition:
        if self.draft_exact_handoff and (not self.action_evidence or not self.delivery_text or not self.earn_when):
            raise ValueError(
                f"claim {self.id}: draft_exact_handoff requires action evidence, delivery text and earn_when"
            )
        return self

    @model_validator(mode="after")
    def authored_only_requires_exact_handoff(self) -> KnowledgeDefinition:
        if self.authored_only and not self.draft_exact_handoff:
            raise ValueError(f"claim {self.id}: authored_only requires draft_exact_handoff=true")
        return self

    @model_validator(mode="after")
    def speaker_text_requires_voiceable(self) -> KnowledgeDefinition:
        if self.speaker_text and not self.voiceable:
            raise ValueError("speaker_text requires voiceable=true")
        return self

    @model_validator(mode="after")
    def recalled_by_requires_shown_once(self) -> KnowledgeDefinition:
        if self.recalled_by and not self.shown_once:
            raise ValueError(f"claim {self.id}: recalled_by requires shown_once=true")
        return self


class SceneFrame(_Model):
    """A concise, explicitly player-safe immediate scene situation."""

    scene_id: str = Field(pattern=_SCENE_ID)
    situation: str = ""
    pressure: str = Field(min_length=1)


class KnowledgeCatalog(_Model):
    """Versioned knowledge source interpreted consistently by saves and runtime."""

    schema_version: Literal["2.0"]
    facts: tuple[FactDefinition, ...] = Field(min_length=1)
    scene_frames: tuple[SceneFrame, ...] = Field(min_length=1)
    knowledge: tuple[KnowledgeDefinition, ...] = Field(min_length=1)


class KnowledgeIndexes(_Model):
    """Immutable lookup tables compiled once at package load time."""

    by_id: Mapping[str, KnowledgeDefinition]
    facts_to_knowledge: Mapping[str, tuple[str, ...]]
    source_to_knowledge: Mapping[str, tuple[str, ...]]
    scene_to_candidates: Mapping[str, tuple[str, ...]]
    alias_to_knowledge: Mapping[str, tuple[str, ...]]
    audience_to_known_terms: Mapping[str, tuple[str, ...]]
    prerequisite_dependents: Mapping[str, tuple[str, ...]]
    entity_alias_to_entities: Mapping[str, tuple[str, ...]] = {}
    term_to_knowledge: Mapping[str, tuple[str, ...]] = {}
    leak_term_to_knowledge: Mapping[str, tuple[str, ...]] = {}
    protected_terms: tuple[str, ...] = ()
    disclosure_guards: Mapping[str, tuple[str, ...]] = {}


class DisclosureGuard(_Model):
    id: str = Field(pattern=_ID)
    terms: tuple[str, ...] = Field(min_length=1)
    audience: Literal["player"] = "player"
    unlock_fact: str | None = None
    unlock_knowledge_id: str | None = Field(default=None, pattern=_ID)

    @field_validator("terms")
    @classmethod
    def non_blank_terms(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if any(not term.strip() for term in value):
            raise ValueError("disclosure guard terms must be non-blank")
        return value

    @model_validator(mode="after")
    def exactly_one_unlock(self):
        if (self.unlock_fact is None) == (self.unlock_knowledge_id is None):
            raise ValueError("disclosure guard must set exactly one unlock_fact or unlock_knowledge_id")
        return self


class Entity(_Model):
    id: str = Field(pattern=_ID)
    name: str = Field(min_length=1)
    aliases: tuple[str, ...] = ()
    scoped_aliases: tuple[str, ...] = ()
    blocks_passage: StrictBool = False
    disclosure: Literal["legacy", "public"] = "legacy"
    fallback_ids: tuple[str, ...] = ()
    unnamed_label: str | None = None
    named_by: str | None = Field(default=None, pattern=_ID)
    # plot.md biographies are written for a reader who already knows the ending, so a
    # character's own concealed history can sit inside the paragraph that introduces
    # them. Setting this replaces that paragraph for prompt purposes only; plot.md
    # remains narrative ground truth and is never edited to accommodate the narrator.
    narrator_bio: str | None = None

    @model_validator(mode="after")
    def validate_unnamed_label_pair(self):
        if (self.unnamed_label is None) != (self.named_by is None):
            raise ValueError(f"character '{self.name}' must declare both unnamed_label and named_by")
        return self


def _validate_axes(value):
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError("axes must be a list")
    result = []
    for axis in value:
        if not isinstance(axis, Mapping) or len(axis) != 2:
            raise ValueError("each axis must map exactly two poles to alias lists")
        poles = list(axis)
        if any(not isinstance(pole, str) or not pole.strip() for pole in poles):
            raise ValueError("axis poles must be non-empty")
        if any(not isinstance(aliases, list) for aliases in axis.values()):
            raise ValueError("axis aliases must be lists")
        first_words = {poles[0].casefold(), *(str(alias).casefold() for alias in axis[poles[0]])}
        second_words = {poles[1].casefold(), *(str(alias).casefold() for alias in axis[poles[1]])}
        if first_words & second_words:
            raise ValueError("axis poles and aliases must not overlap")
        result.append({pole: list(aliases) for pole, aliases in axis.items()})
    return result


class Group(Entity):
    blocks_passage_when: str | None = Field(default=None, pattern=_ID)


class Location(Entity):
    parent: str | None = Field(default=None, pattern=_ID)
    owner: str | None = Field(default=None, pattern=_ID)
    room_kind: str | None = None
    background_remove: tuple[str, ...] = ()
    description: str | None = None
    closes_when: str | None = Field(default=None, pattern=_ID)
    reached_through: str | None = Field(default=None, pattern=_ID)
    closed_text: str | None = None

    @field_validator("closed_text")
    @classmethod
    def non_blank_closed_text(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("closed_text must be a non-blank string")
        return value


class ItemViewBlockedBy(_Model):
    axis: str = Field(pattern=_ID)
    pole: str = Field(pattern=_ID)

    model_config = ConfigDict(extra="forbid", frozen=True)


class ItemView(_Model):
    from_: str = Field(alias="from", pattern=_ID)
    blocked_by: ItemViewBlockedBy | None = None

    model_config = ConfigDict(extra="forbid", frozen=True, populate_by_name=True)


class Item(Entity):
    # A fixed thing is furniture or part of the scene, so the engine keeps its authored place.
    fixed: bool | None = None
    kind: str = Field(default="thing", pattern=_ID)
    openable: bool = False
    open: bool = False
    hidden: bool = False
    description: str | None = Field(default=None, min_length=1, max_length=300)
    contents: list[str] = Field(default_factory=list)
    view: list[ItemView] = []
    contents_complete: StrictBool = False
    owner: str | None = Field(default=None, pattern=_ID)
    enterable: bool | None = None
    enter_pole: str | None = Field(default=None, pattern=_ID)
    unavailable: str | None = Field(default=None, pattern=_ID)
    seat_for: str | None = Field(default=None, pattern=_ID)
    opens: list[str] = []
    positions: tuple[str, ...] = ()
    use_seated: bool = False
    use_held: bool = False
    right_text: str | None = None
    enter_text: str | None = None
    leave_text: str | None = None
    take_text: str | None = Field(default=None, min_length=1)
    contents_take_text: str | None = Field(default=None, min_length=1)
    notice_text: str | None = Field(default=None, min_length=1)
    axes: list[dict[str, list[str]]] = Field(default_factory=list)
    facets: Mapping[str, tuple[str, ...]] = Field(default_factory=dict)
    authored_facets: Mapping[str, str] = Field(default_factory=dict)

    @field_validator("positions")
    @classmethod
    def validate_positions(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if any(not position.strip() for position in value) or len(set(value)) != len(value):
            raise ValueError("positions must contain distinct non-empty names")
        return value

    @field_validator("opens")
    @classmethod
    def validate_opens(cls, value: list[str]) -> list[str]:
        if any(re.fullmatch(_ID, target) is None for target in value):
            raise ValueError("opens ids must match the story ID pattern")
        return value

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("description must not be blank")
        return value

    @field_validator("axes", mode="before")
    @classmethod
    def validate_axes(cls, value):
        return _validate_axes(value)

    @model_validator(mode="after")
    def validate_facets(self) -> Item:
        _validate_facet_values(self.facets)
        _validate_authored_facets(self.authored_facets)
        if len(set(self.facets) | set(self.authored_facets)) > 3:
            raise ValueError("too many facets")
        return self


def _validate_facet_values(values: Mapping[str, tuple[str, ...]]) -> None:
    for name, palette in values.items():
        if not isinstance(name, str) or not name.strip() or not palette:
            raise ValueError("facet names and value lists must not be empty")
        if any(not isinstance(value, str) or not value.strip() for value in palette):
            raise ValueError("facet values must not be blank")
        if len(palette) != len(set(palette)):
            raise ValueError("facet values must not contain duplicates")


def _validate_authored_facets(values: Mapping[str, str]) -> None:
    for name, value in values.items():
        if not isinstance(name, str) or not name.strip() or not isinstance(value, str) or not value.strip():
            raise ValueError("facet names and values must not be blank")


class PropDeclaration(_Model):
    id: str = Field(pattern=_ID)
    name: str = Field(min_length=1, max_length=80)
    parents: tuple[str, ...] = Field(min_length=1)
    fixed: StrictBool = False
    facets: Mapping[str, tuple[str, ...]] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_facets(self) -> PropDeclaration:
        _validate_facet_values(self.facets)
        if len(self.facets) > 3:
            raise ValueError("too many facets")
        return self


class Npc(Entity):
    axes: list[dict[str, list[str]]] = Field(default_factory=list)
    unavailable: str | None = Field(default=None, pattern=_ID)
    blocks_passage_when: str | None = Field(default=None, pattern=_ID)
    # Written line that ends a promise made to this character once looking again finds nothing.
    kept_promise_line: str | None = None

    @field_validator("axes", mode="before")
    @classmethod
    def validate_axes(cls, value):
        return _validate_axes(value)


class WorldEffect(_Model):
    move: str | None = Field(default=None, pattern=_ID)
    parent: str | None = Field(default=None, pattern=_ID)
    text: str | None = Field(default=None, min_length=1)
    under: bool = False
    reveal: str | None = Field(default=None, pattern=_ID)
    accompany: str | None = Field(default=None, pattern=_ID)
    with_: str | None = Field(default=None, alias="with", pattern=_ID)
    set_axis: str | None = Field(default=None, pattern=_ID)
    value: str | None = None

    model_config = ConfigDict(extra="forbid", frozen=True, populate_by_name=True)

    @model_validator(mode="after")
    def one_shape(self) -> WorldEffect:
        values = self.model_dump(exclude_none=True, exclude_defaults=True, by_alias=True)
        if self.move is not None:
            valid = set(values) <= {"move", "parent", "text", "under"} and self.parent is not None
        elif self.reveal is not None:
            valid = set(values) == {"reveal"}
        elif self.accompany is not None:
            valid = set(values) == {"accompany", "with"} and self.with_ is not None
        elif self.set_axis is not None:
            valid = set(values) == {"set_axis", "value"} and self.value is not None
        else:
            valid = False
        if not valid:
            raise ValueError("world effect must use exactly one supported shape")
        return self


_LEADING_DETERMINERS = frozenset({"the", "a", "an", "this", "that", "her", "his", "their", "its"})


def normalize_term(value: str) -> str:
    """Remove one leading determiner from a multi-word lookup phrase."""

    words = value.casefold().split()
    if len(words) > 1 and words[0] in _LEADING_DETERMINERS:
        return " ".join(words[1:])
    return value.casefold()


def term_lookup_forms(value: str) -> tuple[str, ...]:
    """Return the exact and determiner-normalized forms for an index lookup."""

    folded = value.casefold()
    normalized = normalize_term(value)
    if normalized == folded:
        return (folded,)
    return (folded, normalized)


def entity_surface_forms(entity: Entity) -> tuple[str, ...]:
    """Return authored display-name and alias forms for deterministic screening."""

    forms = {entity.name.casefold(), *(alias.casefold() for alias in entity.aliases)}
    return tuple(sorted(form for form in forms if form))


class ItemPlacement(_Model):
    placement: str | None = Field(default=None, min_length=1)
    while_fact_false: str | None = Field(default=None, pattern=_ID)
    while_fact_true: str | None = Field(default=None, pattern=_ID)
    parent: str | None = Field(default=None, pattern=_ID)
    text: str | None = Field(default=None, min_length=1)
    under: bool = False
    part_of: bool = False

    @model_validator(mode="after")
    def one_visibility_guard(self) -> ItemPlacement:
        old_form = self.placement is not None
        new_form = self.parent is not None
        if old_form == new_form:
            raise ValueError("item placement must use exactly one of placement or parent")
        if old_form and (self.text is not None or self.under or self.part_of):
            raise ValueError("old-form item placement cannot use text, under, or part_of")
        if new_form and (self.while_fact_false is not None or self.while_fact_true is not None):
            raise ValueError("new-form item placement cannot use visibility guards")
        if self.under and self.part_of:
            raise ValueError("item placement cannot be both under and part_of")
        if self.while_fact_false is not None and self.while_fact_true is not None:
            raise ValueError("item placement may have at most one visibility guard")
        return self


class CharacterPlacement(_Model):
    parent: str = Field(pattern=_ID)
    text: str | None = Field(default=None, min_length=1)


class StoryBreak(_Model):
    id: str = Field(pattern=_ID)
    scene_id: str = Field(pattern=_SCENE_ID)
    thing: str = Field(pattern=_ID)
    holder: str = Field(pattern=_ID)
    fact: str = Field(pattern=_ID)
    warning: str = Field(min_length=1)
    also_sets: dict[str, StrictBool] = Field(default_factory=dict)

    @field_validator("warning")
    @classmethod
    def non_blank_warning(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("story break warning must be non-blank")
        return value


class Passage(_Model):
    id: str = Field(pattern=_ID)
    scene_id: str = Field(pattern=_SCENE_ID)
    notes: tuple[str, ...] = Field(min_length=1, max_length=16)
    if_command: str = ""
    when: Mapping[str, bool] = {}
    holding: str | None = Field(default=None, pattern=_ID)
    present: str | None = Field(default=None, pattern=_ID)
    tells: str | None = Field(default=None, pattern=_ID)
    sets: str | None = Field(default=None, pattern=_ID)
    words: tuple[str, ...] = ()

    @model_validator(mode="after")
    def paired_set_words(self) -> Passage:
        if (self.sets is None) != (not self.words):
            raise ValueError("passage sets and words must be provided together")
        return self

    @field_validator("notes")
    @classmethod
    def non_blank_notes(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if any(not note.strip() for note in value):
            raise ValueError("passage notes must be non-blank")
        return value


def placement_text(placement: str | ItemPlacement) -> str | None:
    if isinstance(placement, str):
        return placement
    return placement.placement if placement.placement is not None else placement.text


def item_placement_is_visible(placement: str | ItemPlacement, facts) -> bool:
    """Return whether a placement is visible under the supplied fact store."""

    if isinstance(placement, str):
        return True
    true_facts = {
        fact.predicate for fact in facts.asserted if (fact.value if fact.value is not None else fact.object) == "true"
    }
    if placement.while_fact_false is not None:
        return placement.while_fact_false not in true_facts
    if placement.while_fact_true is not None:
        return placement.while_fact_true in true_facts
    return True


class Character(_Model):
    """One principal character and the biography the narrator may be told."""

    id: str = Field(pattern=_ID)
    name: str = Field(min_length=1)
    bio: str = Field(min_length=1)


class KindDeclaration(_Model):
    id: str = Field(pattern=_ID)
    is_: tuple[str, ...] = Field(default=(), alias="is")
    enterable: bool = False
    fixed: bool | None = None

    model_config = ConfigDict(extra="forbid", frozen=True, populate_by_name=True)


class WorldSource(_Model):
    story_id: str = Field(pattern=_ID)
    protagonist_id: str = Field(pattern=_ID)
    locations: tuple[Location, ...]
    npcs: tuple[Npc, ...]
    items: tuple[Item, ...]
    groups: tuple[Group, ...] = ()
    kinds: tuple[KindDeclaration, ...] = ()
    facts: tuple[str, ...] = ()
    fact_effects: Mapping[str, tuple[WorldEffect, ...]] = {}
    names: Mapping[str, str] = {}
    protected_knowledge: tuple[str, ...] = ()
    protected_entities: tuple[str, ...] = ()
    disclosure_guards: tuple[DisclosureGuard, ...] = ()
    props: tuple[PropDeclaration, ...] = ()
    story_breaks: tuple[StoryBreak, ...] = Field(default=(), exclude_if=lambda value: not value)
    passages: tuple[Passage, ...] = Field(default=(), exclude_if=lambda value: not value)

    @model_validator(mode="after")
    def validate_character_name_facts(self):
        declared_facts = set(self.facts)
        for character in self.npcs:
            if character.named_by is not None and character.named_by not in declared_facts:
                raise ValueError(f"character '{character.name}' names undeclared story fact '{character.named_by}'")
        return self

    @model_validator(mode="before")
    @classmethod
    def split_fact_effects(cls, data):
        if not isinstance(data, Mapping):
            return data
        values = dict(data)
        if "facts" not in values:
            return values
        facts = []
        effects = dict(values.get("fact_effects", {}))
        for entry in values.get("facts", ()):
            if isinstance(entry, str):
                facts.append(entry)
            elif isinstance(entry, Mapping):
                fact_id = entry.get("id")
                facts.append(fact_id)
                effects[fact_id] = entry.get("on_assert", ())
            else:
                facts.append(entry)
        values["facts"] = facts
        values["fact_effects"] = effects
        return values


class EntryTextVariant(_Model):
    requires: tuple[str, ...] = Field(min_length=1)
    text: str = Field(min_length=1)


class EndingVariant(_Model):
    requires: tuple[str, ...] = Field(min_length=1)
    text: str = Field(min_length=1)

    @field_validator("text")
    @classmethod
    def non_blank_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("ending variant text must not be empty")
        return value


class SceneMetadata(_Model):
    scene_id: str = Field(pattern=_SCENE_ID)
    location_id: str = Field(pattern=_ID)
    freytag_phase: Literal[
        "exposition", "inciting_incident", "rising_action", "crisis", "climax", "falling_action", "resolution"
    ]
    objective: str = Field(min_length=1)
    participant_ids: tuple[str, ...] = ()
    item_ids: tuple[str, ...] = ()
    mentioned_item_ids: tuple[str, ...] = ()
    entry_text: str = Field(min_length=1)
    entry_variants: tuple[EntryTextVariant, ...] = ()
    scripted_opening: bool = False
    route_walk: StrictBool = Field(default=True, exclude_if=lambda value: value is True)
    transition_ids: tuple[str, ...] = ()
    bridge_text: Mapping[str, str] = {}
    item_placements: Mapping[str, str | ItemPlacement] = {}
    companions: tuple[str, ...] = ()
    wants: Mapping[str, StrictStr] = {}
    pressure_moments: Mapping[str, tuple[StrictStr, ...]] = {}
    character_placements: Mapping[str, CharacterPlacement] = {}
    setting_facts: tuple[str, ...] = ()
    prop_pool: tuple[str, ...] = ()

    @field_validator("setting_facts")
    @classmethod
    def non_blank_setting_facts(cls, values: tuple[str, ...]) -> tuple[str, ...]:
        if any(not value.strip() for value in values):
            raise ValueError("setting_facts entries must not be empty or whitespace-only")
        return values


def scene_entry_texts(metadata: SceneMetadata, true_facts: Collection[str]) -> tuple[str, ...]:
    """Return the base entry and every fact-qualified entry variant in order."""

    facts = set(true_facts)
    return (
        metadata.entry_text,
        *(variant.text for variant in metadata.entry_variants if set(variant.requires) <= facts),
    )


class SceneBeat(_Model):
    """One authored sub-beat of a scene and its concrete delivery details."""

    id: str = Field(pattern=r"^[1-9][A-Z]\.[1-9]$")
    anchor: str = Field(pattern=r"^[a-z0-9-]+$")
    title: str = Field(min_length=1)
    prose: str = Field(min_length=1)
    details: tuple[str, ...] = Field(min_length=3, max_length=7)


class Scene(_Model):
    metadata: SceneMetadata
    prose: str = Field(min_length=1)
    beats: Mapping[str, SceneBeat]
    opening_beat: SceneBeat


class Transition(_Model):
    id: str = Field(pattern=_ID)
    source_scene_id: str = Field(pattern=_SCENE_ID)
    target_scene_id: str = Field(pattern=_SCENE_ID)
    priority: int = Field(ge=0)
    triggers: tuple[FactPredicate, ...] = Field(min_length=1)
    required_dependencies: tuple[str, ...] = ()
    leaves_when_ready: StrictBool = False


class StoryEnding(_Model):
    scene_id: str = Field(pattern=_SCENE_ID)
    when: tuple[FactPredicate, ...] = Field(min_length=1)
    text: str = Field(min_length=1)
    marker: str = Field(min_length=1)
    variants: tuple[EndingVariant, ...] = ()

    @field_validator("text", "marker")
    @classmethod
    def non_blank_text(cls, value: str, info) -> str:
        value = value.strip()
        if not value:
            raise ValueError(f"ending {info.field_name} must not be empty")
        if info.field_name == "marker" and any(character in value for character in "\r\n"):
            raise ValueError("ending marker must be one line")
        return value


class ScenePacing(_Model):
    scene_id: str = Field(pattern=_SCENE_ID)
    min_turns: int = Field(ge=0)
    nudge_after_turns: int = Field(ge=1)
    handoff_after_turns: int = Field(ge=1)

    @model_validator(mode="after")
    def ordered(self) -> ScenePacing:
        if not self.min_turns <= self.nudge_after_turns <= self.handoff_after_turns:
            raise ValueError("pacing turn allocations must be ordered")
        return self


class PacingRealization(_Model):
    """One player-safe, observable realization of a pacing event."""

    when: tuple[FactPredicate, ...] = ()
    text: str = Field(min_length=1)
    verbatim: StrictBool = False
    elsewhere: str | None = Field(default=None, min_length=1, exclude_if=lambda value: value is None)
    told_by: tuple[str, ...] = Field(default=(), exclude_if=lambda value: not value)

    @field_validator("text")
    @classmethod
    def non_blank_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("text must not be empty")
        return value

    @field_validator("elsewhere")
    @classmethod
    def non_blank_elsewhere(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("elsewhere must not be empty")
        return value


class PacingEvent(_Model):
    """A package-declared, deterministic deadline complication."""

    id: str = Field(pattern=_ID)
    scene_id: str = Field(pattern=_SCENE_ID)
    at_turn: int = Field(ge=0)
    when: tuple[FactPredicate, ...] = Field(
        default=(), description="Conditions that must also hold before the event fires."
    )
    unless: tuple[str, ...] = Field(default=(), description="Fact IDs that prevent the event while true.")
    effects: tuple[FactPredicate, ...] = Field(min_length=1)
    transition_id: str | None = Field(default=None, pattern=_ID)
    where: str | None = Field(default=None, pattern=_ID, exclude_if=lambda value: value is None)
    realizations: tuple[PacingRealization, ...] = ()
    delivers: tuple[str, ...] = Field(default=(), exclude_if=lambda value: not value)
    trailing: StrictBool = Field(
        default=False,
        exclude_if=lambda value: value is False,
        description="Apply the event after the player's action is narrated.",
    )
    waits_for_quiet_turn: StrictBool = Field(
        default=False,
        exclude_if=lambda value: value is False,
        description="Hold a where-bound event until a turn that delivered no find has passed.",
    )

    @field_validator("delivers")
    @classmethod
    def distinct_deliveries(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        invalid = next((item for item in value if re.fullmatch(_ID, item) is None), None)
        if invalid is not None:
            raise ValueError(f"delivers contains malformed knowledge id '{invalid}'")
        if len(value) != len(set(value)):
            raise ValueError("delivers must not contain duplicate knowledge ids")
        return value


class PacingSource(_Model):
    budget_seconds: int = Field(ge=0)
    scenes: tuple[ScenePacing, ...]
    transitions: tuple[Transition, ...]
    events: tuple[PacingEvent, ...] = ()
    ending: StoryEnding | None = None


class Storylet(_Model):
    id: str = Field(pattern=r"^SL-[1-9][A-Z]-[A-Z]$")
    scene_id: str = Field(pattern=_SCENE_ID)
    title: str = Field(min_length=1)
    source_links: tuple[str, ...] = Field(min_length=1)
    sections: dict[str, str]
    earliest_turn: int = Field(ge=0)
    target_turn: int = Field(ge=0)
    latest_turn: int = Field(ge=0)

    @model_validator(mode="after")
    def ordered(self) -> Storylet:
        if not self.earliest_turn <= self.target_turn <= self.latest_turn:
            raise ValueError("storylet turn offsets must be ordered")
        return self


class RouteOperation(_Model):
    op: Literal["assert", "retract"]
    fact_id: str = Field(pattern=_ID)
    value: str | bool | int | None = None


class Connection(_Model):
    id: str = Field(pattern=_ID)
    from_place_id: str = Field(pattern=_ID)
    to_place_id: str = Field(pattern=_ID)
    via_id: str | None = Field(default=None, pattern=_ID)
    access_fact_id: str | None = Field(default=None, pattern=_ID)
    consequences: tuple[RouteOperation, ...] = ()
    arrival_text: str = Field(min_length=1)

    @field_validator("arrival_text")
    @classmethod
    def non_blank_arrival_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("arrival_text must not be empty")
        return value


class FactDelivery(_Model):
    """A diegetic, player-safe way to carry an unearned fact forward."""

    fact_id: str = Field(pattern=_ID)
    scene_id: str = Field(pattern=_SCENE_ID)
    source_kind: Literal["message", "npc", "broadcast", "observation", "inference"]
    source_entity_id: str | None = None
    must_convey: tuple[tuple[str, ...], ...] = Field(min_length=2)
    fallback_text: str = Field(min_length=1)
    cue_text: str | None = None
    escalation_text: str | None = None
    nudge_text: str | None = None
    skip_cue_when: tuple[FactPredicate, ...] = ()
    cue_requires: tuple[FactPredicate, ...] = ()
    cue_where: str | None = Field(default=None, pattern=_ID)
    costs: tuple[RouteOperation, ...] = ()

    @field_validator("cue_text")
    @classmethod
    def non_empty_cue_text(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("cue_text must not be empty")
        return value

    @field_validator("escalation_text")
    @classmethod
    def non_empty_escalation_text(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("escalation_text must not be empty")
        return value

    @field_validator("nudge_text")
    @classmethod
    def non_empty_nudge_text(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("nudge_text must not be empty")
        return value


class RouteRealization(_Model):
    id: str = Field(min_length=1)
    dramatic_intent: str = Field(min_length=1)
    source_beats: tuple[str, ...] = ()
    operations: tuple[RouteOperation, ...] = ()
    eligible_storylet_event_id: str | None = None
    helps_transition_triggers: tuple[str, ...] = ()
    protected_knowledge_boundaries: tuple[str, ...] = ()


class StoryletRoute(_Model):
    id: str = Field(pattern=r"^SL-[1-9][A-Z]-[A-Z]$")
    scene_id: str = Field(pattern=_SCENE_ID)
    title: str = Field(min_length=1)
    activation_conditions: tuple[FactPredicate, ...] = ()
    earliest_turn: int = Field(ge=0)
    target_turn: int = Field(ge=0)
    latest_turn: int = Field(ge=0)
    pressure_role: str = Field(min_length=1)
    realizations: tuple[RouteRealization, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def ordered(self) -> StoryletRoute:
        if not self.earliest_turn <= self.target_turn <= self.latest_turn:
            raise ValueError("storylet route turn offsets must be ordered")
        return self


class IncidentOutcome(_Model):
    id: str = Field(pattern=_ID)
    storylet_id: str = Field(pattern=r"^SL-[1-9][A-Z]-[A-Z]$")
    realization_id: str = Field(min_length=1)
    advantages: tuple[str, ...] = Field(min_length=1)
    costs: tuple[str, ...] = ()


class Incident(_Model):
    id: str = Field(pattern=_ID)
    scene_id: str = Field(pattern=_SCENE_ID)
    outcomes: tuple[IncidentOutcome, ...] = Field(min_length=2)
    recovery_storylet_id: str = Field(pattern=r"^SL-[1-9][A-Z]-[A-Z]$")
    missed_window_event_id: str = Field(pattern=_ID)
    successor_transition_id: str | None = Field(default=None, pattern=_ID)
    observation_knowledge_ids: tuple[str, ...] = ()
    completes_scene: StrictBool = True


class CanonicalRouteEvent(_Model):
    id: str = Field(min_length=1)
    scene_id: str = Field(pattern=_SCENE_ID)
    activation: ActivationRule
    operations: tuple[RouteOperation, ...] = Field(min_length=1)
    realization_storylets: tuple[str, ...] = ()
    fallback_text: str | None = None
    delivery_text: str | None = None

    @field_validator("delivery_text")
    @classmethod
    def non_empty_delivery_text(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("delivery_text must not be empty")
        return value


class StoryletRoutesSource(_Model):
    story_id: str = Field(pattern=_ID)
    canonical_scene_chain: tuple[str, ...] = Field(min_length=1)
    sole_ending_scene_id: str = Field(pattern=_SCENE_ID)
    storylets: tuple[StoryletRoute, ...]
    bridge_events: tuple[CanonicalRouteEvent, ...] = ()
    resolution_events: tuple[CanonicalRouteEvent, ...] = ()


class StoryPackage(_Model):
    """The immutable input to the future scene runtime."""

    story_id: str = Field(pattern=_ID)
    protagonist_id: str = Field(pattern=_ID)
    genre: str = ""
    characters: tuple[Character, ...] = ()
    scenes: tuple[Scene, ...]
    world: WorldSource
    pacing: PacingSource
    storylets: tuple[Storylet, ...]
    storylet_routes: StoryletRoutesSource
    knowledge: KnowledgeCatalog
    knowledge_indexes: KnowledgeIndexes
    deliveries: tuple[FactDelivery, ...]
    incidents: tuple[Incident, ...] = ()
    connections: tuple[Connection, ...] = ()
    follow_up_realization_ids: frozenset[str] = Field(default_factory=frozenset, exclude=True)
    repeatable_realization_ids: frozenset[str] = Field(default_factory=frozenset, exclude=True)

    @model_validator(mode="after")
    def index_follow_up_realizations(self) -> StoryPackage:
        sibling_effects: dict[tuple[str, str], set[str]] = {}
        for item in self.knowledge.knowledge:
            source = item.source
            if source.kind != "storylet_realization" or source.storylet_id is None or source.realization_id is None:
                continue
            sibling_effects.setdefault((source.storylet_id, source.realization_id), set()).update(
                effect.fact_id
                for effect in item.establishes
                if effect.op == "assert" and str(effect.value).lower() == "true"
            )
        follow_ups = {
            item.source.realization_id
            for item in self.knowledge.knowledge
            if item.source.kind == "storylet_realization"
            and item.source.storylet_id is not None
            and item.source.realization_id is not None
            and any(
                (predicate.equals is True or str(predicate.equals).lower() == "true")
                and predicate.fact_id
                in {
                    fact_id
                    for (storylet_id, realization_id), fact_ids in sibling_effects.items()
                    if storylet_id == item.source.storylet_id and realization_id != item.source.realization_id
                    for fact_id in fact_ids
                }
                for predicate in item.requires
            )
        }
        object.__setattr__(self, "follow_up_realization_ids", frozenset(follow_ups))
        repeatables = {
            item.source.realization_id
            for item in self.knowledge.knowledge
            if item.repeatable and item.source.kind == "storylet_realization" and item.source.realization_id is not None
        }
        object.__setattr__(self, "repeatable_realization_ids", frozenset(repeatables))
        return self

    @property
    def fact_ids(self) -> frozenset[str]:
        return frozenset(self.world.facts)
