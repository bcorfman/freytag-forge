"""Validated, libyaml-backed YAML loading for story data."""

from __future__ import annotations

from io import StringIO
from typing import Any

import yaml

if not getattr(yaml, "__with_libyaml__", False) or not hasattr(yaml, "CSafeLoader"):
    raise ImportError("storygame.fast_yaml requires PyYAML with libyaml")


class StoryYamlError(yaml.MarkedYAMLError):
    """YAML text violates a story-source parser safety rule."""


def _line_at(text: str, index: int) -> int:
    return text.count("\n", 0, index)


def _header_is_terminated(text: str, index: int) -> bool:
    index += 1
    while index < len(text) and text[index] in "+-0123456789":
        index += 1
    return index == len(text) or text[index] in " \n\r"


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
            line_start = 0
            line_breaks = "\n\r\x85\u2028\u2029\ufeff"
            while line_start < len(text):
                if text.startswith("---", line_start) or text.startswith("...", line_start):
                    has_event_candidate = True
                    break
                next_break = min(
                    (position for char in line_breaks if (position := text.find(char, line_start)) >= 0),
                    default=-1,
                )
                if next_break < 0:
                    break
                line_start = next_break + 1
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
        if not has_event_candidate and not ("&" in text and ("|" in text or ">" in text)):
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
                and not _header_is_terminated(text, event.start_mark.index)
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
