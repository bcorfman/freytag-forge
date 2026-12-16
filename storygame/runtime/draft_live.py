"""The staging draft transport and the proof runner's canonical wire rendering."""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from collections.abc import Callable

from storygame.runtime.cloudflare import BROWSER_USER_AGENT
from storygame.runtime.draft_types import DraftRequest, DraftTransportError
from storygame.runtime.draft_wire import render_draft

PINNED_MODEL = "@cf/meta/llama-3.3-70b-instruct-fp8-fast"

logger = logging.getLogger(__name__)


def render_request(request: DraftRequest) -> tuple[str, str]:
    if request.kind == "review":
        system = "\n".join(request.payload["instructions"])
        user = json.dumps(
            {key: value for key, value in request.payload.items() if key != "instructions"},
            ensure_ascii=False,
            sort_keys=True,
        )
        return system, user
    return render_draft(request.payload)


def worker_draft_model(
    url: str,
    token: str,
    *,
    urlopen=urllib.request.urlopen,
    timeout: float = 60,
) -> Callable[[DraftRequest], str]:
    def model(request: DraftRequest) -> str:
        try:
            if not url.strip():
                raise ValueError("worker URL is empty")
            system, user = render_request(request)
            wire = json.dumps({"system": system, "user": user, "max_tokens": 1024}, ensure_ascii=False).encode()
            http_request = urllib.request.Request(
                url,
                data=wire,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {token}",
                    "User-Agent": BROWSER_USER_AGENT,
                },
                method="POST",
            )
            with urlopen(http_request, timeout=timeout) as response:
                if response.status != 200:
                    raise ValueError(f"HTTP status {response.status}")
                body = json.loads(response.read().decode("utf-8"))
            if not isinstance(body, dict) or body.get("model") != PINNED_MODEL:
                raise ValueError("response model is not pinned")
            narration = body.get("narration")
            if not isinstance(narration, str) or not narration.strip():
                raise ValueError("response narration is empty")
            return narration
        except Exception as caught:
            error = caught if isinstance(caught, DraftTransportError) else DraftTransportError("model call failed")
            logger.warning("draft transport failure: %s", error)
            raise error from caught

    return model
