"""Deterministic pre-commit checks for provider-authored narration."""

from __future__ import annotations

import re
from collections.abc import Sequence
from functools import lru_cache

from worldkeeper import WorldSchema

from storygame.runtime.contracts import NarrationSegment, ResolvedTurnProposal
from storygame.runtime.knowledge import KnowledgeProjector, TurnKnowledgeContext, knowledge_guards_for
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import ProposalValidationError
from storygame.runtime.world_model import world_schema_for
from storygame.story_package.loader import guarded_narration_terms

_WORD_BOUNDARY = r"(?<!\w){form}(?!\w)"


@lru_cache(maxsize=4096)
def _word_boundary_pattern(form: str) -> re.Pattern[str]:
    return re.compile(_WORD_BOUNDARY.format(form=re.escape(form)))


@lru_cache(maxsize=4096)
def _optional_plural_pattern(form: str) -> re.Pattern[str]:
    words = form.split()
    pattern = r"(?<!\w)" + r"\s+".join(re.escape(word) for word in words[:-1])
    if pattern:
        pattern += r"\s+"
    pattern += re.escape(words[-1]) + r"s?(?!\w)"
    return re.compile(pattern)


class NarrationSafetyValidator:
    """Reject prose that outruns the cloned, audience-scoped candidate state."""

    def validate(
        self,
        state: RuntimeState,
        candidate_state: RuntimeState,
        proposal: ResolvedTurnProposal,
        projector: KnowledgeProjector,
        player_input: str,
        *,
        listed_names: Sequence[str] = (),
    ) -> TurnKnowledgeContext:
        post_projection = projector.project(candidate_state, PLAYER_AUDIENCE, player_input)
        self._validate_selection_backing(state, proposal)
        schema = world_schema_for(state.package)
        self._validate_segments(
            state,
            candidate_state,
            proposal.segments,
            post_projection,
            projector,
            player_input,
            schema,
            listed_names=listed_names,
        )
        return post_projection

    def _validate_selection_backing(self, state: RuntimeState, proposal: ResolvedTurnProposal) -> None:
        selected = tuple(proposal.selected_knowledge_ids)
        if not selected:
            if proposal.events:
                raise ProposalValidationError(
                    "an event must be backed by the selected knowledge", code="selection_source_mismatch"
                )
            return
        if len(proposal.events) != 1:
            raise ProposalValidationError(
                "selected knowledge must resolve to one package source", code="selection_source_mismatch"
            )
        event = proposal.events[0]
        if event.knowledge_ids != selected:
            raise ProposalValidationError(
                "resolved event does not match the selected knowledge", code="selection_source_mismatch"
            )
        source_key = f"storylet:{event.event_id}:{event.realization_id}"
        source_ids = state.package.knowledge_indexes.source_to_knowledge.get(source_key, ())
        if not source_ids or selected[0] not in source_ids:
            raise ProposalValidationError(
                "resolved event source does not match the selected knowledge", code="selection_source_mismatch"
            )
        expected = tuple(
            sorted(
                (operation.op, operation.fact_id, self._normalize(str(operation.value)))
                for knowledge_id in source_ids
                for operation in state.package.knowledge_indexes.by_id[knowledge_id].establishes
            )
        )
        actual = tuple(
            sorted(
                (operation.operation, operation.fact.predicate, self._normalize(str(operation.fact.value)))
                for operation in event.operations
            )
        )
        if actual != expected:
            raise ProposalValidationError(
                "resolved event effects do not match the package source", code="selection_source_mismatch"
            )

    def _validate_segments(
        self,
        state: RuntimeState,
        candidate_state: RuntimeState,
        segments: tuple[NarrationSegment, ...],
        post_projection: TurnKnowledgeContext,
        projector: KnowledgeProjector,
        player_input: str,
        schema: WorldSchema,
        *,
        listed_names: Sequence[str] = (),
    ) -> None:
        indexes = state.package.knowledge_indexes
        allowed_knowledge = {item.id for item in post_projection.committed_knowledge}
        allowed_entities = set(post_projection.established_entity_ids)
        scene = next(
            item for item in state.package.scenes if item.metadata.scene_id == candidate_state.current_scene_id
        )
        allowed_entities.update(self._scene_entity_ids(state.package, scene, schema))
        allowed_entities.update(self._entered_scene_entity_ids(state.package, candidate_state, schema))
        npc_ids = {npc.id for npc in state.package.world.npcs}
        known_terms = guarded_narration_terms(indexes)
        handoff_terms = {
            term.casefold()
            for delivery in state.package.deliveries
            if delivery.fact_id in candidate_state.staged_handoff_fact_ids
            for group in delivery.must_convey
            for term in group
            if len(term.split()) > 1
        }
        guards = knowledge_guards_for(candidate_state)
        earned_ids = guards.earned_ids
        earned_entity_ids = {
            entity_id for knowledge_id in earned_ids for entity_id in indexes.by_id[knowledge_id].entity_ids
        }
        nameable_entity_ids = allowed_entities | earned_entity_ids
        location_ids = {location.id for location in state.package.world.locations}
        for entity_id in tuple(nameable_entity_ids):
            if entity_id in location_ids:
                nameable_entity_ids.update(schema.area_ancestors(entity_id))
        fixed_entity_ids = {item.id for item in state.package.world.items if item.fixed is True}
        available_entity_ids = nameable_entity_ids & fixed_entity_ids
        nameable_npc_ids = nameable_entity_ids & npc_ids
        true_fact_ids = guards.true_fact_ids
        earned_protected_terms = {
            form
            for form in indexes.protected_terms
            if any(
                self._contains(indexes.by_id[knowledge_id].statement.casefold(), form) for knowledge_id in earned_ids
            )
            or any(
                delivery.fact_id in true_fact_ids
                and (
                    any(self._contains(phrase.casefold(), form) for group in delivery.must_convey for phrase in group)
                    or self._contains(delivery.fallback_text.casefold(), form)
                    or (delivery.nudge_text is not None and self._contains(delivery.nudge_text.casefold(), form))
                )
                for delivery in state.package.deliveries
            )
        }
        staged_handoff_deliveries = tuple(
            delivery
            for delivery in state.package.deliveries
            if delivery.fact_id in candidate_state.staged_handoff_fact_ids
            and delivery.scene_id == candidate_state.current_scene_id
        )
        handoff_text = " ".join(
            text
            for delivery in staged_handoff_deliveries
            for text in (delivery.fallback_text, delivery.nudge_text)
            if text is not None
        ).casefold()
        projected_beat_text = self._projected_beat_text(state)
        scene_frame = next(
            frame
            for frame in state.package.knowledge.scene_frames
            if frame.scene_id == candidate_state.current_scene_id
        )
        authored_scene_text = f"{scene_frame.situation} {projected_beat_text}"
        authored_complication = (
            self._normalize(state.last_turn_delivery.complication_text)
            if state.last_turn_delivery.complication_verbatim and state.last_turn_delivery.complication_text
            else None
        )
        normalized_player_input = self._normalize(player_input)
        for segment in segments:
            if authored_complication and self._normalize(segment.text) == authored_complication:
                continue
            grounding = set(segment.grounding_ids)
            unknown = grounding - set(indexes.by_id)
            if unknown:
                raise ProposalValidationError(
                    "segment grounding names unknown knowledge", code="unknown_grounding_reference"
                )
            invisible = grounding - allowed_knowledge
            if invisible:
                raise ProposalValidationError(
                    "segment grounding is not visible in the post-candidate projection",
                    code="invisible_grounding_reference",
                )
            if segment.kind == "dialogue" and segment.speaker_id is None:
                raise ProposalValidationError("dialogue segments require a speaker", code="dialogue_speaker_missing")
            if segment.speaker_id is not None:
                if segment.speaker_id not in npc_ids:
                    raise ProposalValidationError("dialogue names an unknown speaker", code="unknown_dialogue_speaker")
                speaker_projection = projector.project(candidate_state, segment.speaker_id, player_input)
                sayable = {item.id for item in speaker_projection.sayable_knowledge}
                if grounding - sayable:
                    raise ProposalValidationError(
                        "dialogue grounding is not sayable by its speaker",
                        code="dialogue_grounding_not_sayable",
                    )

            text = self._normalize(segment.text)
            for form, entity_ids in indexes.entity_alias_to_entities.items():
                if not self._contains(text, form):
                    continue
                entity_set = set(entity_ids)
                if any(self._contains(listed, form) for listed in listed_names):
                    continue
                if entity_set & location_ids and self._contains_optional_plural(authored_scene_text, form):
                    continue
                statement_covers_entity = any(
                    grounding_id in indexes.by_id
                    and any(
                        self._contains(indexes.by_id[grounding_id].statement.casefold(), entity_form)
                        for entity_form in (form,)
                    )
                    for grounding_id in grounding
                )
                if (
                    not entity_set & nameable_entity_ids
                    and not statement_covers_entity
                    and not self._contains(handoff_text, form)
                ):
                    raise ProposalValidationError(
                        f"narration mentions an unavailable entity '{form}'",
                        code="narration_known_term_leak",
                        term=form,
                    )

            for form in known_terms:
                if not self._contains(text, form):
                    continue
                if any(self._contains(listed, form) for listed in listed_names):
                    continue
                if available_entity_ids & set(indexes.entity_alias_to_entities.get(self._normalize(form), ())):
                    continue
                if nameable_npc_ids & set(indexes.entity_alias_to_entities.get(self._normalize(form), ())):
                    continue
                if any(
                    nameable_npc_ids & set(entity_ids) and self._contains(alias, form)
                    for alias, entity_ids in indexes.entity_alias_to_entities.items()
                ):
                    continue
                knowledge_ids = set(indexes.leak_term_to_knowledge.get(form, ()))
                if (
                    self._contains(handoff_text, form)
                    or any(self._contains(handoff_form, form) for handoff_form in handoff_terms)
                    or not guards.unearned(knowledge_ids)
                ):
                    continue
                statement_covers_term = any(
                    grounding_id in indexes.by_id
                    and self._contains(indexes.by_id[grounding_id].statement.casefold(), form)
                    for grounding_id in grounding
                )
                if not knowledge_ids & allowed_knowledge:
                    if statement_covers_term:
                        continue
                    if self._contains(projected_beat_text, form):
                        continue
                    if self._contains(normalized_player_input, form) or self._contains_optional_plural(
                        normalized_player_input, form
                    ):
                        continue
                    raise ProposalValidationError(
                        f"narration mentions unavailable knowledge '{form}'",
                        code="narration_known_term_leak",
                        term=form,
                    )
                if not knowledge_ids & grounding and not statement_covers_term:
                    raise ProposalValidationError(
                        f"narration does not ground the knowledge term '{form}'",
                        code="uncited_knowledge",
                    )

            for form in indexes.protected_terms:
                if self._contains(text, form):
                    knowledge_ids = set(indexes.term_to_knowledge.get(form, ()))
                    statement_covers_term = any(
                        grounding_id in indexes.by_id
                        and self._contains(indexes.by_id[grounding_id].statement.casefold(), form)
                        for grounding_id in grounding
                    )
                    if (
                        (not knowledge_ids or not knowledge_ids & grounding)
                        and not statement_covers_term
                        and not self._contains(handoff_text, form)
                        and guards.unearned(knowledge_ids)
                        and form not in earned_protected_terms
                    ):
                        raise ProposalValidationError(
                            f"narration mentions protected knowledge '{form}'",
                            code="protected_narration_leak",
                        )

            for form, guard_ids in indexes.disclosure_guards.items():
                if self._contains(text, form) and not (
                    self._contains(handoff_text, form) or not guards.disclosure_locked(guard_ids)
                ):
                    raise ProposalValidationError(
                        f"narration mentions guarded term '{form}'", code="disclosure_guard_leak"
                    )

    @staticmethod
    def _contains(text: str, form: str) -> bool:
        normalized_text = NarrationSafetyValidator._normalize(text)
        normalized_form = NarrationSafetyValidator._normalize(form)
        return bool(_word_boundary_pattern(normalized_form).search(normalized_text))

    @classmethod
    def _all_occurrences_within_listed_names(cls, text: str, form: str, listed_names: Sequence[str]) -> bool:
        normalized_text = cls._normalize(text)
        normalized_form = cls._normalize(form)
        term_occurrences = tuple(_word_boundary_pattern(normalized_form).finditer(normalized_text))
        if not term_occurrences:
            return False
        name_occurrences = tuple(
            match
            for name in listed_names
            if isinstance(name, str) and (normalized_name := cls._normalize(name))
            for match in _word_boundary_pattern(normalized_name).finditer(normalized_text)
        )
        return bool(name_occurrences) and all(
            any(name.start() <= term.start() and term.end() <= name.end() for name in name_occurrences)
            for term in term_occurrences
        )

    @staticmethod
    def _contains_optional_plural(text: str, form: str) -> bool:
        normalized_text = NarrationSafetyValidator._normalize(text)
        normalized_form = NarrationSafetyValidator._normalize(form)
        words = normalized_form.split()
        if not words:
            return False
        return bool(_optional_plural_pattern(normalized_form).search(normalized_text))

    @staticmethod
    def _normalize(value: str) -> str:
        return " ".join(value.casefold().split())

    @staticmethod
    def _projected_beat_text(state: RuntimeState) -> str:
        """Return only the prose and details of beats sent on this turn."""

        projected = set(state.last_turn_delivery.beats_projected)
        return " ".join(
            " ".join((beat.prose, *beat.details))
            for scene in state.package.scenes
            for anchor, beat in scene.beats.items()
            if anchor in projected
        )

    @staticmethod
    def _entered_scene_entity_ids(package: object, state: RuntimeState, schema: WorldSchema) -> set[str]:
        """Allow what earlier scenes could name, once the player has entered them.

        A thing the player has already met is not a spoiler. The scene-entry
        fact is the runtime's record that a scene was entered.
        """

        entity_ids: set[str] = set()
        for scene in package.scenes:
            entry_fact = f"scene_{scene.metadata.scene_id.lower()}_entry_known"
            if any(str(fact.value).lower() == "true" for fact in state.facts.matching(entry_fact)):
                entity_ids.update(NarrationSafetyValidator._scene_entity_ids(package, scene, schema))
        return entity_ids

    @staticmethod
    def _scene_entity_ids(package: object, scene: object, schema: WorldSchema | None = None) -> set[str]:
        """Return entities that the current scene may name."""

        if schema is None:
            schema = world_schema_for(package)
        metadata = scene.metadata
        entity_ids = {metadata.location_id, *metadata.participant_ids, *metadata.item_ids}
        entity_ids.update(schema.related_areas(metadata.location_id))
        participant_ids = set(metadata.participant_ids)
        for location in package.world.locations:
            if location.owner in participant_ids:
                entity_ids.update(schema.related_areas(location.id))
        entity_ids.update(
            placement.parent
            for placement in metadata.item_placements.values()
            if hasattr(placement, "parent") and placement.parent is not None
        )
        locations = {location.id for location in package.world.locations}
        groups = {group.id for group in package.world.groups}
        for placement in metadata.character_placements.values():
            entity_ids.add(placement.parent)
            if placement.parent in locations:
                entity_ids.update(schema.related_areas(placement.parent))
        entity_ids.update(group_id for group_id in metadata.character_placements if group_id in groups)
        return entity_ids
