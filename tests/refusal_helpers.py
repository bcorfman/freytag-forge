"""Shared check for the engine's last-resort refusal lines."""

from __future__ import annotations

import re

from storygame.runtime.draft_refusal import REFUSAL_LINES
from tests.story_words import sw


def is_engine_refusal(text: str, name: str = sw("$player.first")) -> bool:
    """Return True when ``text`` is exactly one of the engine's verb-class refusal lines."""
    for lines in REFUSAL_LINES.values():
        for template in (*lines.with_thing, lines.without_thing):
            pattern = re.escape(template).replace(r"\{name\}", re.escape(name))
            pattern = pattern.replace(r"\{thing\}", ".+").replace(r"\{Thing\}", ".+")
            if re.fullmatch(pattern, text):
                return True
    return False
