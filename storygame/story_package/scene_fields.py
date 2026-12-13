"""Shared declarations for scene fields keyed by character IDs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class SourceMessages:
    """Exact layer-one messages for one per-character scene field."""

    key_not_string: str
    value_wrong_type: str
    empty_value: str
    multiline_value: str | None = None
    line_wrong_type: str | None = None


@dataclass(frozen=True)
class PerCharacterField:
    """Describe one scene field whose keys are character IDs."""

    name: str
    value_kind: str
    extra_keys: tuple[str, ...]
    source_messages: SourceMessages
    loader_noun: str
    protagonist_message: str


PER_CHARACTER_FIELDS = (
    PerCharacterField(
        name="wants",
        value_kind="text",
        extra_keys=(),
        source_messages=SourceMessages(
            key_not_string="want character IDs must be strings",
            value_wrong_type="want text must be a string",
            empty_value="want text must not be empty or whitespace-only",
            multiline_value="want text must be a single line",
        ),
        loader_noun="wants",
        protagonist_message="protagonist cannot have a wants entry",
    ),
    PerCharacterField(
        name="pressure_moments",
        value_kind="lines",
        extra_keys=("clock",),
        source_messages=SourceMessages(
            key_not_string="pressure moment keys must be strings",
            value_wrong_type="pressure moment values must be lists",
            empty_value="pressure moment lines must not be empty",
            line_wrong_type="pressure moment lines must be strings",
        ),
        loader_noun="pressure_moments",
        protagonist_message="protagonist cannot have pressure_moments",
    ),
)


def field_names() -> tuple[str, ...]:
    """Return registered field names in contract order."""

    return tuple(spec.name for spec in PER_CHARACTER_FIELDS)


def to_metadata_value(spec: PerCharacterField, raw: Any) -> dict[str, Any]:
    """Convert a source mapping into the typed metadata representation."""

    if spec.value_kind == "text":
        return dict(raw)
    return {key: tuple(lines) for key, lines in raw.items()}


def to_document_value(spec: PerCharacterField, value: Any) -> dict[str, Any]:
    """Convert a typed metadata mapping into the source document representation."""

    if spec.value_kind == "text":
        return dict(value)
    return {key: list(lines) for key, lines in value.items()}
