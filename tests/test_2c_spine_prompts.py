from __future__ import annotations

import json
import re
from pathlib import Path

from storygame.runtime.candidate_matcher import _matches_all
from storygame.story_package.loader import load_story_package
from storygame.story_package.models import KnowledgeDefinition
from tests.story_words import sw

FRONTEND_ROOT = Path("frontend/e2e")
PACKAGE_ROOT = Path("data/stories/continuity-initiative")


def _scene_prompts() -> list[str]:
    source = (FRONTEND_ROOT / "canon-journey.js").read_text()
    match = re.search(r'"2C"\s*:\s*\[(?P<body>.*?)\]', source, re.DOTALL)
    assert match, 'Could not find the "2C" prompt array in canon-journey.js.'

    body = match.group("body")
    strings = list(re.finditer(r'"(?:\\.|[^"\\])*"', body))
    assert len(strings) == 3, f'Expected exactly three strings in "2C", found {len(strings)}.'
    remainder = re.sub(r'"(?:\\.|[^"\\])*"', "", body)
    remainder = re.sub(r"storyText\(", "", remainder).replace(")", "")
    assert not remainder.strip(" \t\r\n,"), 'The "2C" array contains non-string content.'
    return [sw(json.loads(string.group(0))) for string in strings]


def _knowledge() -> dict[str, KnowledgeDefinition]:
    package = load_story_package(PACKAGE_ROOT)
    return {item.id: item for item in package.knowledge.knowledge}


def _matches(knowledge: dict[str, KnowledgeDefinition], command: str) -> set[str]:
    return {
        item_id
        for item_id, item in knowledge.items()
        if item_id.startswith("k_sl_2c") and item.action_evidence and _matches_all(item.action_evidence, command)
    }


def test_2c_spine_prompts_match_their_authored_reveals() -> None:
    prompts = [
        "Tell Rebecca my answer to her offer.",
        "Head to the broadcast uplink and transmit the copied JANUS files.",
        "Reach the transfer carts and rescue the prisoners.",
    ]
    expected = [
        {"k_sl_2c_c_r1"},
        {"k_sl_2c_d_r3"},
        {"k_sl_2c_d_r4"},
    ]
    knowledge = _knowledge()

    assert [_matches(knowledge, prompt) for prompt in prompts] == expected
