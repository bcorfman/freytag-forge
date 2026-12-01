"""Small, story-agnostic review requests for draft turns."""

from __future__ import annotations

from collections.abc import Mapping

from storygame.runtime.draft_reply import DraftReply

REVIEW_ALWAYS = (
    "Check whether the draft answers the player's command.",
    "Check whether the listed changes match the draft.",
    "Say when the evidence is uncertain.",
    "Return only the requested review object.",
)
REVIEW_CONDITIONAL = (
    ("discovery", "Check whether a requested discovery fulfills its condition."),
    ("facts", "Check whether the draft changes an established fact without recording it."),
    ("facts", "Say whether the command or the draft causes each conflict."),
    ("facts", "Point to the conflicting statements for each problem you find."),
    ("additions", "Check whether a new detail contradicts the supplied setting."),
    ("additions", "Allow new details that fit what is established."),
    ("additions", "Do not object to a new detail only because it is new."),
)


def review_reasons(reply: DraftReply) -> list[str]:
    reasons = []
    if reply.discovery is not None:
        reasons.append("discovery")
    if any(item.kind in {"character", "group"} for item in reply.additions):
        reasons.append("new_person")
    if any(item.kind == "area" for item in reply.additions):
        reasons.append("new_place")
    return reasons


def review_instruction_lines(flags: Mapping[str, bool]) -> list[str]:
    return [
        *REVIEW_ALWAYS[:2],
        *(line for trigger, line in REVIEW_CONDITIONAL if flags.get(trigger, False)),
        *REVIEW_ALWAYS[2:],
    ]


def review_payload(
    *,
    command: str,
    draft: str,
    delivery: str,
    changes: list[dict],
    discovery: str | None,
    facts: list[dict],
    scene: dict,
    additions: list[dict] | None = None,
) -> dict:
    payload = {
        "instructions": review_instruction_lines(
            {"discovery": discovery is not None, "facts": bool(facts), "additions": bool(additions)}
        ),
        "reply_format": {
            "fields": ["answers_command", "changes_match", "discovery_met", "conflicts"],
            "answers_command": "yes or no",
            "changes_match": "yes or no",
            "discovery_met": "yes, no or uncertain" if discovery is not None else "null",
            "conflicts": (
                "a list with caused_by command or draft, draft_words, a fact handle, and uncertain true or false"
            ),
        },
        "command": command,
        "draft": f"{draft} {delivery}".strip(),
        "changes": changes,
        "facts": facts,
        "scene": scene,
    }
    if discovery is not None:
        payload["discovery"] = {"condition": discovery}
    if additions:
        payload["additions"] = additions
    return payload
