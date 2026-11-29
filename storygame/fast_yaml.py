"""Validated, libyaml-backed YAML loading for story data."""

from __future__ import annotations

import re
from io import StringIO
from typing import Any

import yaml

if not getattr(yaml, "__with_libyaml__", False) or not hasattr(yaml, "CSafeLoader"):
    raise ImportError("storygame.fast_yaml requires PyYAML with libyaml")


class StoryYamlError(yaml.MarkedYAMLError):
    """YAML text violates a story-source parser safety rule."""


_DOCUMENT_MARKER = re.compile(r"(?:\A|[\n\r\x85\u2028\u2029\ufeff])(?:---|\.\.\.)")


def _line_at(text: str, index: int) -> int:
    return text.count("\n", 0, index)


def _header_is_terminated(text: str, index: int) -> bool:
    index += 1
    while index < len(text) and text[index] in "+-0123456789":
        index += 1
    return index == len(text) or text[index] in " \n\r"


def _block_scalar_indicator(text: str, index: int) -> int:
    """Find an anchored scalar's indicator after its anchor and comments."""

    index += 1
    while index < len(text) and text[index] not in " \n\r\x85\u2028\u2029#":
        index += 1
    while index < len(text):
        while index < len(text) and text[index] in " \n\r\x85\u2028\u2029":
            index += 1
        if index >= len(text) or text[index] != "#":
            return index
        while index < len(text) and text[index] not in "\n\r\x85\u2028\u2029":
            index += 1
    return index


def find_problem(text: str) -> tuple[int, str] | None:
    """Return the first forbidden YAML construct and its zero-based line."""

    tab_index = text.find("\t")
    bom_index = text.find("\ufeff")
    character_problems = []
    if tab_index >= 0:
        character_problems.append((tab_index, "tab characters are not allowed"))
    if bom_index >= 0:
        character_problems.append((bom_index, "byte-order marks are not allowed"))
    first_character_problem = min(character_problems, default=None)

    if first_character_problem is None:
        has_event_candidate = "!" in text
        if not has_event_candidate:
            has_event_candidate = _DOCUMENT_MARKER.search(text) is not None
        if not has_event_candidate:
            for indicator in "|>":
                index = text.find(indicator)
                while index >= 0:
                    header_end = index + 1
                    while header_end < len(text) and text[header_end] in "+-0123456789":
                        header_end += 1
                    if header_end < len(text) and text[header_end] not in " \n\r":
                        has_event_candidate = True
                        break
                    index = text.find(indicator, index + 1)
                if has_event_candidate:
                    break
        if not has_event_candidate:
            return None

    try:
        events = yaml.parse(text, Loader=yaml.CSafeLoader)
        event_problems: list[tuple[int, str]] = []
        for event in events:
            if getattr(event, "tag", None) is not None:
                event_problems.append((event.start_mark.index, "explicit YAML tags are not allowed"))
            if isinstance(event, (yaml.events.DocumentStartEvent, yaml.events.DocumentEndEvent)) and event.explicit:
                event_problems.append((event.start_mark.index, "explicit document markers are not allowed"))
            if (
                isinstance(event, yaml.events.ScalarEvent)
                and event.style in {"|", ">"}
                and not _header_is_terminated(
                    text,
                    _block_scalar_indicator(text, event.start_mark.index)
                    if event.anchor is not None
                    else event.start_mark.index,
                )
            ):
                event_problems.append((event.start_mark.index, "block scalar header must be followed by whitespace"))
    except yaml.YAMLError:
        return None

    first_event_problem = min(event_problems, default=None)
    first_problem = min(
        (problem for problem in (first_character_problem, first_event_problem) if problem is not None),
        default=None,
    )
    if first_problem is None:
        return None
    index, reason = first_problem
    return _line_at(text, index), reason


def check(text: str, name: str = "<string>") -> None:
    """Reject story YAML text before passing it to libyaml."""

    problem = find_problem(text)
    if problem is None:
        return
    line, reason = problem
    raise StoryYamlError(
        problem=reason,
        problem_mark=yaml.Mark(name, 0, line, 0, None, None),
    )


def load(text: str, name: str = "<string>") -> Any:
    """Validate and load one YAML document with libyaml."""

    check(text, name)
    stream = StringIO(text)
    stream.name = name
    return yaml.load(stream, Loader=yaml.CSafeLoader)
