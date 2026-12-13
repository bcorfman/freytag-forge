"""Player-made descriptions, commitments, and remembered entries."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .model import OpResult, World


@dataclass(frozen=True)
class Commitment:
    id: str
    kind: str
    by: str
    to: str | None
    about: tuple[str, ...]
    text: str


@dataclass(frozen=True)
class Remembered:
    kind: str
    id: str


class MemoryWorldMixin:
    """World operations for player-made memory."""

    def set_description(self: "World", entity_id, text) -> "OpResult":
        if not self.exists(entity_id):
            return self._bad("unknown entity")
        if not isinstance(text, str) or not text.strip() or not 1 <= len(text) <= 300:
            return self._bad("description must be 1 to 300 non-blank characters")
        self._replace("wk_description", entity_id, value=text)
        return self._success(entity_id)

    def description(self: "World", entity_id) -> str | None:
        if not self.exists(entity_id):
            return None
        authored = self.schema.entities.get(entity_id)
        return self._value("wk_description", entity_id) or (authored.description if authored else None)

    def descriptions_at(self: "World", area_id) -> tuple[tuple[str, str], ...]:
        if not self.is_a(area_id, "area"):
            return ()
        return tuple(
            (entity_id, text)
            for entity_id in sorted(self.entity_ids())
            if (text := self.description(entity_id)) is not None and self._present_at(entity_id, area_id)
        )

    def add_commitment(self: "World", kind, by, text, *, to=None, about=()) -> "OpResult":
        if kind not in {"promise", "relationship"}:
            return self._bad("unknown commitment kind")
        if not self.exists(by) or (to is not None and not self.exists(to)):
            return self._bad("commitment link must name an existing entity")
        if not isinstance(text, str) or not text.strip() or not 1 <= len(text) <= 300:
            return self._bad("commitment text must be 1 to 300 non-blank characters")
        try:
            about = tuple(about)
        except TypeError:
            return self._bad("about must be iterable")
        if kind == "promise" and not about:
            return self._bad("promise needs an about entity")
        if any(not self.exists(entity_id) for entity_id in about):
            return self._bad("commitment link must name an existing entity")
        sequence = self._next_memory_sequence()
        commitment_id = f"c_{sequence}"
        existing_commitments = {fact.subject for fact in self._facts("wk_commitment")}
        while commitment_id in self._ids() or commitment_id in existing_commitments:
            sequence += 1
            commitment_id = f"c_{sequence}"
        self._replace("wk_commitment", commitment_id, kind, text)
        self._replace("wk_commitment_by", commitment_id, value=by)
        if to is not None:
            self._replace("wk_commitment_to", commitment_id, value=to)
        for index, entity_id in enumerate(about):
            self._add("wk_commitment_about", commitment_id, entity_id, str(index))
        self._record_memory(sequence, "commitment", commitment_id)
        return self._success(commitment_id)

    def commitments_about(self: "World", entity_id) -> tuple[Commitment, ...]:
        return tuple(
            commitment
            for commitment in self._commitments_in_order()
            if entity_id in (commitment.by, commitment.to, *commitment.about)
        )

    def committed_entity_ids(self: "World") -> frozenset[str]:
        """Return entities named by the about side of recorded commitments."""
        return frozenset(
            entity_id
            for commitment in self._commitments_in_order()
            for entity_id in self._commitment_links(commitment)[2:]
        )

    def commitment(self: "World", commitment_id) -> Commitment | None:
        return self._commitment(commitment_id)

    def commitments_at(self: "World", area_id) -> tuple[Commitment, ...]:
        return tuple(
            commitment
            for commitment in self._commitments_in_order()
            if any(self._present_at(link, area_id) for link in self._commitment_links(commitment))
        )

    def remembered(self: "World", observer_id) -> Remembered | None:
        if not self.exists(observer_id) or not self.is_a(observer_id, "character"):
            return None
        perceivable = self.perceivable_ids(observer_id)
        unavailable = self.unavailable_ids()
        for sequence, kind, entry_id in reversed(self._memory_entries()):
            if kind == "addition":
                if entry_id in perceivable and entry_id not in unavailable:
                    return Remembered(kind, entry_id)
                continue
            commitment = self._commitment(entry_id)
            if commitment is None:
                continue
            if any(
                link != observer_id and link in perceivable and link not in unavailable
                for link in self._commitment_links(commitment)
            ):
                return Remembered(kind, entry_id)
        return None

    def _success(self, entity_id=None):
        from .model import OpResult

        return OpResult(True, id=entity_id)

    def _next_memory_sequence(self):
        sequences = [int(fact.object) for fact in self._facts("wk_memory") if fact.object and fact.object.isdigit()]
        return max(sequences, default=0) + 1

    def _record_memory(self, sequence, kind, entry_id):
        self._add("wk_memory", "__world__", str(sequence), f"{kind}:{entry_id}")

    def _memory_entries(self):
        entries = []
        for fact in self._facts("wk_memory", "__world__"):
            if not fact.object or not fact.value or ":" not in fact.value:
                continue
            kind, entry_id = fact.value.split(":", 1)
            if kind in {"addition", "commitment"}:
                entries.append((int(fact.object), kind, entry_id))
        return tuple(sorted(entries))

    def _commitment(self, commitment_id):
        fact = next(iter(self._facts("wk_commitment", commitment_id)), None)
        if fact is None or fact.object not in {"promise", "relationship"} or fact.value is None:
            return None
        return Commitment(
            commitment_id,
            fact.object,
            self._value("wk_commitment_by", commitment_id) or "",
            self._value("wk_commitment_to", commitment_id),
            tuple(
                fact.object
                for fact in sorted(
                    self._facts("wk_commitment_about", commitment_id),
                    key=lambda fact: int(fact.value) if fact.value and fact.value.isdigit() else 0,
                )
                if fact.object
            ),
            fact.value,
        )

    def _commitments_in_order(self):
        by_id = {
            entry_id: self._commitment(entry_id) for _, kind, entry_id in self._memory_entries() if kind == "commitment"
        }
        return tuple(commitment for commitment in by_id.values() if commitment is not None)

    @staticmethod
    def _commitment_links(commitment):
        return (commitment.by, commitment.to, *commitment.about)

    def _present_at(self, entity_id, area_id):
        return (
            self.exists(entity_id)
            and self.is_a(area_id, "area")
            and (entity_id == area_id or self.area(entity_id) == area_id)
            and not any(self.is_hidden(ancestor) for ancestor in (entity_id, *self.chain(entity_id)))
        )
