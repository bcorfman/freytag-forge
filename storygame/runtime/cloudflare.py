"""Fail-closed Cloudflare Worker transport for typed scene proposals."""

from __future__ import annotations

import functools
import json
import logging
import re
from collections.abc import Callable, Mapping
from contextlib import suppress
from dataclasses import dataclass
from os import getenv
from threading import local
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from storygame.runtime import hedged_request
from storygame.runtime.candidate_matcher import (
    _NEGATIONS,  # noqa: F401 - compatibility import for callers of cloudflare._NEGATIONS
    ActionEvidenceCandidate,
    AuthoredHandoff,
    negation_scoped_command,
    uniquely_matched_authored_handoff,
    uniquely_matched_candidate,
)
from storygame.runtime.character_names import short_name
from storygame.runtime.contracts import (
    NarrationSegment,
    RuntimeContractError,
    TurnProposal,
    contract_error_summary,
    parse_turn_proposal,
)
from storygame.runtime.cue_lifecycle import (
    clear_staged_cue,
    first_cue_is_ready,
    staged_cue_is_eligible,
    staged_cue_reveal_is_reachable,
)
from storygame.runtime.facts import Fact
from storygame.runtime.hedged_request import HedgedResult, configured_hedge_delay, hedged_call
from storygame.runtime.knowledge import KnowledgeProjector, RevealCandidate, TurnKnowledgeContext
from storygame.runtime.narration_json import escape_stray_quotes, extract_json_object
from storygame.runtime.recent_cue import named_entity_ids
from storygame.runtime.reference_binding import (
    REFERENCE_RULES,
    ReferenceDecision,
    build_reference_request,
    reference_prompt_section,
    resolved_referent,
    unresolved_reference,
    validate_reference_reply,
)
from storygame.runtime.reference_resolution import resolved_reference_names
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE, together_or_unplaced
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import (
    derive_grounding,
    derive_statement_grounding,
    predicate_matches,
    unconveyed_terms,
)
from storygame.runtime.world_model import apply_world_effects, world_for
from storygame.story_package.models import (
    Item,
    ItemPlacement,
    Scene,
    SceneBeat,
    SceneMetadata,
    item_placement_is_visible,
    placement_text,
    scene_entry_texts,
)

logger = logging.getLogger(__name__)


@functools.cache
def _compiled(pattern: str, flags: int = 0) -> re.Pattern[str]:
    return re.compile(pattern, flags)


MAX_TURN_SEGMENTS = 5
REQUEST_TIMEOUT_SECONDS = 20.0
# A duplicate starts after 2.5 seconds; FREYTAG_HEDGE_DELAY_S=0 disables it.
HEDGE_DELAY_SECONDS = 2.5
# A narration duplicate starts after 4.5 seconds; FREYTAG_HEDGE_NARRATION_S=0 disables it.
NARRATION_HEDGE_DELAY_S = 4.5
TURN_REQUEST_BUDGET = 2
ITEM_FACTS_REQUEST_BUDGET = 2
_REQUEST_BUDGET_FIELD = "__freytag_request_budget"

_GENERIC_REJECTION = (
    "Your last reply did not follow the narration rules. "
    "Write this turn again. "
    "Use only the information in the current prompt."
)
_KNOWLEDGE_REJECTION = (
    "Your last reply named something the player has not met yet. "
    "Write this turn again. "
    "Describe only what the player can see now."
)
_REJECTION_FEEDBACK = {
    "narration_known_term_leak": _KNOWLEDGE_REJECTION,
    "uncited_knowledge": _KNOWLEDGE_REJECTION,
    "protected_narration_leak": _KNOWLEDGE_REJECTION,
    "embellishment_rejected": (
        "Your last reply named an object or detail the story does not allow. "
        "Describe the scene using only what is already there."
    ),
    "embellishment_malformed": (
        "Your last reply gave a world detail in the wrong form. Describe the scene using only what is already there."
    ),
}


def _opening_rejection_feedback(opening_things: tuple[str, ...]) -> str:
    facts = []
    for thing in opening_things:
        facts.extend(
            (
                f"Your last reply described the {thing} in a way the world does not support.",
                f"The {thing} has no open or closed state and nothing inside it.",
            )
        )
    return " ".join((*facts, "Write this turn again.", "Use only the information in the current prompt."))


def _outline_words(text: str) -> list[str]:
    return re.sub(r"[^A-Za-z0-9\s]", "", text.casefold()).split()


def _is_timeout(error: BaseException) -> bool:
    return isinstance(error, TimeoutError) or (isinstance(error, URLError) and isinstance(error.reason, TimeoutError))


def _configured_narration_hedge_delay(default: float) -> float:
    """Return the narration hedge delay, with zero disabling hedging."""

    configured = getenv("FREYTAG_HEDGE_NARRATION_S")
    if configured is None:
        return default
    try:
        return max(0.0, float(configured))
    except ValueError:
        return default


DEFAULT_OUTPUT_EXAMPLE = (
    '{"segments":[{"kind":"narration","text":"She picks up the lantern. She carries it out to the porch."},'
    '{"kind":"narration","text":"She lights it with a match, and it glows with a warm light. She hands it to her '
    'neighbor, who takes it with a nod."}],"selected_knowledge_ids":[]}'
)
NARRATION_ONLY_RULE = (
    "Every paragraph uses the kind narration. Put spoken words inside the paragraph, in quotation marks. "
    "Do not use any other kind."
)

# Cloudflare's Browser Integrity Check rejects urllib's default bot-like signature
# before a request can reach the Worker at all, so every caller must send this.
BROWSER_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36"
)


_PROVIDER_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "segments": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "kind": {"type": "string", "enum": ["narration", "dialogue", "action"]},
                    "text": {"type": "string"},
                    "speaker_id": {"type": ["string", "null"]},
                    "grounding_ids": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["kind", "text"],
                "additionalProperties": False,
            },
        },
        "selected_knowledge_ids": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["segments"],
    "additionalProperties": False,
}

_PRESENCE_ACTIONS = frozenset(
    [
        "act",
        "acts",
        "arrive",
        "arrives",
        "begins",
        "coordinate",
        "coordinates",
        "coordinating",
        "enters",
        "enter",
        "finds",
        "find",
        "follows",
        "follow",
        "reaches",
        "helps",
        "help",
        "leads",
        "lead",
        "notices",
        "notice",
        "explains",
        "explain",
        "says",
        "speaks",
        "speak",
        "speaking",
        "saves",
        "save",
        "stops",
        "stop",
        "triggers",
        "trigger",
        "organizes",
        "organized",
        "moves",
        "move",
        "fights",
        "fight",
        "escapes",
        "escape",
        "identifies",
        "identify",
        "reveals",
        "reveal",
        "works",
        "work",
    ]
)
_ABSENCE_OR_EVIDENCE = frozenset(
    [
        "absent",
        "missing",
        "taken",
        "captive",
        "recording",
        "recordings",
        "evidence",
        "files",
        "file",
        "photo",
        "photograph",
        "notes",
        "note",
        "phone",
        "research",
        "possession",
        "possessions",
        "through",
        "resembling",
        "resembles",
        "memory",
        "card",
        "contains",
        "fragments",
        "disappeared",
        "source",
        "hears",
    ]
)


def _speaker_present_in_prose(prose: str, aliases: tuple[str, ...]) -> bool:
    """Return whether prose gives the speaker an unskipped presence action."""

    previous_mentions_speaker = False
    previous_direct_skip = False
    for sentence in re.split(r"(?<=[.!?])\s+", prose):
        folded = sentence.casefold()
        mentions_speaker = any(_compiled(rf"\b{re.escape(alias.casefold())}\b").search(folded) for alias in aliases)
        words = set(re.findall(r"[a-z]+", folded))
        direct_skip = bool(words & _ABSENCE_OR_EVIDENCE)
        inherited_skip = previous_mentions_speaker and previous_direct_skip
        if mentions_speaker and not direct_skip and not inherited_skip:
            action_pattern = "|".join(sorted(_PRESENCE_ACTIONS, key=len, reverse=True))
            if any(
                _compiled(
                    rf"\b{re.escape(alias.casefold())}(?!['’]s)\b(?:\s+\w+){{0,2}}\s+(?:{action_pattern})\b",
                ).search(folded)
                for alias in aliases
            ):
                return True
        previous_mentions_speaker = mentions_speaker
        previous_direct_skip = direct_skip
    return False


@dataclass(frozen=True)
class NarrationProviderError(RuntimeError):
    message: str
    status_code: int = 503
    error_code: str = ""
    trace_id: str = ""
    worker_revision: str = ""


class _EligibilityError(RuntimeContractError):
    """A proposal that parsed cleanly but named knowledge this turn may not use.

    ``summary`` is safe to return to the client: it names the rule, never a
    story ID. ``hint`` is for the recovery prompt only.
    """

    def __init__(self, summary: str, hint: str) -> None:
        super().__init__(summary)
        self.summary = summary
        self.hint = hint


def _plain(text: str) -> str:
    """Render authored markdown as plain prose without breaking a sentence.

    plot.md is narrative ground truth and keeps its own formatting. The narrator
    is a small model that has been observed copying whatever shape it is shown,
    so bold markers, blockquote arrows and list bullets are stripped on the way
    out. Sentences and paragraph breaks survive untouched.
    """

    cleaned = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    cleaned = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"\1", cleaned)
    lines = []
    for line in cleaned.splitlines():
        stripped = line.strip()
        stripped = re.sub(r"^#{1,6}\s+", "", stripped)
        stripped = re.sub(r"^>\s?", "", stripped)
        stripped = re.sub(r"^[*+-]\s+", "", stripped)
        lines.append(stripped)
    return "\n".join(lines).strip()


