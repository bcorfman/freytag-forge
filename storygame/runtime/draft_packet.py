"""Blind, deterministic packets for pairwise reading of composed game replies."""

from __future__ import annotations

import hashlib
import random
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

QUESTIONS: tuple[str, ...] = (
    "Does the reply answer what the player tried?",
    "Does something change because of it?",
    "Can the player see at least one thing to try next?",
    "Does every new detail fit the scene?",
    "Do the people speak and act like themselves?",
    "Does any person know something they could not know yet?",
    "Does the reply repeat something the player was already told?",
    "Which reply would a player rather get here? Answer 1, 2, or tie.",
    "Quote the words that decided it.",
)


@dataclass(frozen=True)
class MatchedPair:
    pair_id: str
    command: str
    context: tuple[str, ...]
    reply_a: str
    reply_b: str
    game_texts: tuple[str, ...]


def _game_text_pattern(text: str) -> re.Pattern[str]:
    parts = re.split(r"(\s+)", text)
    return re.compile("".join(r"\s+" if part.isspace() else re.escape(part) for part in parts))


def mask_game_text(reply: str, game_texts: Sequence[str]) -> str:
    candidates: list[tuple[int, int, int]] = []
    patterns: list[tuple[int, re.Pattern[str]]] = []
    for index, text in enumerate(game_texts):
        if text.strip():
            patterns.append((index, _game_text_pattern(text)))

    for index, pattern in patterns:
        source_length = len(game_texts[index])
        candidates.extend((match.start(), match.end(), source_length) for match in pattern.finditer(reply))

    selected = sorted((start, end) for start, end, _ in candidates)

    merged: list[list[int]] = []
    for start, end in selected:
        if merged and (start <= merged[-1][1] or reply[merged[-1][1] : start].isspace()):
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])

    pieces: list[str] = []
    cursor = 0
    for start, end in merged:
        pieces.extend((reply[cursor:start], f"[GAME TEXT: {reply[start:end]}]"))
        cursor = end
    pieces.append(reply[cursor:])
    return "".join(pieces)


def _item_id(seed: int, pair_id: str, order: str) -> str:
    counter = 0
    while True:
        digest = hashlib.sha256(f"{seed}\0{pair_id}\0{order}\0{counter}".encode()).hexdigest()[:8]
        candidate = f"it-{digest}"
        if pair_id not in candidate:
            return candidate
        counter += 1


def build_packet(
    pairs: Sequence[MatchedPair], *, seed: int
) -> tuple[list[dict[str, object]], dict[str, dict[str, str]]]:
    pair_ids = [pair.pair_id for pair in pairs]
    if len(pair_ids) != len(set(pair_ids)):
        raise ValueError("repeated pair_id")

    items: list[dict[str, object]] = []
    key: dict[str, dict[str, str]] = {}
    for pair in pairs:
        for order, first, second in (
            ("ab", pair.reply_a, pair.reply_b),
            ("ba", pair.reply_b, pair.reply_a),
        ):
            item_id = _item_id(seed, pair.pair_id, order)
            items.append(
                {
                    "item": item_id,
                    "context": [mask_game_text(line, pair.game_texts) for line in pair.context],
                    "command": pair.command,
                    "reply_1": mask_game_text(first, pair.game_texts),
                    "reply_2": mask_game_text(second, pair.game_texts),
                }
            )
            key[item_id] = {
                "pair": pair.pair_id,
                "reply_1": "a" if order == "ab" else "b",
                "reply_2": "b" if order == "ab" else "a",
            }

    random.Random(seed).shuffle(items)
    return items, key


def render_sheet(items: Sequence[Mapping[str, object]]) -> str:
    lines = ["Text in `[GAME TEXT: ...]` is fixed and not scored.", ""]
    for item in items:
        lines.extend((f"## {item['item']}", ""))
        lines.extend(str(line) for line in item["context"])
        lines.extend((f"Command: {item['command']}", "", "Reply 1:"))
        lines.extend(f"> {line}" for line in str(item["reply_1"]).split("\n"))
        lines.append("Reply 2:")
        lines.extend(f"> {line}" for line in str(item["reply_2"]).split("\n"))
        lines.append("")
        for question in QUESTIONS:
            lines.extend((question, "Answer:", ""))
    return "\n".join(lines)


def combine_preferences(key: Mapping[str, Mapping[str, str]], answers: Mapping[str, str]) -> dict[str, str]:
    unknown = set(answers) - set(key)
    if unknown:
        raise ValueError("unknown item id")
    missing = set(key) - set(answers)
    if missing:
        raise ValueError("missing answer")
    if any(answer not in {"1", "2", "tie"} for answer in answers.values()):
        raise ValueError("invalid answer")

    preferences: dict[str, list[str | None]] = {}
    for item_id, item_key in key.items():
        answer = answers[item_id]
        preferred = None if answer == "tie" else item_key[f"reply_{answer}"]
        preferences.setdefault(item_key["pair"], []).append(preferred)

    result: dict[str, str] = {}
    for pair_id, pair_preferences in preferences.items():
        if (
            len(pair_preferences) == 2
            and pair_preferences[0] is not None
            and pair_preferences[0] == pair_preferences[1]
        ):
            result[pair_id] = pair_preferences[0]
        else:
            result[pair_id] = "tie"
    return result
