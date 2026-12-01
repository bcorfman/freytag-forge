"""Find guarded-word mentions licensed by a draft's own new object."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping

_WORD = re.compile(r"[\w]+(?:['’][\w]+)?", re.UNICODE)
_WHOLE_WORD = r"(?<!\w){form}(?!\w)"
_ARTICLES = {"a", "an", "the"}
_POSSESSIVE_PRONOUNS = {"my", "your", "his", "her", "its", "our", "their", "whose"}
_ALLOWED_KINDS = {"thing", "container", "supporter"}


def _words(value: str) -> tuple[str, ...]:
    return tuple(match.group(0).casefold() for match in _WORD.finditer(value))


def _contains_word(words: tuple[str, ...], word: str) -> bool:
    wanted = _words(word)
    return bool(wanted) and any(words[index : index + len(wanted)] == wanted for index in range(len(words)))


def _field(addition: object, name: str) -> object:
    if isinstance(addition, Mapping):
        return addition.get(name)
    return getattr(addition, name, None)


def _reserved_words(indexes: object, guarded_word: str) -> set[str]:
    reserved = _ARTICLES | _POSSESSIVE_PRONOUNS
    sources = (
        getattr(indexes, "entity_alias_to_entities", {}).keys(),
        getattr(indexes, "leak_term_to_knowledge", {}).keys(),
        getattr(indexes, "protected_terms", ()),
    )
    for source in sources:
        for term in source:
            term_words = _words(term)
            if _contains_word(term_words, guarded_word):
                reserved.update(term_words)
    return reserved


def allowed_guarded_word_mentions(command: str, additions: Iterable[object], indexes: object) -> tuple[str, ...]:
    """Return whole-word phrases allowed for a draft's own new object prose.

    The returned phrases are deliberately independent of any particular story;
    only the compiled knowledge indexes and reply additions supply vocabulary.
    """

    command_words = _words(command)
    locked_words = tuple(getattr(indexes, "disclosure_guards", {}).keys())
    phrases: set[str] = set()
    for guarded_word in locked_words:
        guarded_words = _words(guarded_word)
        if not guarded_words or not _contains_word(command_words, guarded_word):
            continue
        reserved = _reserved_words(indexes, guarded_word)
        for addition in additions:
            kind = _field(addition, "kind")
            name = _field(addition, "name")
            if kind not in _ALLOWED_KINDS or not isinstance(name, str):
                continue
            if any("'" in word or "’" in word or word.casefold() in _POSSESSIVE_PRONOUNS for word in name.split()):
                continue
            name_words = _words(name)
            if not _contains_word(name_words, guarded_word):
                continue
            if len(guarded_words) != 1:
                continue
            word = guarded_words[0]
            useful = [item for item in name_words if item not in reserved and item != word]
            if not useful:
                continue
            last = name_words[-1]
            for mask in range(1, 1 << len(name_words)):
                selected = tuple(item for index, item in enumerate(name_words) if mask & (1 << index))
                if word not in selected or last not in selected:
                    continue
                if not any(item not in reserved and item != word for item in selected):
                    continue
                phrases.add(" ".join(selected))
    return tuple(sorted(phrases, key=lambda phrase: (-len(_words(phrase)), phrase)))


def remove_allowed_mentions(text: str, phrases: Iterable[str]) -> str:
    """Remove only complete allowed phrases from normalized prose."""

    result = text
    for phrase in sorted(phrases, key=lambda item: (-len(_words(item)), item)):
        result = re.sub(_WHOLE_WORD.format(form=re.escape(phrase)), " ", result)
    return " ".join(result.split())
