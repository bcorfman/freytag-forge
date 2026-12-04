"""Resolve repeated continuity-story words from the live catalog in tests."""

from __future__ import annotations

import re
from collections.abc import Mapping
from functools import cache
from pathlib import Path
from typing import Any

import yaml

from storygame.story_source.variables import resolve_text

_ROOT = Path(__file__).resolve().parents[1]
_CATALOG = _ROOT / "data/stories/continuity-initiative/source/catalog.yaml"

# Frozen artifacts retain today's prose.  Keep this as the only translation
# table for those records; ordinary test strings should use story variables.
FROZEN_WORDS = {
    "Continuity Initiative": "$federal_program",
    "memory cards": "$key_evidence.plural",
    "memory card": "$key_evidence.noun",
    "build record": "$author_record.noun",
    "stolen radio": "$secret_channel.noun",
    "data case": "$evidence_backup.noun",
    "transit token": "$route_clue.noun",
    "number sequence": "$coded_clue.noun",
    "JANUS": "$secret_system",
    "janus": "$secret_system",
    "Kristin Schweitzer": "$player.full",
    "Dr. Michelle McGehee": "$friend.full",
    "Dr. McGehee": "Dr. $friend.last",
    "Brandon Corfman": "$theorist.full",
    "Charles Jenkins": "$antagonist.full",
    "Rebecca Jenkins": "$executive.full",
    "Walt Pruitt": "$neighbor.full",
    "Officer Reyes": "$officer.full",
    "Kristin": "$player.first",
    "kristin": "$player.first",
    "Michelle": "$friend.first",
    "Shelly": "$friend.nickname",
    "Brandon": "$theorist.first",
    "brandon": "$theorist.first",
    "corfman": "$theorist.last",
    "Charles": "$antagonist.first",
    "Rebecca": "$executive.first",
    "Walt": "$neighbor.first",
}


@cache
def _catalog() -> Mapping[str, Any]:
    with _CATALOG.open(encoding="utf-8") as stream:
        document = yaml.safe_load(stream)
    if not isinstance(document, Mapping):
        raise TypeError(f"catalog must be a mapping: {_CATALOG}")
    return document


def _translate_frozen(value: str) -> str:
    for literal, variable in sorted(FROZEN_WORDS.items(), key=lambda item: -len(item[0])):
        value = re.sub(rf"(?<!\w){re.escape(literal)}(?!\w)", variable, value, flags=re.IGNORECASE)
    return value


@cache
def sw(text: str) -> str:
    """Resolve catalog variables in one test string."""

    return resolve_text(text, _catalog())


def sw_data(obj: Any) -> Any:
    """Resolve variables throughout loaded test data."""

    if isinstance(obj, str):
        return sw(obj)
    if isinstance(obj, Mapping):
        return {key: sw_data(value) for key, value in obj.items()}
    if isinstance(obj, list):
        return [sw_data(value) for value in obj]
    if isinstance(obj, tuple):
        return tuple(sw_data(value) for value in obj)
    return obj


def sw_frozen(text: str) -> str:
    """Translate a frozen record's prose to current catalog-backed words."""

    return sw(_translate_frozen(text))


def sw_frozen_data(obj: Any) -> Any:
    """Translate frozen story words, then resolve variables in loaded data."""

    if isinstance(obj, str):
        return sw_frozen(obj)
    if isinstance(obj, Mapping):
        return {key: sw_frozen_data(value) for key, value in obj.items()}
    if isinstance(obj, list):
        return [sw_frozen_data(value) for value in obj]
    if isinstance(obj, tuple):
        return tuple(sw_frozen_data(value) for value in obj)
    return obj
