"""Validate and stage commitments proposed by a draft reply."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from storygame.runtime.draft_names import NameBinding, bind_name
from storygame.runtime.draft_reply import Commitment
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for


@dataclass(frozen=True)
class AppliedCommitments:
    records: tuple[dict, ...] = ()
    refusals: tuple[dict, ...] = ()


def _refusal(code: str, field: str) -> AppliedCommitments:
    return AppliedCommitments(refusals=({"step": 7, "code": code, "fields": [field]},))


def _binding(state: RuntimeState, name: str, refs: Mapping[str, str]) -> NameBinding:
    binding = bind_name(state, name, refs=refs)
    if binding.status == "new_ref":
        return NameBinding("bound", entity_id=refs[name])
    return binding


def apply_commitments(
    state: RuntimeState,
    commitments: tuple[Commitment, ...],
    *,
    addition_records: tuple[Mapping[str, object], ...] = (),
) -> AppliedCommitments:
    """Apply all commitments, restoring this staged copy if one is refused."""
    if not commitments:
        return AppliedCommitments()
    snapshot = state.snapshot()
    refs = {str(item["ref"]): str(item["id"]) for item in addition_records}
    world = world_for(state.package, state.facts)
    records: list[dict] = []
    for index, commitment in enumerate(commitments):
        field = f"commitments.{index}"
        by = _binding(state, commitment.by, refs)
        if by.status != "bound":
            state.restore_snapshot(snapshot)
            return _refusal("name_not_available", f"{field}.by")
        if not (world.is_a(by.entity_id, "character") or world.is_a(by.entity_id, "group")):
            state.restore_snapshot(snapshot)
            return _refusal("commitment_actor_invalid", f"{field}.by")
        to_id = None
        if commitment.to is not None:
            to = _binding(state, commitment.to, refs)
            if to.status != "bound":
                state.restore_snapshot(snapshot)
                return _refusal("name_not_available", f"{field}.to")
            to_id = to.entity_id
        about_ids = []
        for about_index, name in enumerate(commitment.about):
            about = _binding(state, name, refs)
            if about.status != "bound":
                state.restore_snapshot(snapshot)
                return _refusal("name_not_available", f"{field}.about.{about_index}")
            about_ids.append(about.entity_id)
        result = world.add_commitment(
            commitment.kind,
            by.entity_id,
            commitment.text,
            to=to_id,
            about=about_ids,
        )
        if not result.ok:
            state.restore_snapshot(snapshot)
            return _refusal("commitment_refused", field)
        records.append({"kind": commitment.kind, "by": by.entity_id, "to": to_id, "about": about_ids})
    return AppliedCommitments(tuple(records))
