"""Safe, single-request-at-a-time machinery for the step 4 hosted runner."""

from __future__ import annotations

import json
import math
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple

from storygame.runtime.draft_types import DraftRequest, DraftTransportError
from storygame.runtime.draft_wire import render_draft

PINNED_MODEL = "@cf/meta/llama-3.3-70b-instruct-fp8-fast"


class StopRun(Exception):
    """A run-level safety rule stopped further requests."""


class RunnerTransportError(Exception):
    """One request failed, but the caller may decide whether to continue."""


class TransportReply(NamedTuple):
    status: int | None
    revision: str | None
    model: str | None
    narration: str | None
    error: str | None


Transport = Callable[[str, str, int], TransportReply]


def estimate_usd(system: str, user: str, output: str | None, max_tokens: int) -> float:
    """Estimate the Worker's charge using its input and output token prices."""
    output_tokens = max_tokens if output is None else math.ceil(len(output) / 3)
    return (math.ceil(len(system + user) / 3) * 0.293 + output_tokens * 2.253) / 1_000_000


class Step4Runner:
    """Run bounded, auditable Worker calls through an injected transport."""

    def __init__(
        self,
        transport: Transport,
        ledger_path: Path,
        *,
        max_requests: int,
        max_usd: float,
        model: str = PINNED_MODEL,
    ) -> None:
        self._transport = transport
        self._ledger_path = ledger_path
        self._max_requests = max_requests
        self._max_usd = max_usd
        self._model = model
        self._requests_made = 0
        self._spent_usd = 0.0
        self._failure_streak = 0
        self._first_revision: str | None = None
        self._has_first_revision = False

    @property
    def requests_made(self) -> int:
        return self._requests_made

    @property
    def spent_usd(self) -> float:
        return self._spent_usd

    def send(
        self,
        *,
        proof: str,
        case: str,
        sample: int,
        system: str,
        user: str,
        max_tokens: int = 1024,
        kind: str = "draft",
        payload: dict | None = None,
    ) -> str:
        worst_case = estimate_usd(system, user, None, max_tokens)
        if self._requests_made >= self._max_requests:
            raise StopRun("maximum request count reached")
        if self._spent_usd + worst_case > self._max_usd:
            raise StopRun("worst-case request estimate exceeds the run budget")

        started = time.monotonic()
        try:
            reply = self._transport(system, user, max_tokens)
        except StopRun:
            raise
        except Exception as error:
            reply = TransportReply(None, None, None, None, str(error))
        elapsed_s = time.monotonic() - started

        if not self._has_first_revision:
            self._first_revision = reply.revision
            self._has_first_revision = True

        charge = estimate_usd(system, user, reply.narration, max_tokens)
        row = {
            "proof": proof,
            "case": case,
            "sample": sample,
            "kind": kind,
            "status": reply.status,
            "revision": reply.revision,
            "model": reply.model,
            "narration": reply.narration,
            "error": reply.error,
            "elapsed_s": elapsed_s,
            "estimated_usd": charge,
            "system": system,
            "user": user,
            "max_tokens": max_tokens,
        }
        if payload is not None:
            row["payload"] = payload
        self._ledger_path.parent.mkdir(parents=True, exist_ok=True)
        with self._ledger_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        self._requests_made += 1
        self._spent_usd += charge

        if reply.error is not None or reply.narration is None or not reply.narration.strip():
            self._failure_streak += 1
            if self._failure_streak >= 3:
                raise StopRun("third consecutive transport failure")
            message = reply.error or "response has no narration"
            raise RunnerTransportError(message)

        self._failure_streak = 0
        if reply.model != self._model:
            raise StopRun(f"unexpected model {reply.model!r}")
        if reply.revision != self._first_revision:
            raise StopRun("worker revision changed")
        return reply.narration


def live_transport(
    url: str,
    token: str,
    *,
    approval_path: Path,
    urlopen=urllib.request.urlopen,
    timeout: float = 90,
) -> Transport:
    """Create the only transport that can send a request to the Worker."""
    if not approval_path.is_file() or approval_path.stat().st_size == 0:
        raise RuntimeError("non-empty approval file is required before live transport construction")

    def transport(system: str, user: str, max_tokens: int) -> TransportReply:
        status: int | None = None
        revision: str | None = None
        try:
            request = urllib.request.Request(
                url,
                data=json.dumps(
                    {"system": system, "user": user, "max_tokens": max_tokens},
                    ensure_ascii=False,
                ).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64)",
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
            narration = body.get("narration")
            model = body.get("model")
            error = None if status == 200 else f"HTTP status {status}"
            if not isinstance(narration, str) or not narration.strip():
                error = error or "response has no non-empty narration"
            return TransportReply(status, revision, model, narration, error)
        except urllib.error.HTTPError as error:
            revision = error.headers.get("X-Worker-Revision") if error.headers else None
            return TransportReply(error.code, revision, None, None, f"HTTP status {error.code}")
        except Exception as error:
            return TransportReply(status, revision, None, None, str(error))

    return transport


def draft_model(
    runner: Step4Runner,
    *,
    proof: str,
    case: str,
    sample: int,
) -> Callable[[DraftRequest], str]:
    """Adapt a step 4 runner to the runtime's draft-line model protocol."""

    def model(request: DraftRequest) -> str:
        if request.kind == "review":
            system = "\n".join(request.payload["instructions"])
            user_payload = {key: value for key, value in request.payload.items() if key != "instructions"}
            user = json.dumps(user_payload, ensure_ascii=False, sort_keys=True)
            payload = None
        else:
            system, user = render_draft(request.payload)
            payload = {key: value for key, value in request.payload.items() if key != "instructions"}
        try:
            return runner.send(
                proof=proof,
                case=case,
                sample=sample,
                system=system,
                user=user,
                kind=request.kind,
                payload=payload,
            )
        except RunnerTransportError as error:
            raise DraftTransportError(str(error)) from error

    return model
