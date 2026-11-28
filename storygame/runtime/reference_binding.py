"""Typed, validated proposals for binding a recent line to a player command."""

from __future__ import annotations

import re
from dataclasses import dataclass

from storygame.runtime.knowledge import _entity_surface_forms, entity_is_protected, knowledge_guards_for
from storygame.runtime.recent_cue import (
    _PERSONAL_PRONOUNS,
    EvidenceRecord,
    _character_words,
    _content_words,
    _entities,
    collect_recent_evidence,
)
from storygame.runtime.reference_resolution import _noun_matches, _whole_form_pattern
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import display_name, world_for

MAX_EVIDENCE_RECORDS = 6
MAX_TARGETS = 12


@dataclass(frozen=True)
class ReferenceTarget:
    handle: str
    entity_id: str
    name: str


@dataclass(frozen=True)
class ReferenceRequest:
    command: str
    turn_index: int
    scene_entered_at_turn: int
    scene_id: str
    evidence: tuple[tuple[str, EvidenceRecord], ...]
    targets: tuple[ReferenceTarget, ...]
    supports: tuple[tuple[str, tuple[str, ...]], ...]
    explicit_spans: tuple[tuple[int, int, str], ...]
    explicit_entity_ids: frozenset[str]
    character_words: frozenset[str]


@dataclass(frozen=True)
class ReferenceBinding:
    entity_id: str
    name: str
    source_id: str


@dataclass(frozen=True)
class ReferenceDecision:
    status: str
    command: str
    turn_index: int
    scene_entered_at_turn: int
    scene_id: str
    expression: str | None = None
    bindings: tuple[ReferenceBinding, ...] = ()
    rejection: str | None = None


REFERENCE_RULES = (
    "There is one more job. EARLIER lists lines the player read on the last turn. After each line's code, it names the "
    "codes from TARGETS that the line is about. Add one more key, reference, to your JSON. Decide whether some words "
    "in COMMAND stand for one of the TARGETS because of what a line in EARLIER said about it. Judge what the words "
    "point to. Sharing a word or a topic with a line is not enough. A line can mention many things, and a word in "
    "COMMAND may mean one of those other things instead of a target. A command may use a target without any of its "
    "words meaning that target. If the words in COMMAND already name the thing they mean, or no words in COMMAND "
    'point to a target, give {"status": "none"}. If one target is clearly meant, give {"status": "resolved", '
    '"words": "words copied from COMMAND", "target": "T1", "line": "E1"}. If the same words could '
    'mean two or more targets, give {"status": "ambiguous", "words": "words copied from COMMAND", '
    '"choices": [{"target": "T1", "line": "E1"}, {"target": "T2", "line": "E1"}]}. A choice '
    "must use a line that is about its target. Do not guess between targets."
)


def _world_entity_ids(state: RuntimeState) -> frozenset[str]:
    return frozenset(entity.id for entity in _entities(state))


def _character_ids(state: RuntimeState) -> frozenset[str]:
    return frozenset(entity.id for entity in state.package.world.npcs)


def _ordered_ids(*groups: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(item for group in groups for item in group))


def _explicit_names(state: RuntimeState, command: str) -> tuple[tuple[tuple[int, int, str], ...], frozenset[str]]:
    character_ids = _character_ids(state)
    spans: list[tuple[int, int, str]] = []
    entity_ids: set[str] = set()
    for entity in _entities(state):
        for form in _entity_surface_forms(entity):
            for match in _whole_form_pattern(form).finditer(command):
                entity_ids.add(entity.id)
                if entity.id not in character_ids:
                    spans.append((match.start(), match.end(), entity.id))
    for match in _noun_matches(state, command):
        entity_ids.update(match.entity_ids)
        if len(match.entity_ids) == 1 and match.entity_ids[0] not in character_ids:
            spans.append((match.start, match.end, match.entity_ids[0]))
    return tuple(sorted(set(spans))), frozenset(entity_ids)


