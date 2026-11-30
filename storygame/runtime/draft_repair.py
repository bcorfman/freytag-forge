"""Bounded repair helpers for draft-turn replies."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy

MAX_LINE_CALLS = 4
REPAIR_LINES = (
    "Return the whole reply again, with the listed problems fixed.",
    "Keep every part that is not listed as a problem.",
)

_REASONS = {
    "bad_json": "The reply was not valid JSON.",
    "not_object": "The reply must be one JSON object.",
    "duplicate_key": "A key appears twice.",
    "unknown_field": "This field is not part of the reply format.",
    "missing_field": "This required field is missing.",
    "bad_type": "This field has the wrong type.",
    "bad_value": "This field has a value that is not allowed.",
    "too_long": "This value is too long.",
    "too_many": "This list has too many entries.",
    "duplicate_ref": "A reference is used twice.",
    "unknown_handle": "That handle is not in the list.",
    "clarify_invalid": "List two or more different things with different names, or leave clarify empty.",
    "name_not_available": "That name is not available.",
    "actor_invalid": "Only a person or a group can make a change.",
    "holder_invalid": "A group cannot hold a thing.",
    "way_shut": "That way is shut.",
    "place_unreachable": "That place cannot be reached from here now.",
    "seat_taken": "That seat or side is not free.",
    "out_of_reach": "That is out of reach.",
    "container_closed": "It is inside something closed.",
    "change_refused": "That change is not possible.",
    "undeclared_state": "Use only a value listed in can_be for that thing.",
    "move_refused": "That move is not possible.",
    "additions_not_built": "Leave additions as an empty list.",
    "commitments_not_built": "Leave commitments as an empty list.",
    "discovery_not_eligible": "That discovery cannot be earned after these changes.",
    "discovery_denied": "The listed discovery was not earned.",
    "discovery_denied_before": "The listed discovery was not earned.",
    "review_not_answered": "The draft does not answer the player's command.",
    "review_changes_mismatch": "The listed changes do not match the draft.",
    "review_conflict": "The draft goes against an established fact.",
    "review_unusable": "The review reply was not usable.",
    "narration_safety": "The prose says something it may not say here.",
}


def reason_for(step: int, code: str) -> str:
    if step == 10:
        return "The prose says something it may not say here."
    try:
        return _REASONS[code]
    except KeyError:
        raise KeyError(code) from None


def repair_payload(
    first_payload: Mapping,
    *,
    previous_reply: str,
    refusals: Sequence[Mapping],
    near_miss: Sequence[str] = (),
) -> dict:
    payload = deepcopy(dict(first_payload))
    payload["instructions"] = [*payload["instructions"], *REPAIR_LINES, *near_miss]
    problems = []
    for refusal in refusals:
        code = refusal["code"]
        if code == "review_conflict":
            continue
        for field in refusal.get("fields", ("",)) or ("",):
            row = {"field": field, "problem": reason_for(refusal["step"], code)}
            problems.append(row)
    payload["repair"] = {"previous_reply": previous_reply, "problems": problems}
    return payload
