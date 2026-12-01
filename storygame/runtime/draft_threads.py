"""Fact-backed continuity threads for draft turns."""

from __future__ import annotations

from collections.abc import Sequence

from storygame.runtime.draft_cues import PHASE_BOUNDS
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState

_PREDICATES = {
    "kind": "thread_kind",
    "thing": "thread_thing",
    "target": "thread_target",
    "promiser": "thread_promiser",
    "deadline": "thread_deadline",
    "status": "thread_status",
    "expired_scene": "thread_expired_scene",
    "scene_changes": "thread_scene_changes",
}


def _facts(state: RuntimeState, thread_id: str, name: str) -> tuple[Fact, ...]:
    return state.facts.matching(_PREDICATES[name], thread_id)


def _value(state: RuntimeState, thread_id: str, name: str) -> str | None:
    fact = next(iter(_facts(state, thread_id, name)), None)
    return fact.value if fact is not None else None


def _threads(state: RuntimeState) -> list[dict[str, str | int | None]]:
    ids = sorted(
        {fact.subject for fact in state.facts.asserted if fact.predicate == _PREDICATES["kind"]},
        key=lambda value: int(value[1:]) if value.startswith("t") and value[1:].isdigit() else value,
    )
    result = []
    for thread_id in ids:
        result.append(
            {
                "id": thread_id,
                "kind": _value(state, thread_id, "kind"),
                "thing": _value(state, thread_id, "thing"),
                "target": _value(state, thread_id, "target"),
                "promiser": _value(state, thread_id, "promiser"),
                "deadline": _int_value(state, thread_id, "deadline"),
                "status": _value(state, thread_id, "status") or "open",
                "expired_scene": _value(state, thread_id, "expired_scene"),
                "scene_changes": _int_value(state, thread_id, "scene_changes") or 0,
            }
        )
    return result


def _int_value(state: RuntimeState, thread_id: str, name: str) -> int | None:
    value = _value(state, thread_id, name)
    return int(value) if value is not None else None


def _set(state: RuntimeState, thread_id: str, name: str, value: str | int | None) -> None:
    predicate = _PREDICATES[name]
    for fact in _facts(state, thread_id, name):
        state.facts.retract_fact(fact)
    if value is not None:
        state.facts.assert_fact(Fact(predicate=predicate, subject=thread_id, value=str(value)))


def _new_thread(
    state: RuntimeState, kind: str, thing: str, target: str | None, promiser: str | None, deadline: int | None
) -> dict:
    numbers = [
        int(thread_id[1:]) for thread_id in {row["id"] for row in _threads(state)} if str(thread_id).startswith("t")
    ]
    thread_id = f"t{max(numbers, default=0) + 1}"
    for name, value in {
        "kind": kind,
        "thing": thing,
        "target": target,
        "promiser": promiser,
        "deadline": deadline,
        "status": "open",
        "scene_changes": 0,
    }.items():
        _set(state, thread_id, name, value)
    return {
        "id": thread_id,
        "kind": kind,
        "thing": thing,
        "target": target,
        "promiser": promiser,
        "deadline": deadline,
        "status": "open",
        "expired_scene": None,
        "scene_changes": 0,
    }


def _event(thread: dict, event: str) -> dict:
    value = {"thread_id": thread["id"], "event": event, "thing": thread["thing"]}
    if thread["kind"] == "promise":
        value.update(promiser=thread["promiser"], deadline_turn=thread["deadline"])
    return value


def _change_ids(record: PieceRecord) -> set[str]:
    """Entity ids changed by the piece, excluding engine changes."""
    ids: set[str] = set()
    for change in record.changes:
        if not change.engine_added:
            ids.add(change.thing)
            if change.to is not None:
                ids.add(change.to)
    return ids


def _about_ids(record: PieceRecord) -> set[str]:
    return set(record.about_ids) | _change_ids(record)


def _has_closing_cue(record: PieceRecord, thread_id: str) -> bool:
    return any(cue.kind == "closing" and cue.thread_id == thread_id for cue in record.cues)


def _sent_earlier(thread_id: str, earlier: Sequence[PieceRecord]) -> bool:
    return any(
        not item.line_restored and item.stop in {None, "piece_failure"} and _has_closing_cue(item, thread_id)
        for item in earlier
    )


def _about(thread: dict, record: PieceRecord, *, carried: bool, sent_earlier: bool) -> bool:
    ids = _about_ids(record)
    if thread["thing"] in ids:
        return True
    return (
        thread["kind"] == "promise"
        and (carried or sent_earlier or thread["expired_scene"] is not None)
        and thread["promiser"] in record.about_ids
    )


def _paid(thread: dict, record: PieceRecord, state: RuntimeState) -> bool:
    if thread["kind"] == "plain":
        return False
    ids = _about_ids(record)
    if record.discovery is not None and record.discovery.granted:
        if thread["kind"] == "promise":
            return True
        if thread["target"] == "goal" or thread["target"] in record.deliveries:
            return True
    if thread["kind"] == "promise":
        return thread["thing"] in _change_ids(record) or any(
            change.by == thread["promiser"] and change.by != state.package.world.protagonist_id
            for change in record.changes
            if not change.engine_added
        )
    return thread["target"] in ids or thread["target"] == "goal" and record.objective_changed