def build_reference_request(state: RuntimeState, command: str) -> ReferenceRequest | None:
    evidence_records = collect_recent_evidence(state)
    if not evidence_records:
        return None

    guards = knowledge_guards_for(state)
    world_ids = _world_entity_ids(state)
    protagonist_id = state.package.world.protagonist_id
    world = world_for(state.package, state.facts)
    kept: list[tuple[EvidenceRecord, tuple[str, ...]]] = []
    for record in evidence_records:
        possible = _ordered_ids(record.entity_ids, record.reach_entity_ids)
        possible = tuple(
            entity_id
            for entity_id in possible
            if entity_id != protagonist_id
            and entity_id in world_ids
            and not entity_is_protected(state, entity_id, guards=guards)
        )
        if possible:
            kept.append((record, possible))
    if not kept or len(kept) > MAX_EVIDENCE_RECORDS:
        return None

    target_ids = _ordered_ids(*(possible for _record, possible in kept))
    if len(target_ids) > MAX_TARGETS:
        return None
    target_handles = {entity_id: f"T{index}" for index, entity_id in enumerate(target_ids, 1)}
    targets = tuple(
        ReferenceTarget(
            handle=target_handles[entity_id],
            entity_id=entity_id,
            name=display_name(state.package, state.facts, world, entity_id),
        )
        for entity_id in target_ids
    )
    evidence = tuple((f"E{index}", record) for index, (record, _possible) in enumerate(kept, 1))
    supports = tuple(
        (
            evidence_handle,
            tuple(target_handles[entity_id] for entity_id in possible),
        )
        for (evidence_handle, _record), (_kept_record, possible) in zip(evidence, kept, strict=True)
    )
    explicit_spans, explicit_entity_ids = _explicit_names(state, command)
    return ReferenceRequest(
        command=command,
        turn_index=state.turn_index,
        scene_entered_at_turn=state.scene_entered_at_turn,
        scene_id=state.current_scene_id,
        evidence=evidence,
        targets=targets,
        supports=supports,
        explicit_spans=explicit_spans,
        explicit_entity_ids=explicit_entity_ids,
        character_words=_character_words(state),
    )


def reference_prompt_section(request: ReferenceRequest) -> str:
    lines = ["EARLIER:"]
    support_map = dict(request.supports)
    for handle, record in request.evidence:
        handles = ", ".join(support_map.get(handle, ()))
        lines.append(f"- {handle} (about {handles}): {record.text}")
    lines.extend(("", "TARGETS:"))
    lines.extend(f"- {target.handle}: {target.name}" for target in request.targets)
    return "\n".join(lines)


def _decision(request: ReferenceRequest, status: str, **kwargs) -> ReferenceDecision:
    return ReferenceDecision(
        status=status,
        command=request.command,
        turn_index=request.turn_index,
        scene_entered_at_turn=request.scene_entered_at_turn,
        scene_id=request.scene_id,
        **kwargs,
    )


def _refusal(request: ReferenceRequest, rejection: str) -> ReferenceDecision:
    return _decision(request, "none", rejection=rejection)


def _has_value(value: object) -> bool:
    return value not in ("", [], {}, None)


def _word_spans(command: str, words: str) -> tuple[tuple[int, int], ...]:
    pieces = tuple(piece for piece in re.split(r"\s+", words.strip()) if piece)
    if not pieces:
        return ()
    pattern = re.compile(r"(?<!\w)" + r"\s+".join(re.escape(piece) for piece in pieces) + r"(?!\w)", re.IGNORECASE)
    return tuple((match.start(), match.end()) for match in pattern.finditer(command))


def _overlaps_explicit(request: ReferenceRequest, start: int, end: int) -> bool:
    return any(start < span_end and end > span_start for span_start, span_end, _entity_id in request.explicit_spans)


def _has_descriptive_words(request: ReferenceRequest, words: str) -> bool:
    return bool(_content_words(words) - request.character_words - _PERSONAL_PRONOUNS)


def _shape_error(proposal: object) -> str | None:
    if not isinstance(proposal, dict):
        return "malformed"
    status = proposal.get("status")
    if not isinstance(status, str) or status not in {"resolved", "none", "ambiguous"}:
        return "malformed"
    if status == "none":
        if any(_has_value(value) for key, value in proposal.items() if key != "status"):
            return "contradictory"
        return None
    required = ("words", "target", "line") if status == "resolved" else ("words", "choices")
    if any(key not in proposal for key in required):
        return "malformed"
    if status == "resolved":
        if any(not isinstance(proposal.get(key), str) for key in required):
            return "malformed"
        if any(_has_value(value) for key, value in proposal.items() if key not in {"status", *required}):
            return "contradictory"
    else:
        if not isinstance(proposal.get("words"), str) or not isinstance(proposal.get("choices"), (list, tuple)):
            return "malformed"
        if any(_has_value(value) for key, value in proposal.items() if key not in {"status", *required}):
            return "contradictory"
        for choice in proposal["choices"]:
            if (
                not isinstance(choice, dict)
                or not isinstance(choice.get("target"), str)
                or not isinstance(choice.get("line"), str)
            ):
                return "malformed"
            if any(_has_value(value) for key, value in choice.items() if key not in {"target", "line"}):
                return "contradictory"
        if len({choice["target"] for choice in proposal["choices"]}) < 2:
            return "contradictory"
    return None