class CloudflareTurnProvider:
    """Send only bounded, scene-safe context to the configured Worker."""

    allowed_reply_keys = {"segments", "selected_knowledge_ids"}
    absent_thing_rule: bool = False
    opening_retry_fact: bool = False

    def __init__(
        self,
        *,
        worker_url: str,
        token: str,
        state: RuntimeState,
        projector: KnowledgeProjector | None = None,
        prompt_variant: Mapping[str, object] | None = None,
        semantic_ask: Callable[[object, object], dict | None] | None = None,
        reference_ask: Callable[[dict], object] | None = None,
    ) -> None:
        self.worker_url = worker_url
        self.token = token
        self.state = state
        self.projector = projector or KnowledgeProjector()
        self.last_projection: TurnKnowledgeContext | None = None
        self.last_prompt: dict[str, str] | None = None
        self.grounding_attributions: tuple[str, ...] = ()
        self.model_selected_knowledge_ids: tuple[str, ...] = ()
        self.model_grounding_ids: tuple[str, ...] = ()
        self.shadow_matched_candidate_id: str | None = None
        self.authored_handoff: AuthoredHandoff | None = None
        self._forced_beat_anchors: set[str] = set()
        self.prompt_candidate_ids: tuple[str, ...] = ()
        self._example_player_input = ""
        self.recent_cue_referent_owner: str | None = None
        self.turn_reference: ReferenceDecision | None = None
        self.turn_reference_request = None
        self.prompt_variant = prompt_variant
        self.request_count = 0
        self.recovery_count = 0
        self._turn_request_count: int | None = None
        self._turn_item_facts_request_count: int | None = None
        self._request_budget_reservation = local()
        self.last_narration_hedge: HedgedResult[bytes] | None = None
        self.last_item_facts_hedge: HedgedResult[object] | None = None
        self.reply_keys_dropped: dict[str, int] = {}
        self.semantic_ask = semantic_ask
        self.reference_ask = reference_ask or self._request_item_facts
        self.semantic_fallback_calls = 0
        self.contract_shadow_calls = 0
        self._rejection_note: str | None = None
        # This is process-local session telemetry and resets when the process restarts.
        self.last_semantic_match: dict[str, object] = {"ran": False, "matched": None}
        self.last_reveal_selection: dict[str, object] = {
            "outcome": "no_eligible_action",
            "matched": None,
            "universe_size": 0,
            "shortlist_size": 0,
            "shortlist_ids": [],
            "reference_names": [],
            "recent_cue_owner": None,
        }
        self.last_contract_shadow: dict[str, object] = {
            "ran": False,
            "answers": {},
            "granted": None,
            "ambiguous": False,
            "live_matched": None,
            "agrees": False,
            "skipped": "disabled",
        }

    @classmethod
    def from_environment(
        cls, state: RuntimeState, prompt_variant: Mapping[str, object] | None = None
    ) -> CloudflareTurnProvider:
        worker_url = getenv("CLOUDFLARE_WORKER_URL", "").strip()
        if not worker_url:
            configuration_error = ValueError("CLOUDFLARE_WORKER_URL is not configured")
            try:
                raise configuration_error
            except ValueError as error:
                logger.warning(
                    "Narration service unavailable (worker host=unconfigured; "
                    "underlying exception type=%s; message=%s)",
                    type(error).__name__,
                    str(error),
                    exc_info=True,
                )
                raise NarrationProviderError("narration service is unavailable") from error
        from storygame.runtime.jev import JevClient

        return cls(
            worker_url=worker_url,
            token=getenv("CLOUDFLARE_WORKER_TOKEN", "").strip(),
            state=state,
            prompt_variant=prompt_variant,
            semantic_ask=JevClient.from_environment().ask,
        )

    def __call__(self, player_input: str) -> object:
        rejection_note = self._rejection_note
        self._rejection_note = None
        try:
            prompt = self.assemble_turn_prompt(player_input)
            if rejection_note is not None:
                prompt["system"] = f"{prompt['system']}\n\n{rejection_note}"
            return self._dispatch(prompt["system"], prompt["context"])
        except Exception:
            self.clear_authored_handoff()
            raise

    def authored_handoff_id(self) -> str | None:
        """Return an exact-match ID eligible for the beyond-cap exception."""

        return (
            self.authored_handoff.candidate.id
            if self.authored_handoff is not None and self.authored_handoff.source == "exact"
            else None
        )

    def clear_authored_handoff(self) -> None:
        """Discard the current turn's runtime-owned reveal after failure or rollback."""

        self.authored_handoff = None

    def begin_turn(self) -> None:
        """Reset the narration and item-facts budgets for one engine turn."""

        self._turn_request_count = 0
        self._turn_item_facts_request_count = 0

    def end_turn(self) -> None:
        """Disable the per-turn budgets outside an engine turn."""

        self._turn_request_count = None
        self._turn_item_facts_request_count = None

    def resolve_turn_reference(self, command: str) -> ReferenceDecision:
        request = build_reference_request(self.state, command) if command.strip() else None
        self.turn_reference_request = request
        if request is None:
            decision = unresolved_reference(self.state, command)
            self.turn_reference = decision
            return decision
        payload = {
            "system": "Return JSON only. COMMAND is the player's command. " + REFERENCE_RULES,
            "user": f"COMMAND:\n- {command}\n\n{reference_prompt_section(request)}",
            "max_tokens": 512,
            "response_format": {"type": "json_object"},
        }
        try:
            reply = self.reference_ask(payload)
        except NarrationProviderError as error:
            if error.error_code == "ITEM_FACTS_REQUEST_BUDGET_EXHAUSTED":
                raise
            decision = unresolved_reference(self.state, command, "transport")
        except Exception:
            decision = unresolved_reference(self.state, command, "transport")
        else:
            if not isinstance(reply, dict):
                decision = unresolved_reference(self.state, command, "malformed")
            else:
                decision = validate_reference_reply(request, reply.get("reference"))
        self.turn_reference = decision
        return decision

    def request_budget_remaining(self) -> int:
        """Return the number of inference sends still allowed in this turn."""

        if self._turn_request_count is None:
            return TURN_REQUEST_BUDGET
        return max(0, TURN_REQUEST_BUDGET - self._turn_request_count)

    def item_facts_request_budget_remaining(self) -> int:
        """Return the number of item-facts match sends still allowed this turn."""

        if self._turn_item_facts_request_count is None:
            return ITEM_FACTS_REQUEST_BUDGET
        return max(0, ITEM_FACTS_REQUEST_BUDGET - self._turn_item_facts_request_count)

    def note_rejection(
        self,
        code: str | None,
        term: str | None = None,
        *,
        opening_things: tuple[str, ...] = (),
    ) -> None:
        feedback = _REJECTION_FEEDBACK.get(code, _GENERIC_REJECTION)
        if code == "observation_unverified" and self.opening_retry_fact and opening_things:
            feedback = _opening_rejection_feedback(opening_things)
        if code == "narration_known_term_leak" and term:
            feedback = (
                f'{feedback} The player wrote "{term}". '
                "Do not use that exact phrase in your reply. "
                "Describe what happens in other words."
            )
        self._rejection_note = feedback

    def assemble_turn_prompt(self, player_input: str) -> dict[str, object]:
        """Build the exact turn prompt without contacting the narration worker."""

        self.clear_authored_handoff()
        self._example_player_input = player_input
        self.last_semantic_match = {"ran": False, "matched": None}
        self.last_reveal_selection = {
            "outcome": "no_eligible_action",
            "matched": None,
            "universe_size": 0,
            "shortlist_size": 0,
            "shortlist_ids": [],
            "reference_names": [],
            "recent_cue_owner": None,
        }
        self.recent_cue_referent_owner = None
        self.last_contract_shadow = {
            "ran": False,
            "answers": {},
            "granted": None,
            "ambiguous": False,
            "live_matched": None,
            "agrees": False,
            "skipped": "disabled",
        }
        self.last_projection = self.projector.project(self.state, PLAYER_AUDIENCE, player_input)
        universe = self._reveal_universe()
        self.last_reveal_selection["universe_size"] = len(universe)
        evidence_input = self._evidence_input(player_input)
        self.authored_handoff = uniquely_matched_authored_handoff(evidence_input, universe, typed_input=player_input)
        if self.authored_handoff is not None:
            self.last_reveal_selection.update(outcome="exact_match", matched=self.authored_handoff.candidate.id)
        elif self._exact_match_count(evidence_input, universe) > 1:
            self.last_reveal_selection["outcome"] = "exact_tie"
        if self.authored_handoff is None:
            self.authored_handoff = self._semantic_authored_handoff(player_input)
        if self.last_reveal_selection["outcome"] == "no_eligible_action" and self._eligible_reveal_candidates(universe):
            self.last_reveal_selection["outcome"] = "semantic_refusal"
        self._run_contract_shadow(player_input)
        self._prepare_turn_visibility()
        self.shadow_matched_candidate_id = self._shadow_matched_candidate_id(evidence_input)
        self.prompt_candidate_ids = tuple(candidate.id for candidate in self._model_candidates())
        self.state.last_turn_delivery = self.state.last_turn_delivery.model_copy(
            update={
                "cue_fact_id": self.state.staged_cue_fact_id,
                "handoff_staged": bool(self.last_projection.handoff_deliveries),
            }
        )
        speaker_contexts = self._speaker_contexts(player_input)
        scene_setting = self._scene_setting()
        context = {
            "player_input": player_input,
            # The scene's own current frame and turn-specific authored material. Without
            # it a turn carries one sentence of frame and a few terse statements, so the
            # narrator has nothing authored to be concrete with and answers an apt search
            # with "you find nothing".
            "scene_setting": scene_setting,
            "knowledge_context": {
                # sayable_knowledge is the speakers' dialogue basis; repeating it for the
                # player doubled the largest field in every request for no reader.
                "player": self._serialized_player_context(scene_setting),
                "speakers": speaker_contexts,
            },
        }
        context["_rules"] = self._turn_rules()
        return {"system": self._system_prompt(), "context": context}

    def _evidence_input(self, player_input: str) -> str:
        scoped_input = negation_scoped_command(player_input)
        reference_names = resolved_reference_names(self.state, player_input)
        owner = resolved_referent(self.state, player_input, self.turn_reference)
        appended = [*reference_names]
        if owner and owner.casefold() not in {name.casefold() for name in appended}:
            appended.append(owner)
        self.last_reveal_selection["reference_names"] = list(reference_names)
        self.last_reveal_selection["recent_cue_owner"] = owner or None
        self.recent_cue_referent_owner = owner or None
        evidence_input = player_input if scoped_input is None else scoped_input
        return " ".join((evidence_input, *appended))

    def _prepare_turn_visibility(self) -> None:
        """Give subclasses a chance to track items newly visible this turn."""

    def _placement_facts(self):
        facts = self.state.facts.clone()
        if getattr(self, "authored_handoff", None) is not None:
            knowledge = self.state.package.knowledge_indexes.by_id[self.authored_handoff.candidate.id]
            for operation in knowledge.establishes:
                if operation.op == "assert":
                    facts.assert_fact(
                        Fact(predicate=operation.fact_id, subject="story", value=str(operation.value).lower())
                    )
        return facts

    def _placement_world(self):
        facts = self._placement_facts()
        apply_world_effects(self.state.package, facts)
        return world_for(self.state.package, facts)

    def _shadow_matched_candidate_id(self, player_input: str) -> str | None:
        """Record a matcher result without changing the narrated turn.

        Action evidence stays out of the model context. This result is telemetry
        only: it neither changes candidates nor proposes, grounds, validates, or
        commits a reveal.
        """

        candidates = self._reveal_universe()
        evidence_candidates = tuple(
            ActionEvidenceCandidate(
                id=candidate.id,
                required_groups=candidate.action_evidence,
                repeatable=candidate.repeatable,
            )
            for candidate in candidates
            if candidate.action_evidence
        )
        matched = uniquely_matched_candidate(player_input, evidence_candidates)
        return matched.id if matched else None

    def _model_candidates(self) -> tuple[RevealCandidate, ...]:
        """Return candidates that the narrator may consider on this turn.

        Authored handoffs own their reveals in the runtime, so they never show
        up in the narrator's candidate list. The optional narrowing switch
        remains a prompt-only experiment for legacy turns.
        """

        if self._is_authored_handoff_turn():
            return ()
        candidates = self._legacy_projection_candidates()
        if not (
            self.prompt_variant
            and self.prompt_variant.get("narrow_to_shadow_match", False)
            and self.shadow_matched_candidate_id
        ):
            return candidates
        return tuple(candidate for candidate in candidates if candidate.id == self.shadow_matched_candidate_id)

    def _handoff_eligible_candidate_ids(self) -> set[str]:
        """Return all eligible candidates whose reveal belongs to the runtime."""

        return {
            candidate_id
            for candidate in self._reveal_universe()
            for candidate_id in (getattr(candidate, "id", None),)
            if candidate_id is not None
            and getattr(candidate, "action_evidence", ())
            and isinstance(getattr(candidate, "delivery_text", None), str)
            and candidate.delivery_text.strip()
        }

    def _semantic_authored_handoff(self, player_input: str) -> AuthoredHandoff | None:
        if not hasattr(self, "last_reveal_selection"):
            self.last_reveal_selection = {
                "outcome": "no_eligible_action",
                "matched": None,
                "universe_size": 0,
                "shortlist_size": 0,
                "shortlist_ids": [],
                "reference_names": [],
                "recent_cue_owner": None,
            }
        universe = self._reveal_universe()
        eligible_candidates = self._eligible_reveal_candidates(universe)
        visible_ids = {candidate.id for candidate in self.last_projection.candidates}
        eligible_candidates = tuple(candidate for candidate in eligible_candidates if candidate.id in visible_ids)
        self.last_reveal_selection["shortlist_size"] = min(6, len(eligible_candidates))
        self.last_reveal_selection["shortlist_ids"] = [candidate.id for candidate in eligible_candidates[:6]]
        if (
            self.semantic_ask is None
            or getenv("FREYTAG_SEMANTIC_REVEAL", "1") == "0"
            or not player_input.strip()
            or self.semantic_fallback_calls >= 40
            or negation_scoped_command(player_input) is None
        ):
            if (
                self.semantic_fallback_calls >= 40
                and eligible_candidates
                and self.semantic_ask is not None
                and getenv("FREYTAG_SEMANTIC_REVEAL", "1") != "0"
                and player_input.strip()
                and negation_scoped_command(player_input) is not None
            ):
                self.last_reveal_selection["outcome"] = "budget_exhausted"
            return None
        eligible = []
        for candidate in eligible_candidates:
            sentence = candidate.earn_when or candidate.statement
            if sentence:
                eligible.append((candidate.id, sentence, candidate, self._semantic_candidate_names(candidate)))
            if len(eligible) == 6:
                break
        if not eligible:
            return None
        self.semantic_fallback_calls += 1
        self.last_semantic_match["ran"] = True
        provider_failed = False

        def ask_semantic(state, questions):
            nonlocal provider_failed
            try:
                return self.semantic_ask(state, questions)
            except Exception:
                provider_failed = True
                raise

        try:
            from storygame.runtime.jev_questions import reaches_reveals

            matched = reaches_reveals(ask_semantic, player_input, [(item[0], item[1], item[3]) for item in eligible])
        except Exception:
            self.last_reveal_selection["outcome"] = "provider_error"
            return None
        if provider_failed:
            self.last_reveal_selection["outcome"] = "provider_error"
            return None
        if len(matched) != 1:
            self.last_reveal_selection["outcome"] = (
                "shortlist_exclusion" if len(eligible_candidates) > len(eligible) else "semantic_refusal"
            )
            return None
        candidate = next((item[2] for item in eligible if item[0] in matched), None)
        if candidate is None:
            self.last_reveal_selection["outcome"] = "semantic_refusal"
            return None
        self.last_semantic_match["matched"] = candidate.id
        self.last_reveal_selection.update(outcome="semantic_match", matched=candidate.id)
        return AuthoredHandoff(candidate=candidate, delivery_text=candidate.delivery_text, source="semantic")

    def _run_contract_shadow(self, player_input: str) -> None:
        """Evaluate optional action contracts without affecting live selection."""

        result = self.last_contract_shadow
        result["live_matched"] = self.last_reveal_selection.get("matched")
        if getenv("FREYTAG_CONTRACT_SHADOW", "0") != "1":
            result["skipped"] = "disabled"
            return
        if self.semantic_ask is None:
            result["skipped"] = "no_semantic_ask"
            return
        if not player_input.strip():
            result["skipped"] = "empty"
            return
        if negation_scoped_command(player_input) is None:
            result["skipped"] = "negation"
            return
        candidates = tuple(
            candidate
            for candidate in self._eligible_reveal_candidates(self._reveal_universe())
            if candidate.action_contract is not None
        )[:4]
        if not candidates:
            result["skipped"] = "no_contract"
            return
        if self.contract_shadow_calls >= 40:
            result["skipped"] = "budget_exhausted"
            return
        from storygame.runtime.jev_questions import reaches_reveal_contract

        result["ran"] = True
        result["skipped"] = None
        answers = result["answers"]
        for candidate in candidates:
            if self.contract_shadow_calls >= 40:
                break
            self.contract_shadow_calls += 1
            try:
                answer = reaches_reveal_contract(
                    self.semantic_ask,
                    player_input,
                    candidate.id,
                    candidate.action_contract,
                    candidate.earn_when or candidate.statement,
                )
            except Exception:
                answer = None
            answers[candidate.id] = answer
        true_ids = [candidate_id for candidate_id, answer in answers.items() if answer is True]
        result["ambiguous"] = len(true_ids) >= 2
        result["granted"] = true_ids[0] if len(true_ids) == 1 else None
        result["agrees"] = result["granted"] == result["live_matched"]

    def _reveal_universe(self) -> tuple[RevealCandidate, ...]:
        """Return all eligible reveals, with compatibility for old test doubles."""

        projection = getattr(self, "last_projection", None)
        if projection is None:
            return ()
        universe = getattr(projection, "reveal_universe", ())
        return universe or projection.candidates

    def _eligible_reveal_candidates(self, candidates: tuple[RevealCandidate, ...]) -> tuple[RevealCandidate, ...]:
        return tuple(
            candidate
            for candidate in candidates
            if candidate.action_evidence
            and isinstance(candidate.delivery_text, str)
            and candidate.delivery_text.strip()
            and not (
                (knowledge := self.state.package.knowledge_indexes.by_id.get(candidate.id)) is not None
                and not getattr(knowledge, "repeatable", False)
                and KnowledgeProjector._established(knowledge, self.state)
            )
        )

    @staticmethod
    def _exact_match_count(player_input: str, candidates: tuple[RevealCandidate, ...]) -> int:
        return sum(
            uniquely_matched_authored_handoff(player_input, (candidate,)) is not None for candidate in candidates
        )

    def _semantic_candidate_names(self, candidate: RevealCandidate) -> tuple[str, ...]:
        package = self.state.package
        knowledge = package.knowledge_indexes.by_id.get(candidate.id)
        entity_ids = getattr(candidate, "entity_ids", ()) or getattr(knowledge, "entity_ids", ())
        protagonist_id = getattr(package, "protagonist_id", None)
        authored_world = getattr(package, "world", None)
        if authored_world is None:
            return ()
        entities = {
            entity.id: entity
            for group in ("locations", "npcs", "groups", "items")
            for entity in getattr(authored_world, group, ())
        }
        names: list[str] = []
        try:
            world = self._placement_world()
        except Exception:
            world = None
        for entity_id in entity_ids:
            if entity_id == protagonist_id:
                continue
            entity = entities.get(entity_id)
            if entity is None:
                continue
            names.extend((entity.name, *entity.aliases))
            if world is not None and hasattr(world, "place_text"):
                placement = world.place_text(entity_id)
                if placement:
                    names.append(placement)
        return tuple(dict.fromkeys(name for name in names if name))[:12]

    def _semantic_no_clue_rules(self, player_input: str) -> list[str]:
        if (
            self._is_authored_handoff_turn()
            or getattr(self, "semantic_ask", None) is None
            or getenv("FREYTAG_SEMANTIC_REVEAL", "1") == "0"
            or getattr(self, "semantic_fallback_calls", 0) >= 40
            or negation_scoped_command(player_input) is None
            or getattr(self, "last_semantic_match", {}).get("matched") is not None
        ):
            return []
        candidates = self._reveal_universe()
        eligible_count = 0
        for candidate in candidates:
            if (
                not candidate.action_evidence
                or not isinstance(candidate.delivery_text, str)
                or not candidate.delivery_text.strip()
            ):
                continue
            knowledge = self.state.package.knowledge_indexes.by_id.get(candidate.id)
            if knowledge is not None and KnowledgeProjector._established(knowledge, self.state):
                continue
            if not (candidate.earn_when or candidate.statement):
                continue
            eligible_count += 1
            if eligible_count > 6:
                break
            names = self._semantic_candidate_names(candidate)
            if any(
                _compiled(rf"(?<!\w){re.escape(name)}(?:['’]s)?(?!\w)", re.IGNORECASE).search(player_input)
                for name in names
            ):
                return ["The player found nothing new here.", "Show only what the story already says about it."]
        return []

    def _legacy_projection_candidates(self) -> tuple[RevealCandidate, ...]:
        """Return projected candidates that the narrator is allowed to select."""

        handoff_ids = self._handoff_eligible_candidate_ids()
        return tuple(
            candidate
            for candidate in (self.last_projection.candidates if self.last_projection else ())
            if getattr(candidate, "id", None) not in handoff_ids
        )

    def _is_authored_handoff_turn(self) -> bool:
        """Return whether the runtime owns this turn's reveal delivery."""

        return getattr(self, "authored_handoff", None) is not None

    def _object_place_rule(self) -> str:
        return "Keep each object where the scene puts it."

    def _absent_thing_rules(self) -> tuple[str, ...]:
        if not self.absent_thing_rule:
            return ()
        return (
            f"If the player asks for something the SCENE does not give, {self._protagonist_name()} looks around and "
            "finds nothing like it.",
            "Do not use the player's name for that thing in your reply.",
        )

    def _turn_rules_before_grounding(self) -> list[str]:
        return [
            "Show what happens right after the player acts.",
            "Use only what the SCENE section tells you.",
            *self._absent_thing_rules(),
            "Use the places and details the story gives you.",
            self._object_place_rule(),
            "Finish each action the player gives.",
            "A thing the player holds is in their hand until the story puts it away.",
            "When the player gives a thing to someone, that person takes it.",
            "When the player talks to someone, that person answers.",
            f"Only show {self._protagonist_name()} doing what the player said.",
            "Do not make up new objects, clues, or things inside containers.",
            "Everything in the SCENE section is true, but the player finds a clue only when their action reaches it.",
        ]

    def _turn_grounding_rule(self) -> str:
        return "A character may only say what you were told that character can say."

    def _turn_rules_after_selection(self) -> list[str]:
        return [
            "Never write IDs or story bookkeeping into the prose.",
            "Do not copy sentences from the SCENE section.",
            "Do not say anything that goes against the SCENE section.",
            "Do not repeat the request's labels back.",
        ]

    def _constant_turn_rules(self) -> list[str]:
        return [
            *self._turn_rules_before_grounding(),
            self._turn_grounding_rule(),
            *self._turn_rules_after_selection(),
        ]

    def _constant_opening_rules(self) -> list[str]:
        return [
            "The player already read the entry text. Write only what comes next. Keep the same voice and tense.",
            "Show only the opening beat and what the SCENE section tells you.",
            "Do not repeat or reword the entry text.",
            "Do not make up clues, characters, or events.",
            "Do not solve the goal for the player.",
            "Do not act for the player. Do not offer choices.",
            "Keep selected_knowledge_ids empty.",
            "Do not say anything that goes against the entry text or the beat details.",
            "Do not make up new objects, clues, or things inside containers.",
            "Never write IDs or story bookkeeping into the prose.",
            self._object_place_rule(),
        ]

    def _system_rules(self, opening: bool) -> list[str]:
        return []

    def _authored_handoff_rules(self) -> list[str]:
        protagonist = self._protagonist_name()
        handoff = self.authored_handoff
        if handoff is None:
            return []
        return [
            f"Right after your story, the game will add this: {handoff.delivery_text.strip()}",
            f"Write only what leads up to it. Do not have {protagonist} find anything else.",
        ]

    def _turn_rules(self) -> list[str]:
        """State the rules that apply to this turn.

        Authored handoffs need only ordinary scene narration. Legacy turns keep
        their candidate selection and grounding rules.
        """

        handoff_turn = self._is_authored_handoff_turn()
        candidates = self._model_candidates()
        model_grounding = not handoff_turn and not (
            self.prompt_variant is not None and self.prompt_variant.get("model_grounding", True) is False
        )
        if handoff_turn:
            selection_rules: list[str] = []
        elif candidates:
            selection_rules = [
                (
                    "When one or more offered candidates match the player's action, randomly pick one candidate "
                    "from that list and put its ID in selected_knowledge_ids."
                ),
            ]
        else:
            selection_rules = []
        no_candidate_rule = "This turn has no candidates. Leave selected_knowledge_ids empty."
        if not handoff_turn and not candidates:
            selection_rules.append(no_candidate_rule)
        handoffs = self.last_projection.handoff_deliveries if self.last_projection else ()
        if handoff_turn:
            handoff_rule = ""
        elif handoffs:
            handoff_rule = (
                "Write each handoff event. Cover each required idea. Answer the player. "
                "Do not say the player did something they did not do."
            )
        else:
            handoff_rule = ""
        complication_text = self.state.last_turn_delivery.complication_text
        complication_rule = (
            f"This happens now. Show it in the scene: {complication_text}"
            if complication_text and not self.state.last_turn_delivery.complication_verbatim
            else ""
        )
        default_rules = [
            *self._turn_rules_before_grounding(),
            *(self._authored_handoff_rules() if handoff_turn else ()),
            *(
                ["In grounding_ids, use only an ID you were given as known, or the one candidate you picked."]
                + (["Do not put a candidate's ID in grounding_ids unless you picked it."] if candidates else [])
                if model_grounding
                else []
            ),
            self._turn_grounding_rule(),
            *selection_rules,
            *self._turn_rules_after_selection(),
        ]
        system_rules = self._system_rules(opening=False)
        configured_rules = self.prompt_variant.get("rules") if self.prompt_variant else None
        rules = list(configured_rules) if not handoff_turn and isinstance(configured_rules, list) else default_rules
        if not all(isinstance(rule, str) and rule for rule in rules):
            raise ValueError("prompt variant rules must be a list of non-empty strings")
        rules = [rule for rule in rules if rule not in system_rules]
        if not handoff_turn:
            rules.extend(self._semantic_no_clue_rules(getattr(self, "_example_player_input", "")))
        # A variation that replaces the rules block still needs this turn-specific
        # rule, except on authored handoffs where selection is runtime-owned.
        if configured_rules and not candidates and not handoff_turn:
            rules.append(no_candidate_rule)
        if handoff_rule:
            rules.append(handoff_rule)
        if complication_rule:
            rules.append(complication_rule)
        rules.extend(self._owner_rules())
        rules.extend(self._placement_rules())
        rules.extend(self._setting_fact_rules())
        return rules

    def _visible_placed_items(self, world=None) -> dict[str, tuple[Item, str | ItemPlacement]]:
        scene_items = {item.id: item for item in self.state.package.world.items}
        if world is None:
            world = self._placement_world()
        facts = self._placement_facts()
        visible: dict[str, tuple[Item, str | ItemPlacement]] = {}
        for item_id, placement in self._current_scene().item_placements.items():
            item = scene_items.get(item_id)
            if item is None:
                continue
            if not item_placement_is_visible(placement, facts) or world.is_hidden(item_id):
                continue
            visible[item_id] = (item, placement)
        return visible

    def _placement_text(self, item_id: str, placement: str | ItemPlacement, world) -> str | None:
        if isinstance(placement, str) or placement.placement is not None:
            return placement_text(placement)
        return world.place_text(item_id)

    def _revealed_details(self, details: tuple[str, ...] | list[str]) -> list[str]:
        visible_ids = set(self._visible_placed_items())
        if self.last_projection is not None:
            visible_ids.update(getattr(self.last_projection, "established_entity_ids", ()))
        world_items = self.state.package.world.items
        revealed_details: list[str] = []
        for detail in details:
            if any(
                item.id not in visible_ids
                and any(
                    _compiled(rf"(?<!\w){re.escape(surface)}(?!\w)", re.IGNORECASE).search(detail)
                    for surface in (item.name, *item.aliases)
                )
                for item in world_items
            ):
                continue
            revealed_details.append(detail)
        return revealed_details

    def _owner_rules(self) -> list[str]:
        world = self._placement_world()
        visible_items = self._visible_placed_items(world)
        thing_names = set(self._thing_names()) if hasattr(self, "_thing_names") and self._where_line() else None
        possessive_items = [
            visible_items[item_id][0].name
            for item_id in self._current_scene().item_ids
            if item_id in visible_items
            and (thing_names is None or visible_items[item_id][0].name in thing_names)
            and self._placement_text(item_id, visible_items[item_id][1], world) is not None
            and re.fullmatch(r".+['’]s\s+.+", visible_items[item_id][0].name)
        ]
        if not possessive_items:
            return []
        ownership_rules = [
            f"{item_name} stores only {match.group('owner')}{match.group('possessive')} things."
            for item_name in possessive_items
            if (match := re.fullmatch(r"(?P<owner>.+)(?P<possessive>['’]s)\s+.+", item_name))
        ]
        return [
            f"Say who owns a thing the first time you name it: {', '.join(possessive_items)}.",
            " ".join(ownership_rules),
        ]

    def _placement_rules(self) -> list[str]:
        world = self._placement_world()
        rules = []
        for item_id, (item, placement) in self._visible_placed_items(world).items():
            text = self._placement_text(item_id, placement, world)
            if text is not None and not item.name.casefold().endswith(text.casefold()):
                rules.append(f"{item.name} is {text}.")
        return rules

    def _setting_fact_rules(self) -> list[str]:
        return list(self._current_scene().setting_facts)

    def _output_example(self) -> str | None:
        """Resolve the response example, or None when this variation omits it."""

        if self.prompt_variant and not self.prompt_variant.get("include_output_example", True):
            return None
        if self.prompt_variant and "output_example" in self.prompt_variant:
            example_text = self.prompt_variant["output_example"]
        else:
            candidates = self._model_candidates()
            example_candidate = (
                self._example_candidate(candidates)
                if (
                    self.prompt_variant
                    and self.prompt_variant.get("positive_selection_example", False)
                    and not self._is_authored_handoff_turn()
                )
                else None
            )
            example_text = DEFAULT_OUTPUT_EXAMPLE
            if example_candidate:
                example_text = json.dumps(
                    {
                        "segments": [
                            {
                                "kind": "narration",
                                "text": example_candidate.statement,
                                "grounding_ids": [example_candidate.id],
                            }
                        ],
                        "selected_knowledge_ids": [example_candidate.id],
                    },
                    separators=(",", ":"),
                )
        if not isinstance(example_text, str):
            raise ValueError("prompt variant output_example must be a string")
        return example_text

    def _example_candidate(self, candidates: tuple[RevealCandidate, ...]) -> RevealCandidate | None:
        """Return a cue-matching candidate for a positive output example.

        This only chooses a prompt example.  It must never select a candidate,
        change facts, or replace the normal proposal validation path.  Requiring
        two meaningful cue words keeps an unrelated offered candidate out of an
        example for a different player action.
        """

        action_terms = self._content_terms(self._example_player_input)
        for candidate in candidates:
            if candidate.earn_when and len(action_terms & self._content_terms(candidate.earn_when)) >= 2:
                return candidate
        return None

    def _protagonist_name(self) -> str:
        """The short name the player is called by, not the full credited name."""

        package = self.state.package
        npc = next((entity for entity in package.world.npcs if entity.id == package.protagonist_id), None)
        if npc is None:
            return package.protagonist_id
        return short_name(npc)

    def _system_prompt(self, opening: bool = False) -> str:
        """The instructions that never vary: role, genre, player, and reply shape.

        Everything that changes with the scene or the beat lives in the user
        message, so this block is identical on every turn of every scene and
        carries nothing the model has to reconcile against the story.
        """

        package = self.state.package
        genre = f"{package.genre} " if package.genre else ""
        lines = [
            f"You are the narrator of an interactive {genre}roleplay. Follow the CHARACTERS, SCENE and CONSTRAINTS "
            "sections in the message that follows.",
            "Make the roleplay realistic, with realistic character behaviors, personalities and motivations.",
            f"The player is {self._protagonist_name()}.",
            *self._system_rules(opening),
            "Describe each scene in 2-3 paragraphs of 2-3 short sentences, then stop immediately.",
            NARRATION_ONLY_RULE,
        ]
        example = self._output_example()
        if example is not None:
            lines.append("Write each paragraph as one segment and return only JSON in this form:")
            lines.append(example)
        return "\n".join(lines)

    def opening(self) -> object:
        """Continue the authored entry text, before any player input exists."""

        self._example_player_input = ""
        self.last_projection = self.projector.project(self.state, PLAYER_AUDIENCE, "")
        self.shadow_matched_candidate_id = None
        self.authored_handoff = None
        self.prompt_candidate_ids = tuple(candidate.id for candidate in self._model_candidates())
        entry = self._scene_entry()
        rules = self._constant_opening_rules()
        system_rules = self._system_rules(opening=True)
        rules = [rule for rule in rules if rule not in system_rules]
        rules.extend(self._owner_rules())
        rules.extend(self._placement_rules())
        rules.extend(self._setting_fact_rules())
        return self._dispatch(
            self._system_prompt(opening=True),
            {
                "scene_entry": entry,
                "knowledge_context": {"player": self._serialized_player_context({})},
                "_rules": rules,
            },
        )

    def _scene_setting(self) -> dict[str, object]:
        """Return authored beat material that the player can earn on this turn.

        Beat prose is added only for storylets whose reveals are candidates on
        this turn. Beats of a runtime-owned reveal are sent only on the turn
        that reveal is reached. The scene's beats describe what later reveals
        contain - Scene 2B's first beat names the protected system outright - so sending all
        of them would hand the narrator knowledge the player has not earned.
        The projection already supplies place and objective; this adds only the
        authored material the player can earn now.
        """

        setting: dict[str, object] = {}
        beats = self._candidate_beats() if self.last_projection and self.last_projection.candidates else ()
        self.state.last_turn_delivery = self.state.last_turn_delivery.model_copy(
            update={"beats_projected": tuple(beat.anchor for beat in beats)}
        )
        if beats:
            setting["beats"] = [
                {
                    "title": beat.title,
                    "anchor": beat.anchor,
                    "prose": beat.prose,
                    "details": self._revealed_details(beat.details),
                    "your_job": (
                        "Show this world state only as far as the player's action reaches. Do not copy its words."
                    ),
                }
                for beat in beats
            ]
        return setting

    def _serialized_player_context(self, scene_setting: dict[str, object]) -> dict[str, object]:
        """Serialize only the player context the narrator may use."""

        if self.last_projection is None:
            return {}
        context = self.last_projection.model_dump(mode="json", exclude={"sayable_knowledge"})
        # Legacy candidate statements remain explicit constraint lines. Runtime-
        # owned handoffs stay in the projection for matching, not in this list.
        model_candidate_ids = {candidate.id for candidate in self._model_candidates()}
        context["candidates"] = [
            candidate for candidate in context["candidates"] if candidate["id"] in model_candidate_ids
        ]
        context["where"] = self._where_line()
        return context

    def _where_line(self) -> str:
        if not self._example_player_input:
            return ""
        world = world_for(self.state.package, self.state.facts)
        protagonist_id = self.state.package.world.protagonist_id
        scene = self._current_scene()
        seat_id = world.current_seat(protagonist_id)
        seated = seat_id is not None
        if not seated and together_or_unplaced(world, protagonist_id, scene.location_id):
            return ""
        protagonist = self._protagonist_name()
        area_id = world.area(protagonist_id)
        area = world.name(area_id) if area_id else "an unknown place"
        if seated:
            vehicle_id = world.seat_anchor(seat_id) or world.parent(seat_id)
            vehicle = world.name(vehicle_id) if vehicle_id else "a vehicle"
            seat = world.name(seat_id)
            where = f"{protagonist} is in the {seat} of {vehicle}, {area}."
            seat_entities = world.declared_seat_ids() | set(world.vehicle_seats(vehicle_id))
            has_reachable_vehicle_entity = any(
                entity_id not in seat_entities | {vehicle_id, protagonist_id}
                and world.is_visible(entity_id)
                and vehicle_id in world.chain(entity_id)
                for entity_id in world.reachable_from_seat(seat_id, protagonist_id)
            )
            if has_reachable_vehicle_entity:
                return f"{where}\n{protagonist} can reach anything inside {vehicle} from the {seat}."
            return where
        return f"{protagonist} is {area}."

    def _candidate_beats(self) -> tuple[SceneBeat, ...]:
        """Return beats authored as the source of reveals offered this turn."""

        package = self.state.package
        storylets = {storylet.id: storylet for storylet in package.storylets}
        realizations = {
            (route.id, realization.id): realization
            for route in package.storylet_routes.storylets
            for realization in route.realizations
        }
        beats_by_anchor = {anchor: beat for scene in package.scenes for anchor, beat in scene.beats.items()}
        current_scene = next(
            (scene for scene in package.scenes if scene.metadata.scene_id == self.state.current_scene_id),
            None,
        )
        opening_anchor = current_scene.opening_beat.anchor if current_scene is not None else None
        handoff_candidate_id = self.authored_handoff.candidate.id if self.authored_handoff is not None else None
        handoff_ids = self._handoff_eligible_candidate_ids()
        seen: set[str] = set()
        selected: list[SceneBeat] = []
        for candidate in self.last_projection.candidates if self.last_projection else ():
            knowledge = package.knowledge_indexes.by_id[candidate.id]
            if knowledge.source.kind != "storylet_realization" or knowledge.source.storylet_id is None:
                continue
            storylet = storylets.get(knowledge.source.storylet_id)
            if storylet is None:
                continue
            realization = realizations.get((storylet.id, knowledge.source.realization_id))
            anchors = realization.source_beats if realization and realization.source_beats else storylet.source_links
            for anchor in anchors:
                if (
                    candidate.id in handoff_ids
                    and candidate.id != handoff_candidate_id
                    and anchor != opening_anchor
                    and anchor not in self._forced_beat_anchors
                ):
                    continue
                beat = beats_by_anchor.get(anchor)
                if anchor not in seen and beat is not None:
                    seen.add(anchor)
                    selected.append(beat)
        return tuple(selected)

    @staticmethod
    def _content_terms(text: str) -> set[str]:
        """Return meaningful authored words for conservative statement/beat matching."""

        stopwords = {
            "a",
            "an",
            "and",
            "as",
            "at",
            "but",
            "by",
            "for",
            "from",
            "her",
            "his",
            "in",
            "is",
            "it",
            "of",
            "on",
            "or",
            "the",
            "their",
            "that",
            "to",
            "with",
        }
        return {word for word in re.findall(r"[a-z0-9]+", text.casefold()) if len(word) > 2 and word not in stopwords}

    def _scene_entry(self) -> dict[str, object]:
        """Expose the package-authored frame and first beat the opening must dramatize, never invent."""

        scene = self._current_scene()
        beat = self._current_beat()
        world = self.state.package.world
        location = next(item for item in world.locations if item.id == scene.location_id)
        protagonist_placement = scene.character_placements.get(world.protagonist_id)
        if protagonist_placement is not None:
            parent_id = protagonist_placement.parent
            location = next(
                (item for item in (*world.locations, *world.items) if item.id == parent_id),
                location,
            )
        protagonist = next((item.name for item in world.npcs if item.id == world.protagonist_id), world.protagonist_id)
        return {
            "protagonist": protagonist,
            "location": location.name,
            "phase": scene.freytag_phase,
            "objective": scene.objective,
            "entry_text": "\n\n".join(
                scene_entry_texts(
                    scene,
                    {fact.predicate for fact in self.state.facts.asserted if str(fact.value).lower() == "true"},
                )
            ),
            "opening_beat": {
                "id": beat.id,
                "title": beat.title,
                "details": self._revealed_details(beat.details),
            },
        }

    def _dispatch(self, system: str, user: dict[str, object]) -> object:
        """Send one prompt, then recover once from a rejected or malformed reply."""

        payload = {
            "system": system,
            "user": self._section_user_prompt(user),
            "max_tokens": 1024,
            "response_format": {"type": "json_object"},
        }
        try:
            response = self._request_allowing_one_transient_retry(payload)
        except HTTPError as error:
            worker_error_code = self._worker_error_code(error)
            self._log_typed_worker_error(error, worker_error_code)
            if worker_error_code != "AI_JSON_MODE_REJECTED":
                raise self._narration_error(error) from error
        except json.JSONDecodeError:
            return self._recover_malformed_response(payload)
        except (URLError, OSError, TimeoutError, ValueError) as error:
            self._log_unavailable(error)
            raise NarrationProviderError("narration service is unavailable") from error
        else:
            try:
                proposal = self._parse_eligible_proposal(response)
            except RuntimeContractError as error:
                repaired = self._repair_fused_segments(response)
                if repaired is not None:
                    try:
                        proposal = self._parse_eligible_proposal(repaired)
                    except RuntimeContractError:
                        pass
                    else:
                        return self._accept_proposal(repaired, proposal)
                salvaged = self._salvage_malformed_segments(response, error)
                if salvaged is not None:
                    try:
                        proposal = self._parse_eligible_proposal(salvaged)
                    except RuntimeContractError as salvage_error:
                        return self._recover_malformed_response(payload, getattr(salvage_error, "hint", ""))
                    return self._accept_proposal(salvaged, proposal)
                return self._recover_malformed_response(payload, getattr(error, "hint", ""))
            return self._accept_proposal(response, proposal)

        fallback_payload = {key: value for key, value in payload.items() if key != "response_format"}
        self._record_recovery()
        try:
            response = self._request_allowing_one_transient_retry(fallback_payload)
        except HTTPError as error:
            self._log_typed_worker_error(error, self._worker_error_code(error))
            raise self._narration_error(error) from error
        except (URLError, OSError, TimeoutError, ValueError, json.JSONDecodeError) as error:
            self._log_unavailable(error)
            raise NarrationProviderError("narration service is unavailable") from error
        return self._eligible_or_narration_only(response)

    def _recover_malformed_response(self, payload: dict[str, object], hint: str = "") -> object:
        handoff_turn = self._is_authored_handoff_turn()
        correction = f" {hint}" if hint and not handoff_turn and not self._handoff_eligible_candidate_ids() else ""
        if handoff_turn:
            instruction = (
                "Your last answer was not valid. Send back only JSON. It must have segments with text in them. "
                "Do not select a fact. Do not add markdown. Do not explain. Do not repeat the request's labels.\n"
                + "\n".join(self._authored_handoff_rules())
            )
        else:
            instruction = (
                "Your last answer was not valid. Send back only JSON. It must have segments with text in them. "
                "selected_knowledge_ids must be a list. Leave it empty only when no offered candidate was earned. "
                "Do not add markdown. Do not explain. Do not repeat the request's labels. If you are not sure an ID "
                "belongs in grounding_ids, leave grounding_ids out."
            )
        recovery_payload = {**payload, "system": f"{payload['system']} {instruction}{correction}"}
        self._record_recovery()
        try:
            response = self._request_allowing_one_transient_retry(recovery_payload)
        except HTTPError as error:
            self._log_typed_worker_error(error, self._worker_error_code(error))
            raise self._narration_error(error) from error
        except (URLError, OSError, TimeoutError, ValueError, json.JSONDecodeError) as error:
            self._log_unavailable(error)
            raise NarrationProviderError("narration service is unavailable") from error
        return self._eligible_or_narration_only(response)

    def _eligible_or_narration_only(self, response: object) -> object:
        """Accept the reply, or keep only its narration when it still names knowledge it may not use.

        A provider that will not correct its selection after one guided retry
        would otherwise cost the player the turn. Returning the narration with
        no selection and no grounding cannot commit an unearned fact: the
        runtime only ever commits through an eligible package route, and the
        projection never showed this provider the ineligible unit's statement.
        A reply that cannot be parsed at all is still refused.
        """

        try:
            proposal = self._parse_eligible_proposal(response)
        except _EligibilityError:
            proposal = parse_turn_proposal(response)
            if self.last_projection and self.last_projection.handoff_deliveries:
                return self._fallback_handoff()
            narration_only = {
                "segments": [
                    {
                        "kind": segment.kind,
                        "text": segment.text,
                        **({"speaker_id": segment.speaker_id} if segment.speaker_id else {}),
                    }
                    for segment in proposal.segments
                ],
                "selected_knowledge_ids": [],
            }
            return self._accept_proposal(narration_only, parse_turn_proposal(narration_only))
        except RuntimeContractError as error:
            if self.last_projection and self.last_projection.handoff_deliveries:
                return self._fallback_handoff()
            summary = contract_error_summary(error) or "invalid proposal"
            raise NarrationProviderError(
                f"narration service returned an invalid proposal ({summary})",
                502,
                "INVALID_PROPOSAL",
            ) from error
        return self._accept_proposal(response, proposal)

    def _accept_proposal(self, response: object, proposal: TurnProposal) -> object:
        """Compose an authored handoff before the engine's normal validation path."""

        if self.authored_handoff is not None:
            proposal = self._compose_authored_handoff(proposal)
            response = proposal.model_dump(mode="json")
        else:
            composed = self._compose_staged_cue(proposal)
            if composed is not proposal:
                proposal = composed
                response = proposal.model_dump(mode="json")
        return self._cap_accepted_response(response, proposal)

    def _compose_authored_handoff(self, proposal: TurnProposal) -> TurnProposal:
        """Keep model prose ordinary, then append the package-owned delivery segment."""

        handoff = self.authored_handoff
        if handoff is None:
            return proposal
        committed_ids = (
            {item.id for item in self.last_projection.committed_knowledge}
            if self.last_projection is not None
            else set()
        )
        model_segments = tuple(
            segment.model_copy(
                update={
                    "grounding_ids": tuple(
                        grounding_id for grounding_id in segment.grounding_ids if grounding_id in committed_ids
                    )
                }
            )
            for segment in proposal.segments
        )
        delivery = NarrationSegment(
            kind="narration",
            text=handoff.delivery_text,
            grounding_ids=(handoff.candidate.id,),
        )
        selected_knowledge_ids = (handoff.candidate.id,)
        knowledge = self.state.package.knowledge_indexes.by_id.get(handoff.candidate.id)
        if (
            knowledge is not None
            and getattr(knowledge, "repeatable", False)
            and KnowledgeProjector._established(knowledge, self.state)
        ):
            selected_knowledge_ids = ()
        composed = proposal.model_copy(
            update={
                "segments": (*model_segments, delivery),
                "selected_knowledge_ids": selected_knowledge_ids,
            }
        )
        return self._auto_attribute_committed_knowledge(composed)

    def _compose_staged_cue(self, proposal: TurnProposal) -> TurnProposal:
        """Append the staged authored cue after the narrator's ordinary prose."""

        cue = next(
            (
                delivery
                for delivery in self.state.package.deliveries
                if delivery.fact_id == self.state.staged_cue_fact_id
            ),
            None,
        )
        if cue is None:
            return proposal
        if self.state.staged_cue_stage == 1 and not first_cue_is_ready(self.state, cue):
            clear_staged_cue(self.state)
            return proposal
        if (
            self.state.staged_cue_stage == 1
            and cue.skip_cue_when
            and all(predicate_matches(predicate, self.state.facts) for predicate in cue.skip_cue_when)
        ):
            return proposal
        if not staged_cue_is_eligible(self.state, cue):
            clear_staged_cue(self.state)
            return proposal
        if not staged_cue_reveal_is_reachable(self.state, cue):
            return proposal
        text = cue.escalation_text if self.state.staged_cue_stage == 2 else cue.cue_text
        if text is None:
            text = cue.cue_text
        if text is None:
            return proposal
        delivery = NarrationSegment(kind="narration", text=text)
        return proposal.model_copy(update={"segments": (*proposal.segments, delivery)})

    def _character_lines(self, player_input: str = "", brought_up: tuple[str, ...] = ()) -> list[str]:
        """Introduce present, referred-to, or story-brought-up scene participants."""

        package = self.state.package
        scene = self._current_scene()
        involved = {package.protagonist_id, *scene.participant_ids}
        named_ids = named_entity_ids(self.state, " ".join((player_input, *brought_up)))
        lines = []
        for character in package.characters:
            if character.id not in involved:
                continue
            if (
                character.id != package.protagonist_id
                and not self._is_present(character.id)
                and character.id not in named_ids
            ):
                continue
            bio = character.bio
            article = next((item for item in ("A ", "An ") if bio.startswith(item)), None)
            lines.append(
                f"{character.name} is {article.lower()}{bio[len(article) :]}" if article else f"{character.name}: {bio}"
            )
        return lines

    def _display_name(self, entity_id: str) -> str:
        """Name a speaker the way the story names them, never by runtime id."""

        npc = next((entity for entity in self.state.package.world.npcs if entity.id == entity_id), None)
        return npc.name if npc else entity_id

    def _player_lines(self, user: dict[str, object]) -> list[str]:
        """Render the player's command and any subclass-provided turn lines."""

        player_input = str(user.get("player_input", "")).strip()
        return [player_input] if player_input else []

    def _speaker_constraint_lines(self, speakers: object, player_input: str = "") -> list[str]:
        """List one line per speaker per statement when present or named.

        Grouping moved the narrator's lead-in, so each speaker and statement
        gets its own line.
        """

        if not isinstance(speakers, dict):
            return []
        named_ids = named_entity_ids(self.state, player_input)
        lines = []
        for speaker_id, speaker in speakers.items():
            if speaker_id == self.state.package.protagonist_id or not isinstance(speaker, dict):
                continue
            if not self._is_present(speaker_id) and speaker_id not in named_ids:
                continue
            for item in speaker.get("sayable_knowledge", []):
                lines.append(
                    f"{self._display_name(speaker_id)} may say this aloud: {item.get('spoken', item['statement'])}"
                )
        return lines

    def _section_user_prompt(self, user: dict[str, object]) -> str:
        """Render turn context as the authored roleplay sections.

        Each item is one whole line: an authored paragraph is never split
        across entries, and no section that has nothing to say is printed.
        """

        scene: list[str] = []
        earlier_in_story: list[str] = []
        constraints: list[str] = []
        brought_up: list[str] = []
        handoff_turn = self._is_authored_handoff_turn()
        scene_entry = user.get("scene_entry")
        objective = self._current_scene().objective if not isinstance(scene_entry, dict) else None

        def paragraphs(text: str) -> list[str]:
            """One entry per authored line, each kept whole."""

            return [line.strip() for line in _plain(text).splitlines() if line.strip()]

        if isinstance(scene_entry, dict):
            scene.append(f"The scene takes place at {scene_entry['location']}.")
            objective = str(scene_entry["objective"])
            brought_up.append(objective)
            scene.append(f"{scene_entry['protagonist']}'s objective is to {objective[0].lower()}{objective[1:]}.")
            scene.extend(paragraphs(scene_entry["entry_text"]))
            for detail in scene_entry["opening_beat"].get("details", []):
                scene.extend(paragraphs(detail))

        context = user.get("knowledge_context", {})
        player = context.get("player", {}) if isinstance(context, dict) else {}
        offered_ids = {candidate.id for candidate in self._model_candidates()}
        if isinstance(player, dict) and player:
            where = player.get("where")
            if isinstance(where, str) and where:
                scene.extend(where.splitlines())
            scene.extend(paragraphs(player["scene_frame"]))
            pressure = str(player["pressure"])
            if isinstance(scene_entry, dict) or _outline_words(pressure) != _outline_words(objective):
                scene.append(f"What presses on {self._protagonist_name()} now: {pressure}")
            brought_up.append(pressure)
            scene_setting = user.get("scene_setting")
            if isinstance(scene_setting, dict):
                for beat in scene_setting.get("beats", []):
                    if not isinstance(beat, dict):
                        continue
                    if (self.prompt_variant or {}).get("beat_delivery") == "prose":
                        scene.extend(paragraphs(beat["prose"]))
                    else:
                        for detail in beat.get("details", []):
                            scene.extend(paragraphs(detail))
            for item in player.get("committed_knowledge", []):
                if item.get("id") in (*player.get("scene_hidden_ids", []), *player.get("rested_ids", [])):
                    continue
                brought_up.append(item["statement"])
                definition = self.state.package.knowledge_indexes.by_id.get(item.get("id"))
                if definition is not None and self.state.current_scene_id not in definition.available_in_scenes:
                    earlier_in_story.append(item["statement"])
                else:
                    scene.append(item["statement"])
            if not handoff_turn:
                for candidate in player.get("candidates", []):
                    if candidate.get("id") not in offered_ids:
                        continue
                    constraints.append(f"Candidate {candidate['id']}. The player does not know this yet.")
                    earn_when = candidate.get("earn_when")
                    if isinstance(earn_when, str) and earn_when:
                        constraints.append(f"Earn it when the player {earn_when}.")
                    constraints.append(f"What the player learns: {candidate['statement']}")
                    selection_instruction = (
                        f"If the player earns it, state what they learn. Put {candidate['id']} "
                        "in selected_knowledge_ids."
                    )
                    if (self.prompt_variant or {}).get("model_grounding", True):
                        selection_instruction = (
                            f"If the player earns it, state what they learn. Put {candidate['id']} "
                            "in selected_knowledge_ids "
                            f"and in the grounding_ids for that text."
                        )
                    constraints.append(selection_instruction)
                    for group in candidate.get("must_convey", []):
                        if group:
                            constraints.append(f"If you reveal {candidate['id']}, you must say this: {group[0]}")
        if isinstance(context, dict):
            speakers = context.get("speakers", {})
            constraints.extend(self._speaker_constraint_lines(speakers, str(user.get("player_input", ""))))
            if isinstance(speakers, dict):
                for speaker in speakers.values():
                    if not isinstance(speaker, dict):
                        continue
                    brought_up.extend(item["statement"] for item in speaker.get("sayable_knowledge", []))
        rules = user.get("_rules", [])
        constraints.extend(rule for rule in rules if isinstance(rule, str))
        player_lines = self._player_lines(user)

        blocks = []
        for heading, items in (
            (
                "CHARACTERS",
                self._character_lines(
                    player_input=str(user.get("player_input", "")),
                    brought_up=tuple(brought_up),
                ),
            ),
            ("SCENE", scene),
            ("EARLIER IN THE STORY", earlier_in_story),
            ("CONSTRAINTS", constraints),
            ("PLAYER", player_lines),
        ):
            if items:
                blocks.append("\n".join([f"{heading}:", *(f"- {item}" for item in items)]))
        return "\n\n".join(blocks)

    def _cap_accepted_response(self, response: object, proposal: TurnProposal) -> object:
        """Bound accepted narration while retaining an out-of-band reveal segment."""

        if (
            len(proposal.segments) <= MAX_TURN_SEGMENTS
            and not self.grounding_attributions
            and parse_turn_proposal(response) == proposal
        ):
            return response
        kept = list(proposal.segments[:MAX_TURN_SEGMENTS])
        if proposal.selected_knowledge_ids:
            selected_id = proposal.selected_knowledge_ids[0]
            delivering = next(
                (segment for segment in proposal.segments if selected_id in segment.grounding_ids),
                None,
            )
            if delivering is not None and delivering not in kept:
                kept.append(delivering)
        self.state.last_turn_delivery = self.state.last_turn_delivery.model_copy(update={"segments_truncated": True})
        return {
            "segments": [segment.model_dump(mode="json") for segment in kept],
            "selected_knowledge_ids": list(proposal.selected_knowledge_ids),
        }

    def _repair_fused_segments(self, response: object) -> dict[str, object] | None:
        """Split typed narration objects that also contain fused narration text."""

        payload = response
        if isinstance(payload, dict) and "response" in payload:
            payload = payload["response"]
        if isinstance(payload, dict) and "content" in payload:
            payload = payload["content"]
        if not isinstance(payload, dict) or not isinstance(payload.get("segments"), list):
            return None

        repaired_segments: list[object] = []
        repaired_shapes: list[str] = []
        for segment in payload["segments"]:
            if not isinstance(segment, dict):
                repaired_segments.append(segment)
                continue
            kind = segment.get("kind")
            text = segment.get("text")
            narration = segment.get("narration")
            extra_keys = set(segment) - {"kind", "text", "speaker_id", "grounding_ids"}
            qualifies = (
                isinstance(kind, str)
                and kind in {"narration", "dialogue", "action"}
                and isinstance(text, str)
                and bool(text.strip())
                and isinstance(narration, str)
                and bool(narration.strip())
                and "narration" in extra_keys
                and all(
                    isinstance(key, str) and not any(ch.isalnum() for ch in key) for key in extra_keys - {"narration"}
                )
            )
            if not qualifies:
                repaired_segments.append(segment)
                continue
            first = {key: segment[key] for key in ("kind", "text", "speaker_id", "grounding_ids") if key in segment}
            repaired_segments.extend((first, {"kind": "narration", "text": narration}))
            repaired_shapes.append(self._segment_shape(segment))

        if not repaired_shapes:
            return None
        selected = payload.get("selected_knowledge_ids", [])
        if not isinstance(selected, list) or not all(isinstance(item, str) for item in selected):
            return None
        valid_segments = []
        for segment in repaired_segments:
            with suppress(Exception):  # provider values are untrusted
                valid_segments.append(NarrationSegment.model_validate(segment))
        grounded = {item for segment in valid_segments for item in segment.grounding_ids}
        if any(knowledge_id not in grounded for knowledge_id in selected):
            return None

        logger.warning(
            "Narration reply repaired %d fused segment object(s) with shape(s)=%s (worker host=%s)",
            len(repaired_shapes),
            ",".join(repaired_shapes),
            urlsplit(self.worker_url).hostname,
        )
        return {**payload, "segments": repaired_segments}

    def _salvage_malformed_segments(self, response: object, error: RuntimeContractError) -> dict[str, object] | None:
        """Keep valid segment objects from a proposal with malformed array entries.

        This is deliberately limited to the first provider reply.  A selected
        reveal is only salvageable when its grounding survives in a valid
        segment; otherwise retaining the selection would commit knowledge the
        player never saw.
        """

        payload = response
        if isinstance(payload, dict) and "response" in payload:
            payload = payload["response"]
        if isinstance(payload, dict) and "content" in payload:
            payload = payload["content"]
        if not isinstance(payload, dict) or not isinstance(payload.get("segments"), list):
            return None

        raw_segments = payload["segments"]
        valid_segments: list[NarrationSegment] = []
        valid_raw_segments: list[dict[str, object]] = []
        dropped_shapes: list[str] = []
        for segment in raw_segments:
            try:
                parsed_segment = NarrationSegment.model_validate(segment)
            except Exception:  # noqa: BLE001 - provider values are untrusted
                dropped_shapes.append(self._segment_shape(segment))
            else:
                valid_segments.append(parsed_segment)
                valid_raw_segments.append(segment)
        if not dropped_shapes or not valid_segments:
            return None

        selected = payload.get("selected_knowledge_ids", [])
        if not isinstance(selected, list) or not all(isinstance(item, str) for item in selected):
            return None
        grounded = {item for segment in valid_segments for item in segment.grounding_ids}
        if any(knowledge_id not in grounded for knowledge_id in selected):
            return None

        self.state.last_turn_delivery = self.state.last_turn_delivery.model_copy(
            update={"segments_dropped": len(dropped_shapes)}
        )
        self._log_segment_salvage(error, len(dropped_shapes), tuple(dropped_shapes))
        return {
            "segments": valid_raw_segments,
            "selected_knowledge_ids": selected,
        }

    @staticmethod
    def _segment_shape(value: object) -> str:
        if isinstance(value, dict):
            keys = ",".join(sorted(str(key) for key in value))
            kind = value.get("kind")
            if isinstance(kind, str) and kind not in {"narration", "dialogue", "action"}:
                safe_kind = re.sub(r"[\s\x00-\x1f\x7f-\x9f]+", " ", kind)[:40]
                return f"object(keys={keys};kind={safe_kind!r})"
            return f"object(keys={keys})"
        return type(value).__name__

    def _log_segment_salvage(self, error: RuntimeContractError, count: int, shapes: tuple[str, ...]) -> None:
        cause = error.__cause__
        logger.warning(
            "Narration reply contained malformed segments; dropped %d segment(s) with shape(s)=%s "
            "(worker host=%s; underlying exception type=%s; message=%s)",
            count,
            ",".join(shapes),
            urlsplit(self.worker_url).hostname,
            type(cause).__name__ if cause is not None else type(error).__name__,
            contract_error_summary(error) or self._safe_error_message(error),
        )

    def _parse_eligible_proposal(self, response: object) -> TurnProposal:
        self.grounding_attributions = ()
        self.model_selected_knowledge_ids = ()
        self.model_grounding_ids = ()
        proposal = parse_turn_proposal(response)
        self.model_selected_knowledge_ids = tuple(proposal.selected_knowledge_ids)
        self.model_grounding_ids = tuple(
            sorted({grounding_id for segment in proposal.segments for grounding_id in segment.grounding_ids})
        )
        projection = self.last_projection
        if projection is None:
            raise RuntimeContractError("knowledge projection is unavailable")
        if self.authored_handoff is not None:
            return self._ordinary_handoff_proposal(proposal, projection)
        handoff_ids = self._handoff_eligible_candidate_ids()
        selected_handoff_ids = set(proposal.selected_knowledge_ids) & handoff_ids
        if selected_handoff_ids:
            raise _EligibilityError(
                "selected knowledge is owned by the runtime",
                "You selected a runtime-owned reveal that this turn did not offer. Resend the same narration "
                "with selected_knowledge_ids as an empty list and no grounding_ids, revealing nothing new.",
            )
        # This pre-check must mirror every provider-facing rule in SelectedRevealResolver.resolve;
        # a rule missing here becomes a hard turn failure in the browser instead of one recovery.
        if len(proposal.selected_knowledge_ids) > 1:
            raise _EligibilityError(
                "at most one knowledge selection is allowed per turn",
                f"You selected {', '.join(sorted(proposal.selected_knowledge_ids))}. Resend the same narration with "
                "selected_knowledge_ids holding at most one of those IDs, or an empty list to reveal nothing.",
            )
        proposal = self._auto_select_unambiguous_candidate(proposal)
        proposal = self._auto_attribute_committed_knowledge(proposal)
        candidate_ids = {candidate.id for candidate in self._legacy_projection_candidates()}
        ineligible = sorted(
            {knowledge_id for knowledge_id in proposal.selected_knowledge_ids if knowledge_id not in candidate_ids}
        )
        if ineligible:
            # Steer to the one response that is always valid. Offering a menu invites the model to
            # keep reaching for the reveal the player's intent implies, which fails the turn again.
            alternative = (
                f" Only if one of [{', '.join(sorted(candidate_ids))}] genuinely fits this moment may you select "
                "exactly one of those instead."
                if candidate_ids
                else " This turn offers no candidates at all."
            )
            raise _EligibilityError(
                "selected knowledge is not eligible for this turn",
                f"You selected {', '.join(ineligible)}, which this turn does not offer. Resend the same narration "
                "with selected_knowledge_ids as an empty list and no grounding_ids, revealing nothing new."
                + alternative,
            )
        # The runtime rejects a turn whose grounding is neither committed nor selected; catching it
        # here spends the transport's single recovery instead of failing the player's turn.
        groundable = {item.id for item in self.last_projection.committed_knowledge} | set(
            proposal.selected_knowledge_ids
        )
        ungroundable = sorted(
            {
                grounding_id
                for segment in proposal.segments
                for grounding_id in segment.grounding_ids
                if grounding_id not in groundable
            }
        )
        if ungroundable:
            if set(ungroundable) & handoff_ids:
                raise _EligibilityError(
                    "segment grounding names a runtime-owned reveal",
                    "You grounded a segment on a runtime-owned reveal that this turn did not offer. Resend the same "
                    "narration with an empty grounding_ids list.",
                )
            raise _EligibilityError(
                "segment grounding is not committed or selected knowledge",
                f"You grounded a segment on {', '.join(ungroundable)}, which is neither committed knowledge nor a "
                "candidate you selected. Resend the same narration with an empty grounding_ids list; only if that ID "
                "is one of this turn's candidates may you instead place it in selected_knowledge_ids.",
            )
        candidates = {candidate.id: candidate for candidate in self._legacy_projection_candidates()}
        # Selecting a reveal without telling it commits the fact silently: the scene's exit
        # unlocks and the player is moved somewhere the narration gave them no reason to go.
        # When the prose proves the reveal, derive the missing bookkeeping from that evidence.
        grounded = {grounding_id for segment in proposal.segments for grounding_id in segment.grounding_ids}
        undelivered = sorted(
            {knowledge_id for knowledge_id in proposal.selected_knowledge_ids if knowledge_id not in grounded}
        )
        if undelivered:
            candidate = candidates[undelivered[0]]
            derived_segments = (
                derive_grounding(candidate.must_convey, proposal.segments)
                if candidate.must_convey
                else derive_statement_grounding(candidate.statement, proposal.segments)
            )
            if derived_segments:
                self.grounding_attributions = tuple(undelivered)
                proposal = proposal.model_copy(
                    update={
                        "segments": tuple(
                            segment.model_copy(update={"grounding_ids": (*segment.grounding_ids, *undelivered)})
                            if any(segment is derived_segment for derived_segment in derived_segments)
                            else segment
                            for segment in proposal.segments
                        )
                    }
                )
            grounded = {grounding_id for segment in proposal.segments for grounding_id in segment.grounding_ids}
            undelivered = sorted(
                {knowledge_id for knowledge_id in proposal.selected_knowledge_ids if knowledge_id not in grounded}
            )
        if undelivered:
            raise _EligibilityError(
                "selected knowledge must be grounded in the segment that reveals it",
                f"You selected {', '.join(undelivered)} but no segment is grounded on it, so the player would never "
                "learn it. Resend with a segment whose text actually states what that reveal says, listing that ID "
                "in its grounding_ids - or, if the player has not earned it yet, with selected_knowledge_ids empty.",
            )
        for knowledge_id in proposal.selected_knowledge_ids:
            candidate = candidates[knowledge_id]
            grounded_text = " ".join(
                segment.text for segment in proposal.segments if knowledge_id in segment.grounding_ids
            )
            missing = unconveyed_terms(candidate.must_convey, grounded_text)
            if missing:
                self._record_misses((knowledge_id,))
                missing_text = ", ".join(missing)
                raise _EligibilityError(
                    f"selected knowledge does not convey: {missing_text}",
                    f"You selected {knowledge_id}, but its grounded narration is missing: {missing_text}. "
                    "Resend with a segment whose text conveys every must_convey group for that candidate and lists "
                    f"{knowledge_id} in its grounding_ids, or use an empty selected_knowledge_ids list.",
                )
        missing_handoff = self._missing_handoff_terms(proposal.narration)
        if missing_handoff:
            deliveries = self.last_projection.handoff_deliveries if self.last_projection else ()
            self._record_misses(
                tuple(
                    delivery.fact_id
                    for delivery in deliveries
                    if unconveyed_terms(delivery.must_convey, proposal.narration)
                )
            )
            missing_text = ", ".join(missing_handoff)
            raise _EligibilityError(
                f"handoff narration does not convey: {missing_text}",
                "This is a HANDOFF turn. Your narration must convey every missed handoff group: "
                f"{missing_text}. Keep the player's direct response and write the declared intervention; do not "
                "select facts or a transition.",
            )
        return proposal

    def _ordinary_handoff_proposal(self, proposal: TurnProposal, projection: TurnKnowledgeContext) -> TurnProposal:
        """Drop model selection work while retaining safe committed grounding."""

        committed_ids = {item.id for item in projection.committed_knowledge}
        filtered_segments = tuple(
            segment.model_copy(
                update={
                    "grounding_ids": tuple(
                        grounding_id for grounding_id in segment.grounding_ids if grounding_id in committed_ids
                    )
                }
            )
            for segment in proposal.segments
        )
        proposal = proposal.model_copy(update={"segments": filtered_segments})
        proposal = self._auto_attribute_committed_knowledge(proposal)
        return proposal.model_copy(update={"selected_knowledge_ids": ()})

    def _auto_select_unambiguous_candidate(self, proposal: TurnProposal) -> TurnProposal:
        """Select one reveal only when the narration itself proves exactly one candidate.

        This is a narrow harness repair for a small narrator that often describes
        an earned reveal but leaves its bookkeeping empty. It is safe only when:

        1. the candidate is in this turn's offered list;
        2. its non-empty ``must_convey`` groups are all present in the prose;
        3. exactly one offered candidate passes that test; and
        4. the normal selection, effect, and narration-safety checks still run.

        A variation can disable this rule for a controlled baseline comparison.
        """

        if (
            self.last_projection is None
            or proposal.selected_knowledge_ids
            or self.prompt_variant is not None
            and self.prompt_variant.get("auto_select_unambiguous_candidates", True) is False
        ):
            return proposal

        matches = []
        for candidate in self._legacy_projection_candidates():
            groups = tuple(group for group in candidate.must_convey if group)
            if not groups:
                continue
            matches.append((candidate, derive_grounding(groups, proposal.segments)))
        matches = [(candidate, segments) for candidate, segments in matches if segments]
        if len(matches) != 1:
            return proposal

        candidate, derived_segments = matches[0]
        segments = tuple(
            segment.model_copy(update={"grounding_ids": (*segment.grounding_ids, candidate.id)})
            if any(segment is derived_segment for derived_segment in derived_segments)
            and candidate.id not in segment.grounding_ids
            else segment
            for segment in proposal.segments
        )
        return proposal.model_copy(update={"segments": segments, "selected_knowledge_ids": (candidate.id,)})

    def _auto_attribute_committed_knowledge(self, proposal: TurnProposal) -> TurnProposal:
        """Repair omitted grounding for unambiguous, already-committed terms."""

        if self.last_projection is None:
            return proposal

        committed_ids = {item.id for item in self.last_projection.committed_knowledge}
        handoff_candidate_id = self.authored_handoff.candidate.id if self.authored_handoff is not None else None
        indexes = self.state.package.knowledge_indexes
        multi_word_terms = {term for term in indexes.term_to_knowledge if len(term.split()) > 1}
        changed = False
        segments: list[NarrationSegment] = []
        for segment in proposal.segments:
            normalized_text = " ".join(segment.text.casefold().split())
            new_ids: set[str] = set()
            for term in multi_word_terms:
                normalized_term = " ".join(term.casefold().split())
                if not _compiled(rf"(?<!\w){re.escape(normalized_term)}(?!\w)").search(normalized_text):
                    continue
                owners = set(indexes.term_to_knowledge[term]) & committed_ids
                if (
                    not owners
                    and handoff_candidate_id is not None
                    and handoff_candidate_id in indexes.term_to_knowledge[term]
                ):
                    owners = {handoff_candidate_id}
                if len(owners) == 1:
                    owner = next(iter(owners))
                    if owner not in segment.grounding_ids:
                        new_ids.add(owner)
            if not new_ids:
                segments.append(segment)
                continue
            changed = True
            segments.append(segment.model_copy(update={"grounding_ids": (*segment.grounding_ids, *sorted(new_ids))}))

        return proposal.model_copy(update={"segments": tuple(segments)}) if changed else proposal

    def _missing_handoff_terms(self, narration: str) -> tuple[str, ...]:
        deliveries = self.last_projection.handoff_deliveries if self.last_projection else ()
        missing: list[str] = []
        for delivery in deliveries:
            missing.extend(unconveyed_terms(delivery.must_convey, narration))
        return tuple(missing)

    def _fallback_handoff(self) -> dict[str, object]:
        deliveries = self.last_projection.handoff_deliveries if self.last_projection else ()
        self.state.last_turn_delivery = self.state.last_turn_delivery.model_copy(update={"fallback_used": True})
        return {
            "segments": [{"kind": "narration", "text": delivery.fallback_text} for delivery in deliveries],
            "selected_knowledge_ids": [],
        }

    def _record_misses(self, ids: tuple[str, ...]) -> None:
        existing = self.state.last_turn_delivery.must_convey_misses
        additions = tuple(item for item in ids if item not in existing)
        if additions:
            self.state.last_turn_delivery = self.state.last_turn_delivery.model_copy(
                update={"must_convey_misses": (*existing, *additions)}
            )

    def _record_recovery(self) -> None:
        self.recovery_count += 1
        self.state.last_turn_delivery = self.state.last_turn_delivery.model_copy(update={"recovery_used": True})

    def _speaker_contexts(self, player_input: str) -> dict[str, dict[str, object]]:
        """Send each speaker only what bounds their dialogue.

        A speaker context exists so an NPC says nothing it could not know. A
        second full projection per speaker - scene frame, candidates, entity
        lists and all - multiplies the request without telling the model
        anything it cannot already read in the player context. Participants
        are offered only when the authored scene beats portray them acting or
        speaking in person; mentions limited to absence, captivity, evidence,
        possessions, or recordings do not establish presence. The protagonist
        is always present. This derives presence from authored prose and
        package entity aliases, rather than a character-name allowlist.
        """

        scene = self._current_scene()
        npc_ids = {item.id for item in self.state.package.world.npcs}
        knowledge_by_id = {item.id: item for item in self.state.package.knowledge.knowledge}
        contexts = {}
        for speaker_id in scene.participant_ids:
            if speaker_id not in npc_ids or not self._is_present(speaker_id):
                continue
            sayable = []
            for item in self.projector.project(self.state, speaker_id, player_input).sayable_knowledge:
                authored = knowledge_by_id[item.id]
                if authored.speaker_text and speaker_id not in authored.speaker_text:
                    continue
                sayable.append(
                    {
                        "id": item.id,
                        "statement": item.statement,
                        **({"spoken": authored.speaker_text[speaker_id]} if authored.speaker_text else {}),
                    }
                )
            contexts[speaker_id] = {"sayable_knowledge": sayable}
        return contexts

    def _is_present(self, speaker_id: str) -> bool:
        """Placement in the protagonist's area tree makes a speaker present.

        Otherwise, infer presence from beat prose with the evidence-inheritance rule.
        """

        if speaker_id == self.state.package.protagonist_id:
            return True
        world = world_for(self.state.package, self.state.facts)
        if world.together(self.state.package.protagonist_id, speaker_id):
            return True
        entity = next(item for item in self.state.package.world.npcs if item.id == speaker_id)
        aliases = (entity.name, *entity.aliases)
        prose = " ".join(beat.prose for beat in self._scene().beats.values())
        return _speaker_present_in_prose(prose, aliases)

    def _current_scene(self) -> SceneMetadata:
        return self._scene().metadata

    def _current_beat(self) -> SceneBeat:
        return self._scene().opening_beat

    def _scene(self) -> Scene:
        return next(item for item in self.state.package.scenes if item.metadata.scene_id == self.state.current_scene_id)

    def _request_allowing_one_transient_retry(self, payload: dict[str, object]) -> object:
        """Retry once when the connection itself fails, never on an answered request.

        A momentary connection failure is not the provider refusing the turn, but
        it reached the player as a lost turn all the same, and it ended a
        thirty-turn playthrough on its third turn. An answered request - any
        HTTPError, or a body that is not JSON - is left alone, because those are
        handled by the typed-error and recovery paths above.
        """

        try:
            return self._request(payload)
        except HTTPError:
            raise
        except (TimeoutError, URLError, OSError) as first_failure:
            if _is_timeout(first_failure):
                raise
            try:
                return self._request(payload)
            except HTTPError:
                raise
            except (TimeoutError, URLError, OSError) as error:
                raise error from first_failure

    def _request_item_facts(self, payload: dict[str, object]) -> object:
        """Send a name-matching request against the separate item-facts budget."""

        request_payload = {**payload, _REQUEST_BUDGET_FIELD: "item_facts"}
        self.last_item_facts_hedge = None
        self._reserve_request_budget("item_facts")

        def send() -> object:
            self._request_budget_reservation.item_facts = True
            try:
                return CloudflareTurnProvider._request(self, request_payload)
            finally:
                self._request_budget_reservation.item_facts = False

        result = hedged_call(
            send,
            delay_s=configured_hedge_delay(HEDGE_DELAY_SECONDS),
            timeout_s=float(getenv("CLOUDFLARE_TIMEOUT", str(REQUEST_TIMEOUT_SECONDS))),
        )
        self.last_item_facts_hedge = result
        return result.value

    def _reserve_request_budget(self, request_budget: object) -> None:
        if request_budget == "item_facts":
            if (
                self._turn_item_facts_request_count is not None
                and self._turn_item_facts_request_count >= ITEM_FACTS_REQUEST_BUDGET
            ):
                raise NarrationProviderError(
                    "item-facts request budget exhausted",
                    503,
                    "ITEM_FACTS_REQUEST_BUDGET_EXHAUSTED",
                )
        elif request_budget == "narration":
            if self._turn_request_count is not None and self._turn_request_count >= TURN_REQUEST_BUDGET:
                raise NarrationProviderError(
                    "narration request budget exhausted",
                    503,
                    "NARRATION_REQUEST_BUDGET_EXHAUSTED",
                )
        else:
            raise ValueError(f"unknown request budget: {request_budget!r}")
        self.request_count += 1
        if request_budget == "item_facts" and self._turn_item_facts_request_count is not None:
            self._turn_item_facts_request_count += 1
        elif self._turn_request_count is not None:
            self._turn_request_count += 1

    def _request(self, payload: dict[str, object]) -> object:
        wire_payload = self._prepare_request(payload)
        request_budget = payload.get(_REQUEST_BUDGET_FIELD, "narration")
        if request_budget == "narration":
            self.last_narration_hedge = None
            result = hedged_request.hedged_call(
                lambda: self._send_http(wire_payload),
                delay_s=_configured_narration_hedge_delay(NARRATION_HEDGE_DELAY_S),
                timeout_s=float(getenv("CLOUDFLARE_TIMEOUT", str(REQUEST_TIMEOUT_SECONDS))),
            )
            self.last_narration_hedge = result
            response_body = result.value
        else:
            response_body = self._send_http(wire_payload)
        return self._decode_response(response_body)

    def _prepare_request(self, payload: dict[str, object]) -> dict[str, object]:
        request_budget = payload.get(_REQUEST_BUDGET_FIELD, "narration")
        wire_payload = {key: value for key, value in payload.items() if key != _REQUEST_BUDGET_FIELD}
        reserved = request_budget in {"item_facts", "narration"} and getattr(
            self._request_budget_reservation, request_budget, False
        )
        if not reserved:
            self._reserve_request_budget(request_budget)
        self.last_prompt = {"system": wire_payload["system"], "user": wire_payload["user"]}
        return wire_payload

    def _send_http(self, wire_payload: dict[str, object]) -> bytes:
        headers = {
            "Content-Type": "application/json",
            "User-Agent": BROWSER_USER_AGENT,
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        request = Request(self.worker_url, data=json.dumps(wire_payload).encode(), headers=headers, method="POST")
        with urlopen(request, timeout=float(getenv("CLOUDFLARE_TIMEOUT", str(REQUEST_TIMEOUT_SECONDS)))) as response:  # noqa: S310
            return response.read()

    def _decode_response(self, response_body: bytes) -> object:
        body = json.loads(response_body)
        if isinstance(body, dict) and body.get("status") == "error":
            raise NarrationProviderError(str(body.get("message", "narration service failed")), 502)
        if isinstance(body, dict) and isinstance(body.get("narration"), str):
            body = self._decode_narration(body["narration"])
        return self._clean_reply(body)

    def _clean_reply(self, reply: object) -> object:
        """Drop empty unknown fields from narration replies to avoid needless retries."""
        if not isinstance(reply, dict) or "segments" not in reply:
            return reply
        cleaned = dict(reply)
        for key, value in reply.items():
            if key not in self.allowed_reply_keys and value in ([], {}, "", None):
                del cleaned[key]
                self.reply_keys_dropped[key] = self.reply_keys_dropped.get(key, 0) + 1
        return cleaned

    def _decode_narration(self, narration: str) -> object:
        """Parse the reply, keeping its finished segments when the model was cut off mid-word.

        A reply that overruns max_tokens arrives as usable prose inside invalid
        JSON, and re-asking costs a second overrun as often as it buys a shorter
        one: that is how a turn became a 503 rather than a turn. The segments the
        model did finish are worth keeping, and keeping them commits nothing on
        its own - selection, grounding and must_convey are all still judged
        afterwards on whatever survives.
        """

        try:
            return json.loads(narration)
        except json.JSONDecodeError:
            repaired = escape_stray_quotes(narration)
            if repaired != narration:
                try:
                    decoded = json.loads(repaired)
                except json.JSONDecodeError:
                    pass
                else:
                    logger.warning(
                        "Narration reply had unescaped quotes; repaired (worker host=%s)",
                        urlsplit(self.worker_url).hostname,
                    )
                    return decoded
            extracted = extract_json_object(narration)
            if extracted is not None:
                logger.warning(
                    "Narration reply had text around its JSON; kept the object (worker host=%s)",
                    urlsplit(self.worker_url).hostname,
                )
                return extracted
            candidate_narration = repaired if repaired != narration else narration
            completed = self._complete_truncated_json(candidate_narration)
            if completed is not None:
                return completed
            salvaged = self._salvage_truncated_json(candidate_narration)
            if salvaged is None:
                raise
            logger.warning(
                "Narration reply was truncated; kept %d finished segment(s) (worker host=%s)",
                len(salvaged["segments"]),
                urlsplit(self.worker_url).hostname,
            )
            self._record_recovery()
            return salvaged

    @staticmethod
    def _complete_truncated_json(narration: str) -> dict[str, object] | None:
        """Complete a reply that only lacks its closing JSON delimiters."""

        closers = {"{": "}", "[": "]"}
        stack: list[str] = []
        in_string = False
        escaped = False
        for char in narration:
            if in_string:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    in_string = False
                continue
            if char == '"':
                in_string = True
            elif char in closers:
                stack.append(char)
            elif char in "]}" and (not stack or closers[stack[-1]] != char):
                return None
            elif char in "]}":
                stack.pop()
        if in_string:
            return None
        try:
            candidate = json.loads(narration + "".join(closers[char] for char in reversed(stack)))
        except json.JSONDecodeError:
            return None
        return candidate if isinstance(candidate, dict) else None

    @staticmethod
    def _salvage_truncated_json(narration: str) -> dict[str, object] | None:
        """Close the reply at its last finished segment, or give up.

        Truncation lands inside the segments array, so every candidate cut point
        is the end of an object. Walking those backwards finds the longest
        prefix that closes into a whole TurnProposal.
        """

        for end in reversed([index for index, char in enumerate(narration) if char == "}"]):
            for suffix in ("]}", "}]}"):
                try:
                    candidate = json.loads(narration[: end + 1] + suffix)
                except json.JSONDecodeError:
                    continue
                if isinstance(candidate, dict) and candidate.get("segments"):
                    return candidate
        return None

    def _log_unavailable(self, error: BaseException) -> None:
        logger.warning(
            "Narration service unavailable (worker host=%s; underlying exception type=%s; message=%s)",
            urlsplit(self.worker_url).hostname,
            type(error).__name__,
            self._safe_error_message(error),
            exc_info=True,
        )

    def _log_typed_worker_error(self, error: HTTPError, worker_error_code: str) -> None:
        logger.warning(
            "Narration worker returned a typed error (worker host=%s; underlying exception type=%s; message=%s; "
            "worker error code=%s)",
            urlsplit(self.worker_url).hostname,
            type(error).__name__,
            self._safe_error_message(error),
            worker_error_code or "UNKNOWN",
            exc_info=True,
        )

    @staticmethod
    def _safe_error_message(error: BaseException) -> str:
        if isinstance(error, (HTTPError, URLError)):
            return str(error.reason)
        return str(error)

    @staticmethod
    def _worker_error_code(error: HTTPError) -> str:
        cached_code = getattr(error, "_freytag_worker_error_code", None)
        if isinstance(cached_code, str):
            return cached_code
        header_code = CloudflareTurnProvider._error_header(error, "X-Narration-Error-Code")
        if header_code:
            error._freytag_worker_error_code = header_code
            return header_code
        try:
            body = json.loads(error.read())
        except (OSError, ValueError, json.JSONDecodeError):
            code = ""
        else:
            if isinstance(body, dict) and body.get("detail") == "rate limit exceeded":
                code = "RATE_LIMITED"
            else:
                code = str(body.get("code", "")) if isinstance(body, dict) else ""
        error._freytag_worker_error_code = code
        return code

    @classmethod
    def _narration_error(cls, error: HTTPError) -> NarrationProviderError:
        code = cls._worker_error_code(error) or "UNKNOWN"
        trace_id = cls._error_header(error, "X-Trace-ID")
        worker_revision = cls._error_header(error, "X-Worker-Revision")
        if code == "AI_DAILY_BUDGET_EXCEEDED":
            return NarrationProviderError(
                "the game has reached its daily limit; try again after 00:00 UTC",
                429,
                code,
                trace_id,
                worker_revision,
            )
        if code in {"AI_QUOTA_EXCEEDED", "AI_CAPACITY_EXCEEDED"}:
            return NarrationProviderError("narration service is at capacity", 429, code, trace_id, worker_revision)
        if code and 400 <= error.code < 500:
            return NarrationProviderError(
                "narration service rejected the turn", error.code, code, trace_id, worker_revision
            )
        return NarrationProviderError(
            "narration service rejected the turn", 429 if error.code == 429 else 502, code, trace_id, worker_revision
        )

    @staticmethod
    def _error_header(error: HTTPError, name: str) -> str:
        return str(error.headers.get(name, "")).strip() if error.headers else ""
