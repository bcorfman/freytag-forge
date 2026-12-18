"""Short-lived, fact-derived referents for exact action evidence matching."""

from __future__ import annotations

import functools
import re
from collections.abc import Iterable
from dataclasses import dataclass

from storygame.runtime.candidate_matcher import _SYNONYM_CLASSES, _words
from storygame.runtime.knowledge import _entity_surface_forms
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE, explain_reveal
from storygame.runtime.validation import predicate_matches


@functools.cache
def _compiled(pattern: str, flags: int = 0) -> re.Pattern[str]:
    return re.compile(pattern, flags)


_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "at",
        "along",
        "by",
        "for",
        "from",
        "her",
        "his",
        "i",
        "in",
        "into",
        "is",
        "it",
        "its",
        "my",
        "of",
        "on",
        "over",
        "that",
        "the",
        "their",
        "them",
        "this",
        "to",
        "through",
        "with",
        "you",
    }
)
_PERSONAL_PRONOUNS = frozenset(
    {
        "i",
        "me",
        "my",
        "mine",
        "you",
        "your",
        "yours",
        "he",
        "him",
        "his",
        "she",
        "her",
        "hers",
        "it",
        "its",
        "we",
        "us",
        "our",
        "ours",
        "they",
        "them",
        "their",
        "theirs",
    }
)
_SYNONYM_WORDS = frozenset(
    word for synonym_class in _SYNONYM_CLASSES for phrase in synonym_class for word in _words(phrase)
)


@dataclass(frozen=True)
class EvidenceRecord:
    source_id: str
    source_kind: str
    text: str
    turn_index: int
    visit_entered_at: int
    entity_ids: tuple[str, ...]
    reach_entity_ids: tuple[str, ...]


def _entities(state):
    world = state.package.world
    return (*world.locations, *world.npcs, *world.groups, *world.items)


def named_entity_ids(state, player_input: str) -> frozenset[str]:
    folded_input = player_input.casefold()
    return frozenset(
        entity.id
        for entity in _entities(state)
        if any(
            _compiled(rf"(?<!\w){re.escape(form)}(?!\w)").search(folded_input) for form in _entity_surface_forms(entity)
        )
    )


def _content_words(value: str) -> frozenset[str]:
    return frozenset(word for word in _words(value) if word not in _STOPWORDS and word not in _SYNONYM_WORDS)


def _character_words(state) -> frozenset[str]:
    words: set[str] = set()
    for character in state.package.world.npcs:
        for surface in _entity_surface_forms(character):
            for word in _words(surface):
                words.add(word)
                words.add(word[:-2] if word.endswith("'s") else f"{word}'s")
    return frozenset(words)


def _current_scene_record(state):
    """Return the latest accepted non-transition turn after the current scene entry."""

    if not state.turn_records:
        return None
    record = state.turn_records[-1]
    if state.turn_index <= state.scene_entered_at_turn or getattr(record, "transition_id", None) is not None:
        return None
    return record


def _staged_cue_entries(state) -> tuple[tuple[str, object, str], ...]:
    if state.turn_index <= state.scene_entered_at_turn:
        return ()

    evidence: list[tuple[str, object, str]] = []
    for stage in getattr(state, "cue_stages", ()):
        if (
            stage.fact_id not in state.delivered_cue_ids
            or stage.last_turn != state.turn_index - 1
            or stage.visit_entered_at != state.scene_entered_at_turn
        ):
            continue
        delivery = next(
            (
                delivery
                for delivery in state.package.deliveries
                if delivery.fact_id == stage.fact_id and delivery.scene_id == state.current_scene_id
            ),
            None,
        )
        if delivery is None:
            continue
        if (
            stage.stage == 1
            and delivery.skip_cue_when
            and all(predicate_matches(predicate, state.facts) for predicate in delivery.skip_cue_when)
        ):
            continue
        cue_text = delivery.escalation_text if stage.stage == 2 else delivery.cue_text
        if stage.stage == 2 and not cue_text:
            cue_text = delivery.cue_text
        if not cue_text:
            continue
        fact_ids = (delivery.fact_id, *(cost.fact_id for cost in delivery.costs if cost.op == "assert"))
        knowledge_ids = tuple(
            dict.fromkeys(
                knowledge_id
                for fact_id in fact_ids
                for knowledge_id in state.package.knowledge_indexes.facts_to_knowledge.get(fact_id, ())
            )
        )
        for knowledge_id in knowledge_ids:
            entry = state.package.knowledge_indexes.by_id[knowledge_id]
            if (
                state.current_scene_id in entry.available_in_scenes
                and explain_reveal(state, PLAYER_AUDIENCE, entry).eligible
            ):
                evidence.append((delivery.fact_id, entry, cue_text))
    return tuple(evidence)


def _ordered_union(*groups: Iterable[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(item for group in groups for item in group))


def collect_recent_evidence(state) -> tuple[EvidenceRecord, ...]:
    """Collect exact, scene-local material presented on the preceding accepted turn."""

    record = _current_scene_record(state)
    if record is None:
        return ()

    turn_index = state.turn_index - 1
    visit_entered_at = state.scene_entered_at_turn
    reveal_ids = set(record.reveal_ids)
    evidence: list[EvidenceRecord] = []
    for source_id, text in getattr(record, "presented_reveal_texts", ()):
        if source_id not in reveal_ids:
            continue
        entry = state.package.knowledge_indexes.by_id.get(source_id)
        if entry is None:
            continue
        evidence.append(
            EvidenceRecord(
                source_id=source_id,
                source_kind="reveal",
                text=text,
                turn_index=turn_index,
                visit_entered_at=visit_entered_at,
                entity_ids=tuple(entry.entity_ids),
                reach_entity_ids=tuple(entry.reach_entity_ids),
            )
        )

    staged: dict[str, tuple[str, tuple[str, ...], tuple[str, ...]]] = {}
    for source_id, entry, text in _staged_cue_entries(state):
        current = staged.get(source_id)
        if current is None:
            staged[source_id] = (text, tuple(entry.entity_ids), tuple(entry.reach_entity_ids))
        else:
            old_text, entity_ids, reach_entity_ids = current
            staged[source_id] = (
                old_text,
                _ordered_union(entity_ids, entry.entity_ids),
                _ordered_union(reach_entity_ids, entry.reach_entity_ids),
            )
    for source_id, (text, entity_ids, reach_entity_ids) in staged.items():
        evidence.append(
            EvidenceRecord(
                source_id=source_id,
                source_kind="cue",
                text=text,
                turn_index=turn_index,
                visit_entered_at=visit_entered_at,
                entity_ids=entity_ids,
                reach_entity_ids=reach_entity_ids,
            )
        )
    return tuple(evidence)
