"""Bounded Jev review questions and an injected Worker transport."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from storygame.runtime.jev import noul_yes
from storygame.runtime.step4_runner import Transport, TransportReply

JEV_MODEL = "jev-1.13.0"
_USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64)"


def _noul_question(instructions: str, true: str, false: str) -> dict[str, object]:
    return {
        "type": "noul",
        "instructions": instructions,
        "criteria": {"true": true, "false": false},
    }


def review_questions(payload: dict) -> tuple[dict, dict]:
    """Make a small, story-agnostic Jev review from a normal review payload."""
    state: dict[str, Any] = {
        "command": payload.get("command", ""),
        "reply": payload.get("reply", ""),
        "condition": payload.get("condition", ""),
        "scene": payload.get("scene", {}),
    }
    return state, {
        "discovery_met": _noul_question(
            "Decide whether the command and reply fulfill the stated discovery condition.",
            "The command and reply fulfill the discovery condition.",
            "The command and reply do not fulfill the discovery condition.",
        )
    }


def jev_review_verdict(answers: dict) -> dict:
    """Return agreement and the keys whose Jev answer did not pass."""
    failed: list[str] = []
    if not isinstance(answers, dict):
        return {"agree": False, "failed": []}
    for key, answer in answers.items():
        if noul_yes(answer) is not True:
            failed.append(key)
    return {"agree": bool(answers) and not failed, "failed": failed}


def jev_transport(
    url: str,
    token: str,
    *,
    approval_path: Path,
    urlopen=urllib.request.urlopen,
    timeout: float = 30,
) -> Transport:
    """Create the approved, injected transport for the Worker's Jev route."""
    if not approval_path.is_file() or approval_path.stat().st_size == 0:
        raise RuntimeError("non-empty approval file is required before live transport construction")

    def transport(system: str, user: str, max_tokens: int) -> TransportReply:
        del system, max_tokens
        status: int | None = None
        revision: str | None = None
        try:
            request_input = json.loads(user)
            state = request_input["state"]
            questions = request_input["questions"]
            request = urllib.request.Request(
                f"{url.rstrip('/')}/jev",
                data=json.dumps({"input": {"state": state, "questions": questions}}, ensure_ascii=False).encode(
                    "utf-8"
                ),
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": _USER_AGENT,
                    "Authorization": f"Bearer {token}",
                },
                method="POST",
            )
            with urlopen(request, timeout=timeout) as response:
                status = response.status
                revision = response.headers.get("X-Worker-Revision")
                body = json.loads(response.read().decode("utf-8"))
            if not isinstance(body, dict):
                return TransportReply(status, revision, None, None, "response body is not an object")
            if body.get("status") == "error":
                return TransportReply(status, revision, None, None, "response has error status")
            answers = body.get("answers")
            if not isinstance(answers, dict):
                return TransportReply(status, revision, None, None, "response has no answers object")
            if status != 200:
                return TransportReply(status, revision, None, None, f"HTTP status {status}")
            model = body.get("model")
            model = model if isinstance(model, str) else None
            return TransportReply(status, revision, model, json.dumps(answers), None)
        except urllib.error.HTTPError as error:
            revision = error.headers.get("X-Worker-Revision") if error.headers else None
            return TransportReply(error.code, revision, None, None, f"HTTP status {error.code}")
        except Exception as error:
            return TransportReply(status, revision, None, None, str(error))

    return transport
