from __future__ import annotations

import re
from collections.abc import Collection, Iterator, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass

from storygame.story_package.loader import guarded_narration_terms, term_lookup_forms


@dataclass(frozen=True)
class ScreenplayForm:
    not_known_yet: tuple[str, ...]
    omit: frozenset[str] = frozenset()
    briefing_omit: frozenset[str] = frozenset()


SCREENPLAY_FORM: ContextVar[ScreenplayForm | None] = ContextVar("SCREENPLAY_FORM", default=None)


@contextmanager
def screenplay_form(
    not_known_yet: Sequence[str], omit: Collection[str] = (), briefing_omit: Collection[str] = ()
) -> Iterator[None]:
    valid = {"standing_facts", "already_shown", "not_known_yet"}
    omit_set = frozenset(omit)
    for item in omit_set:
        if item not in valid:
            raise ValueError(f"unknown screenplay list: {item!r}")
    briefing_lines = tuple(line for lines in BRIEFING_LINES.values() for line in lines)
    for item in briefing_omit:
        if item not in briefing_lines:
            raise ValueError(f"unknown briefing line: {item!r}")
    briefing_omit_set = frozenset(briefing_omit)
    token = SCREENPLAY_FORM.set(ScreenplayForm(tuple(not_known_yet), omit_set, briefing_omit_set))
    try:
        yield
    finally:
        SCREENPLAY_FORM.reset(token)


@dataclass(frozen=True)
class ShownCandidate:
    text: str
    claim_id: str | None


BRIEFING_LINES: dict[str, tuple[str, ...]] = {
    "standing_facts": ("STANDING FACTS are true in this scene now. Use them as background.",),
    "already_shown": (
        "ALREADY SHOWN is what the player has already read. Do not tell it again.",
        "Do not retell it in other words.",
    ),
    "not_known_yet": (
        "NOT KNOWN YET is what nobody here knows yet. Do not say it.",
        "Do not let any character guess it.",
        "If the player asks, the answer stays unclear.",
    ),
}


def _fold(text: str) -> str:
    return " ".join(text.casefold().split())


def contains_blocked(text: str, blocked: Collection[str]) -> str | None:
    folded = _fold(text)
    return next(
        (term for term in sorted(blocked) if re.search(rf"(?<!\w){re.escape(term)}(?!\w)", folded)),
        None,
    )


def blocked_terms_for_scene(package, scene_id: str) -> frozenset[str]:
    terms = set(guarded_narration_terms(package.knowledge_indexes))
    terms.update(
        term
        for item in package.knowledge.knowledge
        if scene_id in item.available_in_scenes
        for term in item.leak_terms or ()
    )
    return frozenset(_fold(term) for term in terms)


def blocked_terms_for_state(package, scene_id: str, known_ids: Collection[str]) -> frozenset[str]:
    """Return scene terms still blocked by the player's current knowledge.

    A term stops blocking once the player knows the knowledge that names it, as
    the story loader's own check allows; a term listed as a leak term never
    stops blocking, because it names what must not be said.
    """
    known = set(known_ids)
    licensed = {
        _fold(form)
        for item in package.knowledge.knowledge
        if item.id in known
        for alias in item.aliases
        for form in term_lookup_forms(alias)
    }
    licensed.update(
        _fold(form)
        for item in package.knowledge.knowledge
        if item.id in known
        for group in item.must_convey
        for phrasing in group
        if len(phrasing.split()) > 1
        for form in term_lookup_forms(phrasing)
    )
    explicit = {
        _fold(form)
        for item in package.knowledge.knowledge
        if item.leak_terms is not None
        for leak_term in item.leak_terms
        for form in term_lookup_forms(leak_term)
    }
    return blocked_terms_for_scene(package, scene_id) - (licensed - explicit)


def shown_beat_texts(
    candidates: Sequence[ShownCandidate],
    record_texts: Sequence[str],
    *,
    blocked: Collection[str],
    listed_claim_ids: Collection[str],
) -> list[str]:
    found: list[tuple[int, int, str]] = []
    for candidate in candidates:
        if candidate.claim_id is not None and candidate.claim_id not in listed_claim_ids:
            continue
        if contains_blocked(candidate.text, blocked) is not None:
            continue
        location = next(
            ((index, text.find(candidate.text)) for index, text in enumerate(record_texts) if candidate.text in text),
            None,
        )
        if location is not None:
            found.append((*location, candidate.text))
    found.sort(key=lambda item: (item[0], item[1]))
    texts = [item[2] for item in found]
    return [
        text
        for index, text in enumerate(texts)
        if text not in texts[:index] and not any(text != other and text in other for other in texts)
    ]
