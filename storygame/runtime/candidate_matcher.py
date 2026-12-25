"""High-precision action evidence matching for future candidate experiments.

This module deliberately has no dependency on runtime state, package loading,
or turn resolution. It cannot select knowledge, change facts, or influence a
prompt. Its only question is whether authored evidence identifies exactly one
candidate from a supplied set. Closed synonym classes expand authored action
groups, while the rest of the matching rules remain exact and conservative.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from storygame.runtime.knowledge import RevealCandidate


@dataclass(frozen=True)
class ActionEvidenceCandidate:
    """One candidate's complete, package-authored action evidence.

    Every group is required. A group holds declared phrases; one of them or a
    member of its closed synonym class must occur as a whole phrase.
    """

    id: str
    required_groups: tuple[tuple[str, ...], ...]
    repeatable: bool = False


@dataclass(frozen=True)
class AuthoredHandoff:
    """One projected candidate and the delivery text authored for its handoff."""

    candidate: RevealCandidate
    delivery_text: str
    # Unmarked handoffs are deliberately treated as semantic for privilege checks.
    source: Literal["exact", "semantic"] = "semantic"


_NEGATIONS = frozenset({"avoid", "cannot", "can't", "do", "don't", "never", "no", "not", "without"})
_RETRACTION_WORDS = frozenset(
    {"mind", "nevermind", "wait", "stop", "bother", "cancel", "forget", "undo", "hold", "kidding", "joking", "scratch"}
)

_SYNONYM_CLASSES = (
    frozenset(
        {
            "examine",
            "inspect",
            "search",
            "look",
            "check",
            "study",
            "investigate",
            "explore",
            "observe",
            "scan",
            "survey",
            "probe",
            "feel",
            "rummage",
            "look at",
            "look through",
            "look into",
            "go through",
            "rifle through",
            "sift through",
        }
    ),
    frozenset({"read", "review", "peruse", "go over", "study"}),
    frozenset({"take", "grab", "pick up", "retrieve", "remove", "pull", "peel off", "collect"}),
    frozenset(
        {
            "under",
            "beneath",
            "underneath",
            "underside",
            "below",
            "bottom of",
            "flip over",
            "turn over",
            "flip",
            "lift",
            "peel",
        }
    ),
    frozenset({"open", "pry open", "unlatch"}),
    frozenset({"talk", "ask", "question", "speak", "tell", "interrogate", "talk to", "speak to", "speak with"}),
)
_LOOK_OPERATIONS = frozenset({"flip over", "turn over"})
_CLAUSE_BREAKS = re.compile(r"[,;.]+|\b(?:and|but|then|yet|without)\b", re.IGNORECASE)
_WHOLE_COMMAND_DROPPED_WORDS = frozenset({"a", "an", "the", "my"})
_NEGATION_IGNORED_WORDS = frozenset(
    {"anything", "something", "yet", "it", "that", "this", "them", "again", "actually", "just", "now"}
)


def negation_scoped_command(player_input: str) -> str | None:
    """Return the unnegated action clauses, or block the whole command."""

    input_words = _words(player_input)
    if not any(word in _NEGATIONS for word in input_words) and "nevermind" not in input_words:
        return player_input

    from storygame.runtime.recent_cue import _STOPWORDS

    clauses: list[tuple[str, bool]] = []
    start = 0
    next_clause_negated = False
    for match in _CLAUSE_BREAKS.finditer(player_input):
        clause = player_input[start : match.start()].strip()
        if clause:
            clauses.append((clause, next_clause_negated))
        next_clause_negated = match.group(0).casefold().strip() == "without"
        start = match.end()
    clause = player_input[start:].strip()
    if clause:
        clauses.append((clause, next_clause_negated))

    if not clauses:
        return None
    first_clause, first_clause_negated = clauses[0]
    if first_clause_negated or any(word in _NEGATIONS for word in _words(first_clause)):
        return None

    ignored_words = _NEGATION_IGNORED_WORDS | _STOPWORDS

    def content_words(value: str) -> frozenset[str]:
        return frozenset(word for word in _words(value) if word not in _NEGATIONS and word not in ignored_words)

    kept = [first_clause]
    kept_content = content_words(first_clause)
    for clause, clause_negated in clauses[1:]:
        clause_words = _words(clause)
        is_negated_clause = clause_negated or any(word in _NEGATIONS for word in clause_words)
        if any(word in _RETRACTION_WORDS for word in clause_words) and (
            is_negated_clause or "nevermind" in clause_words
        ):
            return None
        if not is_negated_clause:
            kept.append(clause)
            kept_content = kept_content | content_words(clause)
            continue
        restraint_content = content_words(clause)
        if not restraint_content:
            return None
        if any(
            left == right or _singular_plural_match(left, right) or _singular_plural_match(right, left)
            for left in restraint_content
            for right in kept_content
        ):
            return None

    return " ".join(kept) or None


def uniquely_matched_candidate(
    player_input: str, candidates: tuple[ActionEvidenceCandidate, ...]
) -> ActionEvidenceCandidate | None:
    """Return one candidate only when all its evidence is present and unnegated.

    If any complete match is non-repeatable, repeatable matches yield to it.
    Partial matches never participate, and equal complete matches remain
    ambiguous. It expands authored phrases only within the fixed synonym
    classes above.
    """

    matches = [candidate for candidate in candidates if _matches_all(candidate.required_groups, player_input)]
    if not matches:
        return None
    if any(not candidate.repeatable for candidate in matches):
        matches = [candidate for candidate in matches if not candidate.repeatable]
    return matches[0] if len(matches) == 1 else None


def uniquely_matched_authored_handoff(
    player_input: str,
    candidates: tuple[RevealCandidate, ...],
    *,
    typed_input: str | None = None,
    whole_command_ids: frozenset[str] = frozenset(),
) -> AuthoredHandoff | None:
    """Return one handoff only when exactly one projected candidate opts in.

    Delivery is eligible only when the projected candidate has both complete
    action evidence and non-blank authored text. The candidate list is already
    projected, so package knowledge that is protected or not currently offered
    cannot participate in the decision. Among complete matches, repeatable
    candidates yield to any non-repeatable candidate, then matches with the
    most evidence groups are preferred. If that still leaves a tie and
    ``typed_input`` is provided, candidates whose complete action evidence
    also matches the typed input are preferred when any exist. A candidate
    in ``whole_command_ids`` must match the complete command in group order.
    Such matches can break a tie with loose matches.
    """

    matches = []
    for candidate in candidates:
        delivery_text = candidate.delivery_text
        if not candidate.action_evidence or not isinstance(delivery_text, str) or not delivery_text.strip():
            continue
        matches_evidence = _matches_whole_command if candidate.id in whole_command_ids else _matches_all
        if matches_evidence(candidate.action_evidence, player_input):
            matches.append((candidate, delivery_text))
    if not matches:
        return None
    if any(not candidate.repeatable for candidate, _ in matches):
        matches = [match for match in matches if not match[0].repeatable]
    if len(matches) > 1:
        greatest_group_count = max(len(candidate.action_evidence) for candidate, _ in matches)
        matches = [match for match in matches if len(match[0].action_evidence) == greatest_group_count]
    if len(matches) > 1 and typed_input is not None:
        typed_matches = [match for match in matches if _matches_all(match[0].action_evidence, typed_input)]
        if typed_matches:
            matches = typed_matches
    if len(matches) > 1 and whole_command_ids:
        matches = [match for match in matches if match[0].id in whole_command_ids] or matches
    if len(matches) != 1:
        return None
    candidate, delivery_text = matches[0]
    return AuthoredHandoff(candidate=candidate, delivery_text=delivery_text, source="exact")


def _matches_all(groups: tuple[tuple[str, ...], ...], player_input: str) -> bool:
    scoped_input = negation_scoped_command(player_input)
    if scoped_input is None:
        return False
    action_words = _words(scoped_input)
    return bool(groups) and all(_matches_one_group(group, action_words) for group in groups)


def _matches_one_group(phrases: tuple[str, ...], action_words: tuple[str, ...]) -> bool:
    return any(_phrase_is_present(phrase, action_words) for phrase in _phrase_forms(phrases))


def _matches_whole_command(groups: tuple[tuple[str, ...], ...], player_input: str) -> bool:
    words = _words(player_input)
    if words[:1] == ("please",):
        words = words[1:]
    words = tuple(word for word in words if word not in _WHOLE_COMMAND_DROPPED_WORDS)
    offsets = {0}
    for group in groups:
        forms = tuple(
            tuple(word for word in phrase if word not in _WHOLE_COMMAND_DROPPED_WORDS)
            for phrase in _phrase_forms(group)
        )
        offsets = {
            offset + len(phrase)
            for offset in offsets
            for phrase in forms
            if _same_phrase(phrase, words[offset : offset + len(phrase)])
        }
    return len(words) in offsets


def _phrase_forms(phrases: tuple[str, ...]) -> tuple[tuple[str, ...], ...]:
    accepted_phrases = set(phrases)
    for phrase in phrases:
        normalized_phrase = " ".join(_words(phrase))
        for synonym_class in _SYNONYM_CLASSES:
            if normalized_phrase in synonym_class:
                accepted_phrases.update(synonym_class)
                if synonym_class is _SYNONYM_CLASSES[0]:
                    accepted_phrases.update(_LOOK_OPERATIONS)
    return tuple(_words(phrase) for phrase in accepted_phrases)


def _phrase_is_present(phrase: tuple[str, ...], action: tuple[str, ...]) -> bool:
    if not phrase or len(phrase) > len(action):
        return False
    width = len(phrase)
    for start in range(len(action) - width + 1):
        action_slice = action[start : start + width]
        if _same_phrase(phrase, action_slice):
            return True
    return False


def _same_phrase(phrase: tuple[str, ...], words: tuple[str, ...]) -> bool:
    return phrase == words or (len(phrase) == len(words) == 1 and _singular_plural_match(phrase[0], words[0]))


def _singular_plural_match(authored_word: str, action_word: str) -> bool:
    if len(authored_word) <= 3 or len(action_word) <= 3:
        return False
    return action_word in {authored_word + "s", authored_word + "es"} or authored_word in {
        action_word.removesuffix("s"),
        action_word.removesuffix("es"),
    }


def _words(value: str) -> tuple[str, ...]:
    return tuple(re.findall(r"[^\W_]+(?:'[^\W_]+)*", value.casefold()))
