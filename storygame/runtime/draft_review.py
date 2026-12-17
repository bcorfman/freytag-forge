"""Small, story-agnostic review requests for draft turns."""

from __future__ import annotations

from collections.abc import Mapping

REVIEW_ALWAYS = (
    "Decide only whether the claimed discovery was earned by the command and reply.",
    "Return discovery_met as yes, no, or uncertain.",
    "Return only the requested review object.",
)


def review_instruction_lines(flags: Mapping[str, bool]) -> list[str]:
    del flags
    return list(REVIEW_ALWAYS)


def review_payload(
    *,
    command: str,
    draft: str,
    discovery: str,
    scene: dict,
) -> dict:
    payload = {
        "instructions": review_instruction_lines({}),
        "reply_format": {
            "fields": ["discovery_met"],
            "discovery_met": "yes, no or uncertain",
        },
        "command": command,
        "reply": draft,
        "condition": discovery,
        "scene": scene,
    }
    return payload
