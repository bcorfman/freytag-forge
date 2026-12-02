from __future__ import annotations

import json

from storygame.runtime.draft_reply import ReplyRefused, parse_draft_reply
from storygame.runtime.draft_review import review_payload


def review_payload_from_saved(draft_user: dict, raw_reply: str, *, delivery_text: str = "") -> dict:
    try:
        raw = json.loads(raw_reply)
        if not isinstance(raw, dict):
            raise ValueError("draft reply must be a JSON object")
        opportunities = draft_user.get("opportunities", [])
        reply = parse_draft_reply(
            raw_reply,
            opportunity_handles=[item["handle"] for item in opportunities],
            detour_offered="detour" in draft_user.get("reply_format", {}),
        )
        discovery = None
        if reply.discovery is not None:
            discovery = next(item["earn_when"] for item in opportunities if item["handle"] == reply.discovery)
        return review_payload(
            command=draft_user["command"],
            draft=reply.prose,
            delivery=delivery_text,
            changes=raw["changes"],
            discovery=discovery,
            facts=[{"handle": f"f{i}", "text": text} for i, text in enumerate(draft_user.get("known", []), 1)],
            scene=draft_user["scene"],
            additions=raw["additions"] if reply.additions else None,
            commitments=raw["commitments"] if reply.commitments else None,
        )
    except (ReplyRefused, KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
        raise ValueError("unparseable or refused draft reply") from error


def review_system_user(payload: dict) -> tuple[str, str]:
    system = "\n".join(payload["instructions"])
    user_payload = {key: value for key, value in payload.items() if key != "instructions"}
    return system, json.dumps(user_payload, ensure_ascii=False, sort_keys=True)
