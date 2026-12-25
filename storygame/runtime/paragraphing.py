"""Deterministic presentation-only paragraphing for narrator prose."""

from __future__ import annotations

import math
import re

LONG_BLOCK_CHARS = 420
TARGET_PARAGRAPH_CHARS = 300

_ABBREVIATIONS = frozenset({"mr", "mrs", "ms", "dr", "st", "jr", "sr", "vs", "etc"})
_CLOSING_MARKS = frozenset({'"', "”", ")"})
_TERMINAL_MARKS = frozenset(".!?")


def split_long_narration(text: str) -> str:
    """Split long narration blocks at safe sentence boundaries.

    Existing blank-line separators are retained byte-for-byte.  Within a block,
    the only inserted characters are paragraph breaks replacing sentence
    whitespace.
    """

    parts = re.split(r"((?:\r?\n[ \t]*){2,})", text)
    if len(parts) == 1:
        return _split_block(text)
    return "".join(part if index % 2 else _split_block(part) for index, part in enumerate(parts))


def _split_block(block: str) -> str:
    if len(block) <= LONG_BLOCK_CHARS:
        return block

    boundaries = _sentence_boundaries(block)
    if len(boundaries) + 1 < 4:
        return block

    sentences, separators = _sentences_and_separators(block, boundaries)
    ranges: list[tuple[int, int]] = []
    start = 0
    while start < len(sentences):
        dialogue = sentences[start].lstrip().startswith(('"', "“"))
        end = start + 1
        while end < len(sentences) and sentences[end].lstrip().startswith(('"', "“")) == dialogue:
            end += 1
        if dialogue:
            ranges.append((start, end))
        else:
            ranges.extend(_narration_ranges(sentences, separators, start, end))
        start = end

    breaks = {end - 1 for start, end in ranges[:-1]}
    output: list[str] = []
    for index, sentence in enumerate(sentences):
        output.append(sentence)
        if index < len(separators):
            output.append("\n\n" if index in breaks else separators[index])
    return "".join(output)


def _sentence_boundaries(text: str) -> list[tuple[int, int]]:
    boundaries: list[tuple[int, int]] = []
    straight_open = False
    curly_open = False
    index = 0
    while index < len(text):
        char = text[index]
        if char == '"':
            if straight_open:
                straight_open = False
                if index and text[index - 1] in _TERMINAL_MARKS:
                    boundary = _boundary_after(text, index - 1)
                    if boundary is not None:
                        boundaries.append(boundary)
            else:
                straight_open = True
        elif char == "“":
            curly_open = True
        elif char == "”":
            if curly_open:
                curly_open = False
                if index and text[index - 1] in _TERMINAL_MARKS:
                    boundary = _boundary_after(text, index - 1)
                    if boundary is not None:
                        boundaries.append(boundary)
        elif char in _TERMINAL_MARKS and not straight_open and not curly_open:
            boundary = _boundary_after(text, index)
            if boundary is not None:
                boundaries.append(boundary)
        index += 1
    return boundaries


def _boundary_after(text: str, punctuation_index: int) -> tuple[int, int] | None:
    if text[punctuation_index] == "." and _is_abbreviation(text, punctuation_index):
        return None
    end = punctuation_index + 1
    while end < len(text) and text[end] in _CLOSING_MARKS:
        end += 1
    if end == len(text) or not text[end].isspace():
        return None
    separator_end = end
    while separator_end < len(text) and text[separator_end].isspace():
        separator_end += 1
    return end, separator_end


def _is_abbreviation(text: str, punctuation_index: int) -> bool:
    match = re.search(r"([A-Za-z]+)$", text[:punctuation_index])
    if match is None:
        return False
    word = match.group(1)
    if word.casefold() in _ABBREVIATIONS:
        return True
    if len(word) == 1 and word.isupper():
        following = text[punctuation_index + 1 :]
        next_word = re.match(r"\s+([A-Za-z])", following)
        return next_word is not None and next_word.group(1).isupper()
    return False


def _sentences_and_separators(text: str, boundaries: list[tuple[int, int]]) -> tuple[list[str], list[str]]:
    sentences: list[str] = []
    separators: list[str] = []
    start = 0
    for separator_start, separator_end in boundaries:
        sentences.append(text[start:separator_start])
        separators.append(text[separator_start:separator_end])
        start = separator_end
    sentences.append(text[start:])
    return sentences, separators


def _narration_ranges(sentences: list[str], separators: list[str], start: int, end: int) -> list[tuple[int, int]]:
    run_length = sum(len(sentences[index]) for index in range(start, end))
    run_length += sum(len(separators[index]) for index in range(start, end - 1))
    if run_length <= LONG_BLOCK_CHARS:
        return [(start, end)]

    paragraph_count = math.ceil(run_length / TARGET_PARAGRAPH_CHARS)
    target_length = run_length / paragraph_count
    ranges: list[tuple[int, int]] = []
    chunk_start = start
    chunk_length = 0
    for index in range(start, end):
        chunk_length += len(sentences[index])
        if index > chunk_start:
            chunk_length += len(separators[index - 1])
        if index < end - 1 and len(ranges) < paragraph_count - 1 and chunk_length >= target_length:
            ranges.append((chunk_start, index + 1))
            chunk_start = index + 1
            chunk_length = 0
    ranges.append((chunk_start, end))
    return ranges
