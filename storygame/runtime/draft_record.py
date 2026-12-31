"""Story-agnostic typed record for one draft-turn piece."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictStr, model_validator


class _RecordModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)


class _Recovery(_RecordModel):
    cost_committed: bool
    cost_shown: bool


class _Refusal(_RecordModel):
    step: int = Field(ge=1, le=14)
    code: str
    fields: list[StrictStr] = Field(default_factory=list, exclude_if=lambda value: value == [])
    term: str | None = Field(default=None, exclude_if=lambda value: value is None)


class _Addition(_RecordModel):
    ref: str
    id: str
    kind: str
    role: str
    points_to: str | None = None
    opens: str | None = Field(default=None, exclude_if=lambda value: value is None)
    downgraded: bool = False
    origin_turn: int


class _Change(_RecordModel):
    op: str
    thing: str
    by: str
    to: str | None = None
    value: str | None = None
    under: bool = False
    axis: str | None = None
    previous: str | None = None
    previous_under: bool = False
    redirected_from: str | None = Field(default=None, exclude_if=lambda value: value is None)
    engine_added: bool = Field(default=False, exclude_if=lambda value: value is False)

    @model_validator(mode="after")
    def _check_engine_added(self) -> _Change:
        if self.engine_added and not (self.op == "place" or (self.op == "state" and self.value == "open")):
            raise ValueError("engine_added is only valid for a move or an open state change")
        return self


class _Commitment(_RecordModel):
    kind: Literal["promise", "relationship"]
    by: str
    to: str | None = None
    about: list[str]


class _Cue(_RecordModel):
    kind: Literal["pressure", "goal", "closing", "remembered", "near_miss"]
    thread_id: str | None = None
    entity_id: str | None = None
    opportunity_id: str | None = None

    @model_validator(mode="after")
    def _check_required_ids(self) -> _Cue:
        required = {
            "goal": ("entity_id",),
            "closing": ("thread_id",),
            "remembered": ("entity_id",),
            "near_miss": ("opportunity_id", "entity_id"),
        }
        missing = [name for name in required.get(self.kind, ()) if getattr(self, name) is None]
        if missing:
            raise ValueError(f"{self.kind} cue requires {', '.join(missing)}")
        return self


class _ThreadEvent(_RecordModel):
    thread_id: str
    event: Literal[
        "opened",
        "pursued_without_result",
        "closing_cue_sent",
        "paid_off",
        "closed_empty",
        "dangling",
        "lapsed",
    ]
    thing: str | None = Field(default=None, exclude_if=lambda value: value is None)
    promiser: str | None = None
    deadline_turn: int | None = None


class _Discovery(_RecordModel):
    requested: str
    verdict: Literal["yes", "no", "uncertain"] | None
    granted: bool


class _Conflict(_RecordModel):
    caused_by: Literal["command", "draft"]
    fact: str | None
    uncertain: bool


class _Review(_RecordModel):
    requested: bool
    required_because: list[str]
    answers_command: Literal["yes", "no"] | None = None
    changes_match: Literal["yes", "no"] | None = None
    conflicts: list[_Conflict] = []


class _Repair(_RecordModel):
    attempted: bool
    reasons: list[str]
    repair_dropped: list[str]
    flattened: bool


class _DroppedMove(_RecordModel):
    person: str
    target: str
    reason: Literal["no_such_place", "cannot_hold_person"]


class _DroppedChange(_RecordModel):
    op: Literal["state", "place"]
    thing: str
    value: str | None = Field(default=None, exclude_if=lambda value: value is None)
    to: str | None = Field(default=None, exclude_if=lambda value: value is None)
    by: str | None = Field(default=None, exclude_if=lambda value: value is None)
    reason: Literal["unknown_thing", "undeclared_value", "destination_cannot_hold"]


class _Warning(_RecordModel):
    sources: list[Literal["dependency", "protected_list", "story_break"]] = Field(min_length=1)
    threatened_ids: list[str]
    by: str | None = None
    route_remained: bool | None = None
    choice: Literal["continue", "go_back"] | None = None

    @model_validator(mode="before")
    @classmethod
    def _drop_removed_warning_key(cls, value: Any) -> Any:
        if isinstance(value, dict):
            value = value.copy()
            value.pop("branch_" + "objective_" + "id", None)
        return value


class _ModelCall(_RecordModel):
    kind: Literal["draft", "review"]
    usable: bool
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    latency_ms: int = Field(ge=0)


class PieceRecord(_RecordModel):
    line_index: int = Field(ge=1)
    piece_index: int = Field(ge=1)
    command: str
    scene: str
    freytag_phase: str
    objective_id: str
    turn_before: int = Field(ge=0)
    turn_after: int = Field(ge=0)
    outcome: Literal["committed", "rejected", "noncommitted"]
    request_trimmed: int = Field(default=0, ge=0)
    listed_names: list[str] = []

    branch_id: str | None = None
    stop: (
        Literal["clarification", "fixed", "warning", "piece_failure", "infrastructure", "composed_rejected"] | None
    ) = None
    line_restored: bool = False
    rejected: bool = False
    game_break: dict[str, Any] | None = None
    committed_facts: list[str] = []
    grounding_ids: list[str] = []
    null_grounding_ids: list[str] = []
    candidates_offered: list[str] = []
    offered: dict[str, str] = Field(default_factory=dict, exclude_if=lambda value: value == {})
    pressure_event: bool = False
    pressure_moment_sent: bool = False
    pressure_moment_source: str | None = None
    npc_move: bool = False
    story_complete: bool = False
    ending_latched: bool = False
    recovery: _Recovery | None = None
    transition_cause: Literal["none", "earned", "play", "forced", "timer"] = "none"
    text: str = ""
    matched_candidate: str | None = None
    about_ids: list[str] = []
    commitments: list[_Commitment] = []
    objective_changed: bool = False

    raw_replies: list[str] = []
    parsed_reply: dict[str, Any] | None = None
    refusals: list[_Refusal] = []
    additions: list[_Addition] = []
    denied_additions: list[str] = []
    changes: list[_Change] = []
    dropped_moves: list[_DroppedMove] = Field(default_factory=list, exclude_if=lambda value: value == [])
    dropped_changes: list[_DroppedChange] = Field(default_factory=list, exclude_if=lambda value: value == [])
    facts_added: list[dict[str, Any]] = []
    facts_removed: list[dict[str, Any]] = []

    quiet_count: int = Field(default=0, ge=0)
    stall_count: int = Field(default=0, ge=0)
    cues: list[_Cue] = []
    pressure_source: Literal["authored_beat", "npc_move", "clock"] | None = None
    npc_move_actor: str | None = None
    thread_events: list[_ThreadEvent] = []
    progress: bool = False
    progress_kind: Literal["reveal", "exploration", "change", "commitment", "thread", "objective"] | None = None
    fact_origins: dict[str, Literal["before_play", "during_play"]] = {}
    stopped_by_call_limit: bool = False

    discovery: _Discovery | None = None
    review: _Review | None = None
    repair: _Repair | None = None
    fallback: bool = False
    warning: _Warning | None = None
    off_route: bool = False
    deliveries: list[str] = []
    repeated_delivery: bool = False
    witnesses: dict[str, list[str]] = {}
    tentpole_fired: str | None = None
    model_calls: list[_ModelCall] = []
    draft_prose: str | None = None
    draft_prose_published: bool = Field(default=True, exclude=True)

    @model_validator(mode="after")
    def _check_consistency(self) -> PieceRecord:
        if self.fallback and self.stop != "piece_failure":
            raise ValueError("fallback is only valid for piece_failure")
        if self.stop is None and (self.outcome != "committed" or self.turn_after != self.turn_before + 1):
            raise ValueError("a record without a stop must commit and advance one turn")
        if self.stop == "piece_failure" and (
            self.outcome != "rejected" or not self.rejected or self.turn_after != self.turn_before
        ):
            raise ValueError("piece_failure must reject, mark rejected, and restore the turn")
        if self.stop in {"clarification", "fixed", "infrastructure", "composed_rejected"} and (
            self.outcome != "noncommitted" or self.turn_after != self.turn_before or self.committed_facts
        ):
            raise ValueError("a free stop is noncommitted, costs no turn, and commits no facts")
        if self.stop == "warning" and (self.game_break is None or self.warning is None):
            raise ValueError("a warning stop requires game_break and warning")
        if self.rejected and self.stop != "piece_failure":
            raise ValueError("only piece_failure may be rejected")
        if self.stopped_by_call_limit and self.stop != "piece_failure":
            raise ValueError("call-limit stops are piece failures")
        return self


_VIEW_KEYS = (
    "turn",
    "outcome",
    "rejected",
    "game_break",
    "committed_facts",
    "grounding_ids",
    "null_grounding_ids",
    "candidates_offered",
    "pressure_event",
    "npc_move",
    "recovery",
    "transition_cause",
    "story_complete",
    "text",
    "ending_latched",
    "matched_candidate",
)
_FREE_STOPS = {"clarification", "fixed", "infrastructure", "composed_rejected"}


def classifier_run(records: Sequence[PieceRecord], *, entry_facts: Sequence[str] = ()) -> dict[str, Any]:
    """Build the immutable plain-dict view consumed by ``classify_run``."""
    turns: list[dict[str, Any]] = []
    for record in records:
        if record.stop in _FREE_STOPS or record.line_restored:
            continue
        raw = record.model_dump(mode="json")
        turn = {key: raw[key] for key in _VIEW_KEYS if key != "turn"}
        turn["turn"] = len(turns) + 1
        turns.append(turn)
    return {"entry_facts": list(entry_facts), "turns": turns}
