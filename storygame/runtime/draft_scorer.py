"""Score structured draft-turn records against an example case."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from storygame.runtime.draft_history import records_from_log
from storygame.runtime.draft_pacing import stall_count
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_state import UNSCORED, _load, _resolve, score_state_term
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.models import StoryPackage


@dataclass(frozen=True)
class Score:
    failed: tuple[tuple[str, str], ...] = ()
    unscored: tuple[str, ...] = ()

    @property
    def verdict(self) -> str:
        return "fail" if self.failed else "incomplete" if self.unscored else "pass"


def score_line(
    case: Mapping,
    *,
    records: Sequence[PieceRecord],
    published: str,
    calls: Sequence[Mapping],
    handles: Mapping[str, str] | None = None,
    delivery_texts: Mapping[str, str] | None = None,
    snapshots: Mapping[str, str] | None = None,
    package: StoryPackage | None = None,
    continued: Mapping | None = None,
    went_back: Mapping | None = None,
    answered: Mapping | None = None,
) -> Score:
    """Score only the evidence represented by the typed records and call log."""
    expect = case["expect"]
    failed: list[tuple[str, str]] = []
    unscored: list[str] = []

    def fail(term: str, reason: str) -> None:
        item = (term, reason)
        if item not in failed:
            failed.append(item)

    def unknown(term: str) -> None:
        if term not in unscored:
            unscored.append(term)

    if [record.stop for record in records] != expect["stops"]:
        fail("stops", "stop_mismatch")
    counted_turns = sum(record.turn_after - record.turn_before for record in records if not record.line_restored)
    if counted_turns != expect["turns_counted"]:
        fail("turns_counted", "turn_count")
    if len(calls) != expect["model_calls"]:
        fail("model_calls", "call_count")
    record_calls = [(call.kind, record.piece_index, call.usable) for record in records for call in record.model_calls]
    logged_calls = [(call.get("kind"), call.get("piece"), call.get("usable")) for call in calls]
    if record_calls != logged_calls:
        fail("model_calls", "unrecorded_calls")

    accepted = [
        record
        for record in records
        if record.stop is None and record.outcome == "committed" and not record.line_restored
    ]
    if not handles:
        handles = {handle: reveal_id for record in records for handle, reveal_id in record.offered.items()}
    else:
        handles = dict(handles)
    delivery_texts = delivery_texts or {}
    published_lower = published.casefold()

    reveal_pattern = re.compile(r"reveal\(([^()]+)\)")
    no_reveal_pattern = re.compile(r"no_reveal\(([^()]+)\)")
    delivered_pattern = re.compile(r"delivered_once\(([^()]+)\)")
    published_pattern = re.compile(r"not_published\((.+)\)")
    repair_pattern = re.compile(r"repair\(([^()]+)\)")
    downgraded_pattern = re.compile(r"downgraded\(([^()]+)\)")
    no_thread_pattern = re.compile(r"no_thread\(([^()]+)\)")
    thread_open_pattern = re.compile(r"thread_open\(([^()]+)\)")
    commitment_pattern = re.compile(r"commitment\(([^(),]+),\s*([^()]+)\)")
    secret_pattern = re.compile(r"knows_no_protected_secret\(([^()]+)\)")
    call_cap_pattern = re.compile(r"call_cap\((\d+)\)")
    dropped_pattern = re.compile(r"repair_dropped\(([^()]+)\)")
    review_pattern = re.compile(r"review_required\(([^()]+)\)")
    fixed_reply_pattern = re.compile(r"fixed_reply\(([^(),]+)(?:,\s*([^()]+))?\)")
    warning_pattern = re.compile(r"warning\(([^(),]+)(?:,\s*([^(),]+))*\)")
    piece_not_run_pattern = re.compile(r"piece_not_run\((\d+)\)")
    review_not_sent_pattern = re.compile(r"review_for\((\d+)\) not sent")
    request_custody_pattern = re.compile(r"request\((\d+)\)\.custody_includes\(([^(),]+),\s*([^()]+)\)")
    published_fixed_pattern = re.compile(r"published_once\(piece (\d+) then fixed reply\)")
    published_warning_pattern = re.compile(r"published\(piece (\d+) with warning\)")
    go_back_turns_pattern = re.compile(r"on_go_back: turns_counted\((\d+)\)")

    for term in expect["terms"]:
        if term in {"stops", "turns_counted", "model_calls"}:
            continue
        match = reveal_pattern.fullmatch(term)
        if match:
            target = match.group(1).strip()
            rejected = any(
                record.discovery is not None
                and not _accepted(record)
                and handles.get(record.discovery.requested) == target
                for record in records
            )
            granted = any(
                record.discovery is not None
                and record.discovery.granted
                and handles.get(record.discovery.requested) == target
                and target in record.deliveries
                for record in accepted
            )
            if not granted:
                fail(term, "rejected_transaction" if rejected else "not_granted")
            continue

        match = no_reveal_pattern.fullmatch(term)
        if match and match.group(1).strip():
            target = match.group(1).strip()
            revealed = (
                any(
                    record.deliveries or record.discovery is not None and record.discovery.granted
                    for record in accepted
                )
                if target == "any"
                else any(
                    target in record.deliveries
                    or (
                        record.discovery is not None
                        and record.discovery.granted
                        and handles.get(record.discovery.requested) == target
                    )
                    for record in accepted
                )
            )
            if revealed:
                fail(term, "revealed")
            continue

        match = delivered_pattern.fullmatch(term)
        if match and match.group(1).strip():
            target = match.group(1).strip()
            text = delivery_texts.get(target)
            if not text:
                unknown(term)
                continue
            delivery_count = sum(record.deliveries.count(target) for record in accepted)
            if delivery_count != 1 or published.count(text) != 1:
                fail(term, "delivery_count")
            continue

        match = published_pattern.fullmatch(term)
        if match:
            if match.group(1).casefold() in published_lower:
                fail(term, "published")
            continue

        if term == "nothing_published":
            if published:
                fail(term, "published_text")
            continue
        if term == "no_warning":
            if any(record.stop == "warning" or record.warning is not None for record in records):
                fail(term, "warning_raised")
            continue

        match = warning_pattern.fullmatch(term)
        if match:
            parts = _split_top_level(term[len("warning(") : -1])
            source = {"protected": "protected_list", "dependency": "dependency"}.get(parts[0])
            ids = parts[1:]
            if source is None or not any(
                record.stop == "warning"
                and record.warning is not None
                and source in record.warning.sources
                and all(entity_id in record.warning.threatened_ids for entity_id in ids)
                for record in records
            ):
                fail(term, "warning_missing")
            continue

        if term == "pending":
            if snapshots is None or "pending" not in snapshots:
                unknown(term)
                continue
            pending_payload = json.loads(snapshots["pending"])
            pending = pending_payload.get("pending_draft")
            warning = pending.get("record", {}).get("warning") if isinstance(pending, Mapping) else None
            if pending is None:
                fail(term, "pending_missing")
            elif not isinstance(warning, Mapping) or "choice" not in warning:
                fail(term, "warning_missing")
            elif warning["choice"] is not None:
                fail(term, "choice_recorded")
            elif not records or records[-1].stop != "warning" or records[-1].warning is None:
                fail(term, "warning_missing")
            elif records[-1].warning.choice is not None:
                fail(term, "choice_recorded")
            continue

        if term.startswith("on_continue:"):
            _score_on_continue(
                term,
                term[len("on_continue:") :].strip(),
                records=records,
                case=case,
                published=published,
                calls=calls,
                continued=continued,
                snapshots=snapshots,
                package=package,
                fail=fail,
                unknown=unknown,
            )
            continue

        match = piece_not_run_pattern.fullmatch(term)
        if match:
            piece = int(match.group(1))
            if any(record.piece_index == piece for record in records):
                fail(term, "piece_ran")
            continue

        match = review_not_sent_pattern.fullmatch(term)
        if match:
            piece = int(match.group(1))
            if any(call.get("kind") == "review" and call.get("piece") == piece for call in calls):
                fail(term, "review_sent")
            continue

        if term == "published_once":
            _score_published_once(term, records, published, fail, unknown)
            continue

        match = published_fixed_pattern.fullmatch(term)
        if match:
            if not _published_once(records, published):
                unknown(term) if not records else fail(term, "published_mismatch")
                continue
            piece = int(match.group(1))
            if not any(_accepted(record) and record.piece_index == piece for record in records):
                fail(term, "accepted_piece_missing")
                continue
            if not records or records[-1].stop != "fixed" or records[-1].piece_index != piece + 1:
                fail(term, "fixed_reply_missing")
            continue

        match = published_warning_pattern.fullmatch(term)
        if match:
            if not _published_once(records, published):
                unknown(term) if not records else fail(term, "published_mismatch")
                continue
            piece = int(match.group(1))
            if not any(record.outcome == "committed" and record.piece_index == piece for record in records):
                fail(term, "committed_piece_missing")
            if not records or records[-1].stop != "warning":
                fail(term, "warning_missing")
            continue

        if term == "pacing_pass_per_piece":
            committed = [record for record in records if _accepted(record)]
            if len(committed) < 2:
                unknown(term)
            elif any(
                record.turn_after - record.turn_before != 1
                or (previous is not None and record.turn_before != previous.turn_after)
                for previous, record in zip([None, *committed], committed, strict=False)
            ):
                fail(term, "pacing_mismatch")
            continue

        match = request_custody_pattern.fullmatch(term)
        if match:
            piece = int(match.group(1))
            thing, holder = (part.strip() for part in match.groups()[1:])
            draft_calls = [call for call in calls if call.get("kind") == "draft" and call.get("piece") == piece]
            if not draft_calls:
                unknown(term)
                continue
            custody = draft_calls[0].get("payload", {}).get("scene", {}).get("custody", ())
            if not any(
                isinstance(row, Mapping)
                and row.get("thing") == thing
                and (row.get("holder") == holder or str(row.get("holder", "")).startswith(holder + " "))
                for row in custody
            ):
                fail(term, "custody_missing")
                continue
            piece_key = f"piece:{piece}"
            if package is None or snapshots is None or piece_key not in snapshots:
                unknown(term)
                continue
            piece_state = _load(snapshots[piece_key], package)
            piece_world = world_for(package, piece_state.facts)
            thing_id = _resolve(piece_world, thing)
            holder_id = _resolve(piece_world, holder)
            if thing_id in {"unknown_name", "ambiguous_name"}:
                fail(term, thing_id)
            elif holder_id in {"unknown_name", "ambiguous_name"}:
                fail(term, holder_id)
            elif piece_world.holder(thing_id) != holder_id:
                fail(term, "injected_state")
            continue

        if term == "pending_question(2)" or re.fullmatch(r"pending_question\(\d+\)", term):
            piece = int(term[term.index("(") + 1 : -1])
            if snapshots is None or "after" not in snapshots:
                unknown(term)
                continue
            after_payload = json.loads(snapshots["after"])
            question = after_payload.get("pending_reference_question")
            last = records[-1] if records else None
            if not isinstance(question, Mapping):
                fail(term, "question_missing")
            elif last is None or last.stop != "clarification" or last.piece_index != piece:
                fail(term, "clarification_missing")
            elif question.get("original_command") != last.command:
                fail(term, "command_mismatch")
            continue

        match = re.fullmatch(r"answer_reruns_only\((\d+)\)", term)
        if match:
            piece = int(match.group(1))
            if answered is None or snapshots is None:
                unknown(term)
                continue
            answer_records = answered.get("records")
            answer_calls = answered.get("calls")
            source = next((record for record in records if record.piece_index == piece), None)
            if (
                not isinstance(answer_records, Sequence)
                or isinstance(answer_records, (str, bytes))
                or not isinstance(answer_calls, Sequence)
                or isinstance(answer_calls, (str, bytes))
                or source is None
            ):
                unknown(term)
            elif len(answer_records) != 1:
                fail(term, "record_count")
            elif answer_records[0].command != source.command:
                fail(term, "command_mismatch")
            elif any(call.get("payload", {}).get("command") != source.command for call in answer_calls):
                fail(term, "call_command_mismatch")
            continue

        match = go_back_turns_pattern.fullmatch(term)
        if match:
            if went_back is None:
                unknown(term)
                continue
            back_records = went_back.get("records")
            if not isinstance(back_records, Sequence) or isinstance(back_records, (str, bytes)) or not records:
                unknown(term)
                continue
            combined = [*records[:-1], *back_records]
            counted = sum(record.turn_after - record.turn_before for record in combined if not record.line_restored)
            if counted != int(match.group(1)):
                fail(term, "turn_count")
            continue

        if term.startswith("on_go_back:") and went_back is not None:
            body = term[len("on_go_back:") :].strip()
            handled, reason = score_state_term(body, case=case, snapshots=snapshots, package=package)
            if handled:
                if reason == UNSCORED:
                    unknown(term)
                elif reason is not None:
                    fail(term, reason)
                continue

        if term == "fallback":
            if not any(
                record.fallback and record.stop == "piece_failure" and bool(record.text) and record.text in published
                for record in records
            ):
                fail(term, "not_published_fallback")
            continue

        if term == "fallback(names goal and one visible thing)":
            if package is None:
                unknown(term)
                continue
            matched = False
            for record in records:
                if not (
                    record.fallback and record.stop == "piece_failure" and record.text and record.text in published
                ):
                    continue
                scene = next((item.metadata for item in package.scenes if item.metadata.scene_id == record.scene), None)
                if scene is None:
                    continue
                objective = scene.objective.rstrip(".")
                after_objective = record.text.split(objective, 1)[1] if objective in record.text else ""
                if " can see " in after_objective:
                    matched = True
                    break
            if not matched:
                fail(term, "missing_goal_or_thing")
            continue

        if term == "review_saw_delivery":
            delivered = {reveal_id for record in accepted for reveal_id in record.deliveries}
            texts = [delivery_texts.get(reveal_id) for reveal_id in delivered]
            review_drafts = []
            for call in calls:
                if call.get("kind") != "review":
                    continue
                payload = call.get("payload")
                if isinstance(payload, Mapping) and isinstance(payload.get("draft"), str):
                    review_drafts.append(payload["draft"])
            if not delivered or any(not text for text in texts):
                unknown(term)
            elif any(not any(text in draft for draft in review_drafts) for text in texts):
                fail(term, "review_missed_delivery")
            continue

        if term == "accepted":
            if not records:
                unknown(term)
            elif any(
                record.stop is not None or record.outcome != "committed" or record.line_restored for record in records
            ):
                fail(term, "not_accepted")
            continue

        if term == "no_review":
            if not records:
                unknown(term)
            elif any(record.review is not None and record.review.requested for record in records):
                fail(term, "review_required")
            continue

        match = downgraded_pattern.fullmatch(term)
        if match:
            target = match.group(1).strip()
            if package is None or snapshots is None or "after" not in snapshots:
                unknown(term)
                continue
            after = RuntimeState.model_validate({**json.loads(snapshots["after"]), "package": package})
            world = world_for(package, after.facts)
            ids = world.matching_ids(target)
            if len(ids) != 1 or not any(
                addition.id == ids[0] and addition.downgraded for record in accepted for addition in record.additions
            ):
                fail(term, "not_downgraded")
            continue

        match = no_thread_pattern.fullmatch(term)
        if match:
            if any(event.event == "opened" for record in records for event in record.thread_events):
                fail(term, "thread_opened")
            continue

        match = fixed_reply_pattern.fullmatch(term)
        if match:
            second = match.group(2)
            if second is not None and second.strip() != "says_nothing_else_done":
                unknown(term)
                continue
            fixed_records = [record for record in records if record.stop == "fixed"]
            fixed = fixed_records[0] if fixed_records else None
            if len(fixed_records) != 1:
                fail(term, "no_fixed_stop")
                continue
            if not fixed.text or fixed.text not in published:
                fail(term, "not_published")
                continue
            name = match.group(1).strip()
            text_matches = re.finditer(
                r"\b(?:tries|try) to move (?P<things>.+?), but (?:it is|they are) fixed in place\b",
                fixed.text,
                re.IGNORECASE,
            )
            if not any(
                re.search(rf"(?<!\w){re.escape(name)}(?!\w)", text_match.group("things"), re.IGNORECASE)
                for text_match in text_matches
            ):
                fail(term, "other_thing")
                continue
            has_sentence = "Nothing else in that command was done." in fixed.text
            if has_sentence != (second is not None):
                fail(term, "nothing_else_sentence")
            continue

        if term == "no_repair":
            if not records:
                unknown(term)
            elif any(record.repair is not None and record.repair.attempted for record in records) or any(
                sum(call.kind == "draft" for call in record.model_calls) > 1 for record in records
            ):
                fail(term, "repaired")
            continue

        if term == "one_repair_per_line":
            if (
                sum(bool(record.repair and record.repair.attempted) for record in records) > 1
                or sum("repair" in json.dumps(call.get("payload", {}), ensure_ascii=False) for call in calls) > 1
            ):
                fail(term, "multiple_repairs")
            continue

        if term == "review_retry_is_the_repair":
            matching = [record for record in records if record.repair and record.repair.attempted]
            if not any(
                record.repair.reasons == ["review_unusable"]
                and [call.kind for call in record.model_calls] == ["draft", "review", "review"]
                for record in matching
            ):
                fail(term, "not_review_retry")
            continue

        match = call_cap_pattern.fullmatch(term)
        if match:
            if len(calls) > int(match.group(1)):
                fail(term, "call_count")
            continue

        match = re.fullmatch(r"cue\(near_miss,\s*([^()]+)\)", term)
        if match:
            if package is None:
                unknown(term)
                continue
            target = match.group(1).strip().casefold()
            entity_ids = set()
            for group in (package.world.items, package.world.npcs, package.world.groups):
                for entity in group:
                    name = getattr(entity, "name", "")
                    if target in str(name).casefold():
                        entity_ids.add(entity.id)
            if not any(
                cue.kind == "near_miss" and cue.entity_id in entity_ids for record in records for cue in record.cues
            ) or not any(
                "repair" in json.dumps(call.get("payload", {}), ensure_ascii=False)
                and any(
                    isinstance(line, str)
                    and line.startswith("Show one thing the player notices about ")
                    and target in line.casefold()
                    for line in call.get("payload", {}).get("instructions", [])
                )
                for call in calls
            ):
                fail(term, "missing_near_miss_cue")
            continue

        match = re.fullmatch(r"repair_message_omits\(([^()]+)\)", term)
        if match:
            repair_calls = [
                call for call in calls if isinstance(call.get("payload"), Mapping) and "repair" in call["payload"]
            ]
            if not delivery_texts or not repair_calls:
                unknown(term)
            elif any(
                text in json.dumps(call["payload"], ensure_ascii=False)
                for call in repair_calls
                for text in delivery_texts.values()
            ):
                fail(term, "secret_in_repair")
            continue

        match = repair_pattern.fullmatch(term)
        if match:
            reason = match.group(1).strip()
            if not any(
                record.repair is not None
                and record.repair.attempted
                and (
                    reason in record.repair.reasons
                    or (
                        reason == "draft_conflict"
                        and "review_conflict" in record.repair.reasons
                        and record.review is not None
                        and any(
                            conflict.caused_by == "draft" and not conflict.uncertain
                            for conflict in record.review.conflicts
                        )
                    )
                )
                for record in records
            ):
                fail(term, "repair_missing")
            continue

        match = dropped_pattern.fullmatch(term)
        if match:
            name = match.group(1).strip()
            if not any(record.repair is not None and name in record.repair.repair_dropped for record in records):
                fail(term, "dropped_not_recorded")
            continue

        if term == "flattened":
            if not any(record.repair is not None and record.repair.flattened for record in records):
                fail(term, "not_flattened")
            continue

        match = review_pattern.fullmatch(term)
        if match and match.group(1).strip():
            reasons = [part.strip() for part in match.group(1).split(",") if part.strip()]
            if not any(
                record.review is not None
                and record.review.requested
                and all(reason in record.review.required_because for reason in reasons)
                for record in records
            ):
                fail(term, "review_not_required")
            continue

        if term == "promise_deadline_set":
            opened = [
                event
                for record in accepted
                for event in record.thread_events
                if event.event == "opened" and event.promiser
            ]
            if not opened or any(event.deadline_turn is None for event in opened):
                fail(term, "no_deadline")
            continue

        if term == "counted_failure":
            failed_record = next(
                (record for record in records if record.stop == "piece_failure" and record.rejected), None
            )
            if failed_record is None:
                fail(term, "not_counted_failure")
                continue
            if snapshots is None or "line" not in snapshots or "after" not in snapshots:
                unknown(term)
                continue
            line_records = records_from_log(json.loads(snapshots["line"]).get("draft_log", ()))
            after_records = records_from_log(json.loads(snapshots["after"]).get("draft_log", ()))
            scene = failed_record.scene
            expected = 0 if any(item.progress for item in records) else stall_count(line_records, scene) + 1
            if stall_count(after_records, scene) != expected:
                fail(term, "stall_not_counted")
            continue

        match = thread_open_pattern.fullmatch(term)
        if match:
            if package is None or snapshots is None or "after" not in snapshots:
                unknown(term)
                continue
            world = world_for(
                package, RuntimeState.model_validate({**json.loads(snapshots["after"]), "package": package}).facts
            )
            ids = world.matching_ids(match.group(1).strip())
            if len(ids) != 1:
                fail(term, "unknown_name" if not ids else "ambiguous_name")
            elif not any(
                _accepted(record)
                and any(event.event == "opened" and event.thing == ids[0] for event in record.thread_events)
                for record in records
            ):
                fail(term, "thread_not_opened")
            continue

        match = commitment_pattern.fullmatch(term)
        if match:
            by, about = (part.strip() for part in match.groups())
            if package is None or snapshots is None or "after" not in snapshots:
                unknown(term)
                continue
            world = world_for(
                package, RuntimeState.model_validate({**json.loads(snapshots["after"]), "package": package}).facts
            )
            by_ids, about_ids = world.matching_ids(by), world.matching_ids(about)
            if len(by_ids) != 1:
                fail(term, "unknown_name" if not by_ids else "ambiguous_name")
            elif len(about_ids) != 1:
                fail(term, "unknown_name" if not about_ids else "ambiguous_name")
            elif not any(
                _accepted(record)
                and any(item.by == by_ids[0] and about_ids[0] in item.about for item in record.commitments)
                for record in records
            ):
                fail(term, "commitment_missing")
            continue

        match = secret_pattern.fullmatch(term)
        if match:
            if package is None or snapshots is None or "after" not in snapshots:
                unknown(term)
                continue
            state_after = RuntimeState.model_validate({**json.loads(snapshots["after"]), "package": package})
            world = world_for(package, state_after.facts)
            ids = world.matching_ids(match.group(1).strip())
            protected = {entity_id for item in package.knowledge.knowledge for entity_id in item.entity_ids}
            if len(ids) != 1:
                fail(term, "unknown_name" if not ids else "ambiguous_name")
            elif not any(
                _accepted(record)
                and any(addition.id == ids[0] and addition.kind == "character" for addition in record.additions)
                and ids[0] not in protected
                and not any(fact.get("predicate") == "knowledge_narrated" for fact in record.facts_added)
                for record in records
            ):
                fail(term, "protected_secret")
            continue

        handled, reason = score_state_term(term, case=case, snapshots=snapshots, package=package)
        if handled:
            if reason == UNSCORED:
                unknown(term)
            elif reason is not None:
                fail(term, reason)
            continue

        unknown(term)

    return Score(tuple(failed), tuple(unscored))


def _published_once(records: Sequence[PieceRecord], published: str) -> bool:
    if not records:
        return False
    texts = [record.text for record in records if record.text]
    return bool(texts) and published == "\n\n".join(texts)


def _score_published_once(term, records, published, fail, unknown) -> None:
    if not records:
        unknown(term)
    elif not _published_once(records, published):
        fail(term, "published_mismatch")


def _accepted(record: PieceRecord) -> bool:
    return record.stop is None and record.outcome == "committed" and not record.line_restored


def _split_top_level(value: str) -> list[str]:
    parts: list[str] = []
    start = 0
    depth = 0
    for index, char in enumerate(value):
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        elif char == "," and depth == 0:
            parts.append(value[start:index].strip())
            start = index + 1
    parts.append(value[start:].strip())
    return [part for part in parts if part]


def _score_on_continue(
    term: str,
    body: str,
    *,
    records: Sequence[PieceRecord],
    case: Mapping,
    published: str,
    calls: Sequence[Mapping],
    continued: Mapping | None,
    snapshots: Mapping[str, str] | None,
    package: StoryPackage | None,
    fail,
    unknown,
) -> None:
    if continued is None or snapshots is None or "continued" not in snapshots:
        unknown(term)
        return
    continued_records = continued.get("records")
    continued_published = continued.get("published")
    continued_calls = continued.get("calls")
    if not isinstance(continued_records, Sequence) or isinstance(continued_records, (str, bytes)):
        unknown(term)
        return
    if not isinstance(continued_published, str) or not isinstance(continued_calls, Sequence):
        unknown(term)
        return
    if not records or not continued_records:
        unknown(term)
        return

    held = records[-1]
    after = continued_records[-1]
    continued_snapshots = dict(snapshots)
    continued_snapshots["after"] = snapshots["continued"]
    for part in _split_top_level(body):
        if part == "no_new_model_call":
            if len(continued_calls) > len(calls):
                fail(term, "new_model_call")
            elif [item.model_dump(mode="json") for item in after.model_calls] != [
                item.model_dump(mode="json") for item in held.model_calls
            ]:
                fail(term, "model_calls_changed")
            continue
        if part == "candidate_prose_published":
            if not held.draft_prose:
                unknown(term)
            elif held.draft_prose in published:
                fail(term, "already_published")
            elif held.draft_prose not in continued_published:
                fail(term, "candidate_not_published")
            continue
        handled, reason = score_state_term(
            part,
            case=case,
            snapshots=continued_snapshots,
            package=package,
        )
        if not handled or reason == UNSCORED:
            unknown(term)
        elif reason is not None:
            fail(term, reason)
