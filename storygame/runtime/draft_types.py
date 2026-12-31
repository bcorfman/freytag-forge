"""Shared contracts for the draft-turn transaction."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_reply import DraftReply


class DraftTransportError(Exception):
    """The model call failed due to transport, quota, or timeout."""


class DraftRequestTooLarge(Exception):
    """The authored and protected request view is larger than the request limit."""

    def __init__(self, size: int, limit: int, trimmed_count: int) -> None:
        self.size = size
        self.limit = limit
        self.trimmed_count = trimmed_count
        super().__init__(
            f"draft request is {size} bytes after trimming {trimmed_count} invented things; limit is {limit}"
        )


@dataclass(frozen=True)
class DraftRequest:
    kind: str
    piece: int
    payload: Mapping
    handles: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class DraftLineResult:
    published: str
    records: tuple[PieceRecord, ...]
    question: tuple[tuple[str, str], ...] | None = None


@dataclass(frozen=True)
class PreparedPiece:
    piece: str
    state: object
    before: object
    base: dict
    request: DraftRequest
    projection: object
    source_state: object
    forced_discovery: str | None = None
    authored_handoff: str | None = None
    repair_used: bool = False


@dataclass
class DraftContext:
    prepared: PreparedPiece
    raw: str
    reply: DraftReply
    parsed: dict
    starting: object
    before: object
    base: dict
    source_state: object
    engine: object
    change_result: object
    addition_result: object
    commitment_result: object
    proposal: object
    reveal_id: str | None
    delivery_text: str | None
    resolver_projection: object
    discovery: dict | None
    review_request: DraftRequest | None
    review_reasons: tuple[str, ...]
    review: dict | None
    draft_calls: list[dict[str, object]]
    earlier: Sequence[PieceRecord]
    denied_additions: list[str] = field(default_factory=list)
    dropped_addition_refusals: list[dict[str, object]] = field(default_factory=list)
    dropped_addition_fallback: str | None = None
    forced_discovery: bool = False
    review_raw: str | None = None


@dataclass(frozen=True)
class PendingReview:
    context: DraftContext
    request: DraftRequest
    transport_result: PieceRecord
