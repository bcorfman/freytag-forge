from __future__ import annotations

import json
from typing import Any

from storygame.runtime.draft_repair import LAST_RETRY_LINES
from storygame.runtime.draft_turn import DraftRequest, DraftTransportError


class FakeModel:
    def __init__(self, calls: list[dict[str, Any]]) -> None:
        self.calls = calls
        self.log: list[dict[str, Any]] = []
        self.requests: list[DraftRequest] = []

    def __call__(self, request: DraftRequest) -> str:
        index = len(self.log)
        if index >= len(self.calls) and LAST_RETRY_LINES[0] in request.payload.get("instructions", ()):
            # A script with no entry for the last prose-only try leaves it unavailable, so the refusal line stands.
            self.log.append(
                {"kind": request.kind, "piece": request.piece, "usable": False, "payload": dict(request.payload)}
            )
            raise DraftTransportError("no last retry scripted")
        self.requests.append(request)
        if index >= len(self.calls):
            raise AssertionError("fake model called after the case entries")
        entry = self.calls[index]
        expected_kind = entry.get("kind")
        if expected_kind not in {request.kind, "error"} or entry.get("piece") != request.piece:
            raise AssertionError("fake model request does not match the next case entry")
        if entry["kind"] == "error":
            self.log.append(
                {"kind": request.kind, "piece": request.piece, "usable": False, "payload": dict(request.payload)}
            )
            raise DraftTransportError(entry.get("error", "transport failure"))
        raw = entry.get("raw")
        if raw is None:
            reply = dict(entry["reply"])
            discovery = reply.get("discovery")
            if isinstance(discovery, str) and discovery.startswith("o:"):
                reveal_id = discovery[2:]
                reply["discovery"] = next(
                    (handle for handle, offered_id in request.handles.items() if offered_id == reveal_id), discovery
                )
            raw = json.dumps(reply)
        self.log.append(
            {"kind": request.kind, "piece": request.piece, "usable": "reply" in entry, "payload": dict(request.payload)}
        )
        return raw