def apply_thread_effects(
    state: RuntimeState, record: PieceRecord, earlier: Sequence[PieceRecord] | set[str] = ()
) -> PieceRecord:
    """Apply one charged piece's thread lifecycle after its world turn completes."""
    if record.line_restored or not (
        record.stop is None or record.stop == "warning" and record.warning and record.warning.choice == "continue"
    ):
        return record
    events: list[dict] = []
    newly_opened: set[str] = set()
    existing = _threads(state)
    known = {row["thing"] for row in existing}
    for addition in record.additions:
        if addition.downgraded or addition.role not in {"lead", "obstacle"}:
            continue
        thread = _new_thread(state, addition.role, addition.id, addition.points_to, None, None)
        newly_opened.add(thread["id"])
        events.append(_event(thread, "opened"))
    for commitment in record.commitments:
        if commitment.kind != "promise" or not commitment.about:
            continue
        thing = commitment.about[0]
        deadline = record.turn_after + max(PHASE_BOUNDS[record.freytag_phase].stall, 5)
        thread = _new_thread(state, "promise", thing, thing, commitment.by, deadline)
        newly_opened.add(thread["id"])
        events.append(_event(thread, "opened"))
    granted = record.discovery is not None and record.discovery.granted
    about_ids = _about_ids(record)
    prior_plain = [addition for old in earlier if isinstance(old, PieceRecord) for addition in old.additions]
    prior_plain = [addition for addition in prior_plain if addition.role not in {"lead", "obstacle"}]
    prior_plain_ids = {addition.id for addition in prior_plain}
    prior_plain_ids.update(
        fact.subject
        for fact in state.facts.asserted
        if fact.predicate == "invention_role" and fact.subject in about_ids
    )
    current_additions = {addition.id for addition in record.additions}
    additions_by_id = {addition.id: addition for addition in prior_plain}
    for addition_id in prior_plain_ids:
        if addition_id in known or addition_id in current_additions or addition_id not in about_ids:
            continue
        if not any(fact.predicate == "invention_role" and fact.subject == addition_id for fact in state.facts.asserted):
            continue
        if not granted:
            addition = additions_by_id.get(addition_id)
            thread = _new_thread(state, "plain", addition_id, addition.points_to if addition else None, None, None)
            newly_opened.add(thread["id"])
            events.append(_event(thread, "pursued_without_result"))
    for thread in _threads(state):
        if thread["status"] != "open":
            continue
        if thread["id"] in newly_opened:
            if record.story_complete:
                _set(state, thread["id"], "status", "ended")
                thread["status"] = "ended"
                events.append(_event(thread, "dangling"))
            continue
        carried = _has_closing_cue(record, thread["id"])
        sent_earlier = thread["id"] in earlier if isinstance(earlier, set) else _sent_earlier(thread["id"], earlier)
        about = _about(thread, record, carried=carried, sent_earlier=sent_earlier)
        if carried:
            events.append(_event(thread, "closing_cue_sent"))
        if about:
            if _paid(thread, record, state):
                _set(state, thread["id"], "status", "ended")
                thread["status"] = "ended"
                events.append(_event(thread, "paid_off"))
            elif carried:
                _set(state, thread["id"], "status", "ended")
                thread["status"] = "ended"
                events.append(_event(thread, "closed_empty"))
            elif not (thread["kind"] == "plain" and granted):
                events.append(_event(thread, "pursued_without_result"))
        if thread["status"] != "open":
            continue
        if thread["kind"] == "promise" and thread["deadline"] is not None and record.turn_after >= thread["deadline"]:
            if thread["expired_scene"] is None:
                thread["expired_scene"] = record.scene
                _set(state, thread["id"], "expired_scene", record.scene)
            if state.current_scene_id != record.scene:
                thread["scene_changes"] = int(thread["scene_changes"] or 0) + 1
                _set(state, thread["id"], "scene_changes", thread["scene_changes"])
            if (
                not carried
                and not sent_earlier
                and (thread["scene_changes"] >= 2 or record.story_complete and thread["scene_changes"] >= 1)
            ):
                _set(state, thread["id"], "status", "ended")
                thread["status"] = "ended"
                events.append(_event(thread, "lapsed"))
            elif record.story_complete:
                _set(state, thread["id"], "status", "ended")
                thread["status"] = "ended"
                events.append(_event(thread, "dangling"))
        elif record.story_complete:
            _set(state, thread["id"], "status", "ended")
            thread["status"] = "ended"
            events.append(_event(thread, "dangling"))
    return PieceRecord.model_validate(
        {**record.model_dump(mode="python"), "thread_events": [*record.thread_events, *events]}
    )


def failed_thread_events(state: RuntimeState, record: PieceRecord, earlier: Sequence[PieceRecord] = ()) -> PieceRecord:
    if record.stop != "piece_failure" or record.line_restored:
        return record
    events = [
        {"thread_id": cue.thread_id, "event": "closing_cue_sent", "thing": _value(state, cue.thread_id, "thing")}
        for cue in record.cues
        if cue.kind == "closing" and cue.thread_id is not None
    ]
    return (
        PieceRecord.model_validate(
            {**record.model_dump(mode="python"), "thread_events": [*record.thread_events, *events]}
        )
        if events
        else record
    )
