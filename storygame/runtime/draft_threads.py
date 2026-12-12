"""Fact-backed continuity threads for draft turns."""

from __future__ import annotations

from collections.abc import Collection, Sequence

from storygame.runtime.draft_cues import PHASE_BOUNDS, cue_sent
from storygame.runtime.draft_fallback import bearing_name
from storygame.runtime.draft_names import known_ids
from storygame.runtime.draft_pacing import is_charged
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for

_PREDICATES = {
    "kind": "thread_kind",
    "thing": "thread_thing",
    "target": "thread_target",
    "promiser": "thread_promiser",
    "promisee": "thread_promisee",
    "deadline": "thread_deadline",
    "status": "thread_status",
    "expired_scene": "thread_expired_scene",
    "scene_changes": "thread_scene_changes",
    "text": "thread_text",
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
                "promisee": _value(state, thread_id, "promisee"),
                "deadline": _int_value(state, thread_id, "deadline"),
                "status": _value(state, thread_id, "status") or "open",
                "expired_scene": _value(state, thread_id, "expired_scene"),
                "scene_changes": _int_value(state, thread_id, "scene_changes") or 0,
                "text": _value(state, thread_id, "text"),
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
    state: RuntimeState,
    kind: str,
    thing: str,
    target: str | None,
    promiser: str | None,
    deadline: int | None,
    text: str | None = None,
    promisee: str | None = None,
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
        "promisee": promisee,
        "deadline": deadline,
        "status": "open",
        "scene_changes": 0,
        "text": text,
    }.items():
        _set(state, thread_id, name, value)
    return {
        "id": thread_id,
        "kind": kind,
        "thing": thing,
        "target": target,
        "promiser": promiser,
        "promisee": promisee,
        "deadline": deadline,
        "status": "open",
        "expired_scene": None,
        "scene_changes": 0,
        "text": text,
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


def sent_closing_thread_ids(records: Sequence[PieceRecord]) -> list[str]:
    """Return one closing-cued thread id per sent record, in send order."""
    sent: list[str] = []
    for record in records:
        for cue in record.cues:
            if cue.kind == "closing" and cue.thread_id is not None and cue_sent(record, "closing"):
                sent.append(cue.thread_id)
    return sent


def _thread_number(thread_id: str) -> int:
    return int(thread_id[1:]) if thread_id.startswith("t") and thread_id[1:].isdigit() else 0


def _thread_pending(thread: dict, earlier: Sequence[PieceRecord], state: RuntimeState) -> bool:
    if thread["status"] != "open":
        return False
    events = [
        event.event
        for record in earlier
        if is_charged(record)
        for event in record.thread_events
        if event.thread_id == thread["id"]
    ]
    if events.count("pursued_without_result") >= 2:
        return True
    return thread["kind"] == "promise" and thread["deadline"] is not None and state.turn_index >= thread["deadline"]


def _in_view(state: RuntimeState, entity_id: str | None, visible: set[str], protagonist_area: str | None) -> bool:
    return entity_id is not None and (entity_id in visible or entity_id == protagonist_area)


def _wordable_thread(state: RuntimeState, thread: dict, known: frozenset[str]) -> bool:
    if thread["thing"] not in known:
        return False
    if thread["promiser"] is not None and thread["promiser"] not in known:
        return False
    target = thread["target"]
    return target is None or target in {"goal"} or target in state.package.knowledge_indexes.by_id or target in known


def _eligible_thread(
    state: RuntimeState,
    thread: dict,
    *,
    known: frozenset[str],
    visible: set[str],
    protagonist_area: str | None,
    off_route: bool,
) -> bool:
    if not _wordable_thread(state, thread, known):
        return False
    in_view = _in_view(state, thread["thing"], visible, protagonist_area)
    if thread["kind"] == "promise" and thread["deadline"] is not None and state.turn_index >= thread["deadline"]:
        in_view = in_view or _in_view(state, thread["promiser"], visible, protagonist_area)
    return in_view and not (off_route and _closing_points_to(state, thread) == "the goal")


def _closing_points_to(state: RuntimeState, thread: dict) -> str:
    if thread["kind"] == "promise":
        return f"what {bearing_name(state, thread['promiser'])} promised"
    target = thread["target"]
    if target is None or target == "goal" or target in state.package.knowledge_indexes.by_id:
        return "the goal"
    return bearing_name(state, target)


def pending_closing_cue(
    state: RuntimeState,
    earlier: Sequence[PieceRecord],
    *,
    off_route: bool = False,
    revealable: Collection[str] = (),
) -> dict | None:
    """Choose the oldest pending, visible, nameable thread for a closing cue.

    A thread whose thing can earn an offered reveal this turn is held: the reveal is its payoff.
    """
    world = world_for(state.package, state.facts)
    protagonist = state.package.world.protagonist_id
    visible = set(world.perceivable_ids(protagonist))
    protagonist_area = world.area(protagonist)
    known = known_ids(state)
    sent = sent_closing_thread_ids(earlier)
    sent_at = {thread_id: index for index, thread_id in enumerate(sent)}
    candidates = []
    for thread in _threads(state):
        if not _thread_pending(thread, earlier, state) or thread["thing"] in revealable:
            continue
        if not _eligible_thread(
            state,
            thread,
            known=known,
            visible=visible,
            protagonist_area=protagonist_area,
            off_route=off_route,
        ):
            continue
        candidates.append(thread)
    candidates.sort(key=lambda thread: (sent_at.get(thread["id"], -1), _thread_number(thread["id"])))
    thread = candidates[0] if candidates else None
    return None if thread is None else {"kind": "closing", "thread_id": thread["id"], "entity_id": thread["thing"]}


def open_thread_rows(state: RuntimeState, *, off_route: bool = False) -> list[dict]:
    world = world_for(state.package, state.facts)
    protagonist = state.package.world.protagonist_id
    visible = set(world.perceivable_ids(protagonist))
    protagonist_area = world.area(protagonist)
    known = known_ids(state)
    rows = []
    for thread in _threads(state):
        if (
            thread["status"] != "open"
            or thread["kind"] not in {"lead", "obstacle", "promise"}
            or not _eligible_thread(
                state,
                thread,
                known=known,
                visible=visible,
                protagonist_area=protagonist_area,
                off_route=off_route,
            )
        ):
            continue
        row = {
            "handle": thread["id"],
            "kind": thread["kind"],
            "thing": bearing_name(state, thread["thing"]),
            "points_to": _closing_points_to(state, thread),
        }
        if thread["kind"] == "promise" and thread["text"] is not None:
            row["promise"] = thread["text"]
        rows.append(row)
    return rows[:3]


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


def apply_thread_effects(state: RuntimeState, record: PieceRecord, sent_ids: set[str] | None = None) -> PieceRecord:
    """Apply one charged piece's thread lifecycle after its world turn completes."""
    if sent_ids is None:
        sent_ids = set()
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
        known.add(thread["thing"])
        events.append(_event(thread, "opened"))
    parsed_commitments = record.parsed_reply.get("commitments", []) if isinstance(record.parsed_reply, dict) else []
    for index, commitment in enumerate(record.commitments):
        if commitment.kind != "promise" or not commitment.about:
            continue
        thing = commitment.about[0]
        deadline = record.turn_after + max(PHASE_BOUNDS[record.freytag_phase].stall, 5)
        text = (
            parsed_commitments[index].get("text")
            if index < len(parsed_commitments) and isinstance(parsed_commitments[index], dict)
            else None
        )
        thread = _new_thread(state, "promise", thing, thing, commitment.by, deadline, text, commitment.to)
        newly_opened.add(thread["id"])
        known.add(thread["thing"])
        events.append(_event(thread, "opened"))
    granted = record.discovery is not None and record.discovery.granted
    about_ids = _about_ids(record)
    plain_ids = {
        fact.subject
        for fact in state.facts.asserted
        if fact.predicate == "invention_role" and fact.subject in about_ids and fact.value not in {"lead", "obstacle"}
    }
    current_additions = {addition.id for addition in record.additions}
    for addition_id in plain_ids:
        if addition_id in known or addition_id in current_additions or addition_id not in about_ids:
            continue
        if not granted:
            target = next(
                (
                    fact.value
                    for fact in state.facts.asserted
                    if fact.predicate == "invention_points_to" and fact.subject == addition_id
                ),
                None,
            )
            thread = _new_thread(state, "plain", addition_id, target, None, None)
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
        sent_earlier = thread["id"] in sent_ids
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


NARRATOR_CLOSE = "Looking again turns up nothing new."
PROMISE_STANDS = " The promise still stands."


def closing_line(state: RuntimeState, record: PieceRecord) -> str | None:
    """The written line that ends a thread the engine closed empty on this turn."""
    closed = [event for event in record.thread_events if event.event == "closed_empty"]
    if not closed:
        return None
    thread = next((row for row in _threads(state) if row["id"] == closed[0].thread_id), None)
    if thread is None:
        return None
    is_promise = thread["kind"] == "promise"
    promisee = thread["promisee"] if is_promise else None
    if promisee is not None:
        world = world_for(state.package, state.facts)
        protagonist = state.package.world.protagonist_id
        npc = next((npc for npc in state.package.world.npcs if npc.id == promisee), None)
        if (
            npc is not None
            and npc.kept_promise_line
            and promisee in world.perceivable_ids(protagonist)
            and world.area(promisee) == world.area(protagonist)
        ):
            return npc.kept_promise_line
    return NARRATOR_CLOSE + (PROMISE_STANDS if is_promise else "")


def with_closing_line(state: RuntimeState, record: PieceRecord) -> PieceRecord:
    """Append the written close, set apart as the nudge and route lines are."""
    line = closing_line(state, record)
    if line is None:
        return record
    text = f"{record.text.rstrip()}\n\n{line}" if record.text else line
    return PieceRecord.model_validate({**record.model_dump(mode="python"), "text": text})
