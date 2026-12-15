from __future__ import annotations

import re
from collections.abc import Collection, Iterator, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass

from storygame.story_package.loader import guarded_narration_terms


@dataclass(frozen=True)
class ScreenplayForm:
    not_known_yet: tuple[str, ...]
    omit: frozenset[str] = frozenset()


SCREENPLAY_FORM: ContextVar[ScreenplayForm | None] = ContextVar("SCREENPLAY_FORM", default=None)


@contextmanager
def screenplay_form(not_known_yet: Sequence[str], omit: Collection[str] = ()) -> Iterator[None]:
    valid = {"standing_facts", "already_shown", "not_known_yet"}
    omit_set = frozenset(omit)
    for item in omit_set:
        if item not in valid:
            raise ValueError(f"unknown screenplay list: {item!r}")
    token = SCREENPLAY_FORM.set(ScreenplayForm(tuple(not_known_yet), omit_set))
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