def _handle_maps(
    request: ReferenceRequest,
) -> tuple[dict[str, ReferenceTarget], dict[str, EvidenceRecord], dict[str, tuple[str, ...]]]:
    targets = {target.handle: target for target in request.targets}
    evidence = dict(request.evidence)
    supports = dict(request.supports)
    return targets, evidence, supports


def _binding(target: ReferenceTarget, line: str, evidence: dict[str, EvidenceRecord]) -> ReferenceBinding:
    return ReferenceBinding(entity_id=target.entity_id, name=target.name, source_id=evidence[line].source_id)


def validate_reference_reply(request: ReferenceRequest, proposal: object) -> ReferenceDecision:
    if proposal is None:
        return _refusal(request, "missing_reference")
    shape_error = _shape_error(proposal)
    if shape_error is not None:
        return _refusal(request, shape_error)
    if proposal["status"] == "none":
        return _decision(request, "none")

    words = proposal["words"]
    spans = _word_spans(request.command, words)
    if not spans:
        return _refusal(request, "unknown_words")
    if all(_overlaps_explicit(request, start, end) for start, end in spans):
        return _refusal(request, "explicit_target")
    if not _has_descriptive_words(request, words):
        return _refusal(request, "no_descriptive_words")

    targets, evidence, supports = _handle_maps(request)
    choices = (
        [(proposal["target"], proposal["line"])]
        if proposal["status"] == "resolved"
        else [(choice["target"], choice["line"]) for choice in proposal["choices"]]
    )
    for target_handle, line_handle in choices:
        if target_handle not in targets:
            return _refusal(request, "unknown_target")
        if line_handle not in evidence:
            return _refusal(request, "unknown_line")
        if target_handle not in supports.get(line_handle, ()):
            return _refusal(request, "unsupported_target")
        if targets[target_handle].entity_id in request.explicit_entity_ids:
            return _refusal(request, "target_already_named")

    expression_start, expression_end = next(span for span in spans if not _overlaps_explicit(request, *span))
    expression = request.command[expression_start:expression_end]
    if proposal["status"] == "resolved":
        target_handle, line_handle = choices[0]
        return _decision(
            request,
            "resolved",
            expression=expression,
            bindings=(_binding(targets[target_handle], line_handle, evidence),),
        )
    bindings = []
    seen_targets: set[str] = set()
    for target_handle, line_handle in choices:
        if target_handle in seen_targets:
            continue
        seen_targets.add(target_handle)
        bindings.append(_binding(targets[target_handle], line_handle, evidence))
    return _decision(request, "ambiguous", expression=expression, bindings=tuple(bindings))


def choose_reference(request: ReferenceRequest, entity_id: str) -> ReferenceDecision:
    target = next((target for target in request.targets if target.entity_id == entity_id), None)
    if target is None:
        return _refusal(request, "unknown_target")
    evidence = dict(request.evidence)
    for line_handle, supported in request.supports:
        if target.handle in supported:
            return _decision(
                request,
                "resolved",
                bindings=(_binding(target, line_handle, evidence),),
            )
    return _refusal(request, "unknown_target")


def unresolved_reference(state: RuntimeState, command: str, rejection: str | None = None) -> ReferenceDecision:
    return ReferenceDecision(
        status="none",
        command=command,
        turn_index=state.turn_index,
        scene_entered_at_turn=state.scene_entered_at_turn,
        scene_id=state.current_scene_id,
        rejection=rejection,
    )


def decision_applies(state: RuntimeState, command: str, decision: ReferenceDecision | None) -> bool:
    if decision is None:
        return False
    if (
        decision.command != command
        or decision.turn_index != state.turn_index
        or decision.scene_entered_at_turn != state.scene_entered_at_turn
        or decision.scene_id != state.current_scene_id
    ):
        return False
    guards = knowledge_guards_for(state)
    return not any(entity_is_protected(state, binding.entity_id, guards=guards) for binding in decision.bindings)


def resolved_referent(state: RuntimeState, command: str, decision: ReferenceDecision | None) -> str:
    if decision is None or decision.status != "resolved" or not decision_applies(state, command, decision):
        return ""
    return decision.bindings[0].name if len(decision.bindings) == 1 else ""
