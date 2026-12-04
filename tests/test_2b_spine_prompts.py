from __future__ import annotations

import json
import re
from pathlib import Path

from storygame.runtime.candidate_matcher import _matches_all
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

FRONTEND_ROOT = Path("frontend/e2e")
PACKAGE_ROOT = Path("data/stories/continuity-initiative")


def _scene_prompts() -> list[str]:
    source = (FRONTEND_ROOT / "canon-journey.js").read_text()
    match = re.search(r'"2B"\s*:\s*\[(?P<body>.*?)\]', source, re.DOTALL)
    assert match, 'Could not find the "2B" prompt array in canon-journey.js.'

    body = match.group("body")
    strings = list(re.finditer(r'"(?:\\.|[^"\\])*"', body))
    assert len(strings) == 5, f'Expected exactly five strings in "2B", found {len(strings)}.'
    remainder = re.sub(r'"(?:\\.|[^"\\])*"', "", body)
    remainder = re.sub(r"storyText\(", "", remainder).replace(")", "")
    assert not remainder.strip(" \t\r\n,"), 'The "2B" array contains non-string content.'
    return [json.loads(string.group(0)) for string in strings]


def _knowledge() -> dict[str, object]:
    package = load_story_package(PACKAGE_ROOT)
    return {item.id: item for item in package.knowledge.knowledge}


def _matches(knowledge: dict[str, object], command: str, established: set[str]) -> set[str]:
    return {
        item_id
        for item_id, item in knowledge.items()
        if item_id.startswith("k_sl_2b")
        and item.action_evidence
        and all(requirement.fact_id in established for requirement in item.requires)
        and _matches_all(item.action_evidence, command)
    }


def test_2b_spine_prompts_match_their_authored_reveals_in_order() -> None:
    prompts = [
        "Pull my own file at the archive terminals.",
        sw("Tell $theorist.first to erase $theorist.first's name from the $author_record.noun."),
        sw("Type one reply to $friend.first on the medical terminal."),
        sw("Read the archive situation and wait for $friend.first's route."),
        "Study the medical terminal's maintenance line again.",
    ]
    expected = [
        {"k_sl_2b_a_r1"},
        {"k_sl_2b_b_r5"},
        {"k_sl_2b_c_r3"},
        set(),
        set(),
    ]
    knowledge = _knowledge()

    established: set[str] = {"audit_window_missed"}
    matched = []
    for prompt in prompts:
        item_ids = _matches(knowledge, prompt, established)
        matched.append(item_ids)
        established |= {fact.fact_id for item_id in item_ids for fact in knowledge[item_id].establishes}

    assert matched == expected

    established = {"audit_window_missed"}
    for prompt_number, item_ids in enumerate(matched, start=1):
        required = {requirement.fact_id for item_id in item_ids for requirement in knowledge[item_id].requires}
        assert required <= established, (
            f"2B prompt {prompt_number} requires facts not established earlier: {sorted(required - established)}"
        )
        established |= {fact.fact_id for item_id in item_ids for fact in knowledge[item_id].establishes}
