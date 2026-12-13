"""Typed, assertable runtime facts and their small canonical store."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from typing import Any, Self

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr


class Fact(BaseModel):
    """One canonical assertion; projections must never be used as its authority."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    predicate: str = Field(pattern=r"^[a-z][a-z0-9_]*$", max_length=64)
    subject: str = Field(min_length=1, max_length=120)
    object: str | None = Field(default=None, max_length=120)
    value: str | None = Field(default=None, max_length=1200)

    @property
    def key(self) -> tuple[str, str, str | None, str | None]:
        return self.predicate, self.subject, self.object, self.value


class _FactSet(set[Fact]):
    def __init__(
        self,
        values: Iterable[Fact] = (),
        on_change: Callable[[Fact | None], None] | None = None,
    ) -> None:
        super().__init__(values)
        self._on_change = on_change

    def __deepcopy__(self, memo: dict[int, Any]) -> _FactSet:
        copied = _FactSet(self)
        memo[id(self)] = copied
        return copied

    def _changed(self, fact: Fact | None = None) -> None:
        if self._on_change is not None:
            self._on_change(fact)

    def add(self, element: Fact) -> None:
        super().add(element)
        self._changed(element)

    def discard(self, element: Fact) -> None:
        super().discard(element)
        self._changed(element)

    def remove(self, element: Fact) -> None:
        super().remove(element)
        self._changed(element)

    def pop(self) -> Fact:
        element = super().pop()
        self._changed(element)
        return element

    def clear(self) -> None:
        super().clear()
        self._changed()

    def update(self, *others: Iterable[Fact]) -> None:
        try:
            super().update(*others)
        finally:
            self._changed()

    def intersection_update(self, *others: Iterable[Fact]) -> None:
        try:
            super().intersection_update(*others)
        finally:
            self._changed()

    def difference_update(self, *others: Iterable[Fact]) -> None:
        try:
            super().difference_update(*others)
        finally:
            self._changed()

    def symmetric_difference_update(self, other: Iterable[Fact]) -> None:
        try:
            super().symmetric_difference_update(other)
        finally:
            self._changed()

    def __ior__(self, other: Iterable[Fact]) -> _FactSet:
        self.update(other)
        return self

    def __iand__(self, other: Iterable[Fact]) -> _FactSet:
        self.intersection_update(other)
        return self

    def __isub__(self, other: Iterable[Fact]) -> _FactSet:
        self.difference_update(other)
        return self

    def __ixor__(self, other: Iterable[Fact]) -> _FactSet:
        self.symmetric_difference_update(other)
        return self


class FactStore(BaseModel):
    """Mutable fact authority for the future scene runtime."""

    model_config = ConfigDict(extra="forbid", validate_assignment=True)
    asserted: set[Fact] = Field(default_factory=set)
    _by_predicate: dict[str, dict[str, set[Fact]]] = PrivateAttr(default_factory=dict)
    _sorted: dict[tuple[str, str | None], tuple[Fact, ...]] = PrivateAttr(default_factory=dict)
    _version: int = PrivateAttr(default=0)
    _knowledge_guards_cache: tuple[int, int, Any] | None = PrivateAttr(default=None)

    def model_post_init(self, __context: Any) -> None:
        object.__setattr__(self, "asserted", _FactSet(self.asserted, self._on_asserted_mutation))
        self._rebuild_index()

    def __setattr__(self, name: str, value: Any) -> None:
        super().__setattr__(name, value)
        if name == "asserted" and "asserted" in self.__dict__:
            object.__setattr__(self, "asserted", _FactSet(self.asserted, self._on_asserted_mutation))
            self._rebuild_index()
            self._version += 1
            self._knowledge_guards_cache = None

    def _on_asserted_mutation(self, fact: Fact | None = None) -> None:
        if fact is None:
            self._rebuild_index()
        else:
            self._reindex(fact)
        self._version += 1
        self._knowledge_guards_cache = None

    def _rebuild_index(self) -> None:
        by_predicate: dict[str, dict[str, set[Fact]]] = {}
        for fact in self.asserted:
            by_predicate.setdefault(fact.predicate, {}).setdefault(fact.subject, set()).add(fact)
        self._by_predicate = by_predicate
        self._sorted = {}

    def _reindex(self, fact: Fact) -> None:
        by_subject = self._by_predicate.get(fact.predicate)
        if by_subject is not None:
            facts = by_subject.get(fact.subject)
            if facts is not None:
                facts.discard(fact)
                if not facts:
                    del by_subject[fact.subject]
            if not by_subject:
                del self._by_predicate[fact.predicate]

        if fact in self.asserted:
            self._by_predicate.setdefault(fact.predicate, {}).setdefault(fact.subject, set()).add(fact)

        self._sorted.pop((fact.predicate, fact.subject), None)
        self._sorted.pop((fact.predicate, None), None)

    @property
    def version(self) -> int:
        """Monotonic version for caches derived from the asserted facts."""

        return self._version

    def matching(self, predicate: str, subject: str | None = None) -> tuple[Fact, ...]:
        cache_key = (predicate, subject)
        cached = self._sorted.get(cache_key)
        if cached is None:
            by_subject = self._by_predicate.get(predicate, {})
            if subject is None:
                candidates = (fact for facts in by_subject.values() for fact in facts)
            else:
                candidates = by_subject.get(subject, ())
            cached = tuple(sorted(candidates, key=lambda fact: fact.key))
            self._sorted[cache_key] = cached
        return cached

    def matching_all(self) -> tuple[Fact, ...]:
        """Return all asserted facts for worldkeeper backend compatibility."""
        return tuple(sorted(self.asserted, key=lambda fact: fact.key))

    def __eq__(self, other: object) -> bool:
        if isinstance(other, FactStore):
            return self.asserted == other.asserted
        return super().__eq__(other)

    def assert_fact(self, fact: Fact) -> None:
        if fact.value in {"true", "false"}:
            opposite = fact.model_copy(update={"value": "false" if fact.value == "true" else "true"})
            if opposite in self.asserted:
                self.retract_fact(opposite)
            if fact in self.asserted:
                return
        self.asserted.add(fact)

    def retract_fact(self, fact: Fact) -> None:
        self.asserted.discard(fact)

    def model_copy(self, *, update: Mapping[str, Any] | None = None, deep: bool = False) -> Self:
        copied = super().model_copy(update=update, deep=deep)
        copied.asserted = set(copied.asserted)
        return copied

    def __deepcopy__(self, memo: dict[int, Any] | None = None) -> Self:
        if memo is None:
            memo = {}
        if id(self) in memo:
            return memo[id(self)]
        copied = type(self)(asserted=set(self.asserted))
        memo[id(self)] = copied
        copied._version = self._version + 1
        return copied

    def clone(self) -> FactStore:
        """Return an independent candidate store for all-or-nothing turns."""

        return FactStore(asserted=set(self.asserted))
