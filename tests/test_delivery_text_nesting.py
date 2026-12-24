"""When one delivery variant's conditions contain another's, the more specific variant wins."""

from __future__ import annotations

from types import SimpleNamespace

from storygame.runtime.delivery_text import AMBIGUOUS, resolve_delivery_text


def _item(*variants: tuple[tuple[str, ...], str]) -> SimpleNamespace:
    return SimpleNamespace(
        delivery_text="base",
        delivery_variants=tuple(SimpleNamespace(requires=requires, text=text) for requires, text in variants),
    )


def test_the_variant_whose_facts_include_the_others_wins() -> None:
    item = _item((("a",), "general"), (("a", "b"), "specific"))

    assert resolve_delivery_text(item, {"a", "b"}) == "specific"
    assert resolve_delivery_text(item, {"a"}) == "general"


def test_unrelated_matches_are_still_ambiguous() -> None:
    item = _item((("a",), "one"), (("b",), "two"))

    assert resolve_delivery_text(item, {"a", "b"}) is AMBIGUOUS


def test_two_nested_chains_that_do_not_share_a_winner_are_ambiguous() -> None:
    item = _item((("a", "b"), "one"), (("a", "c"), "two"))

    assert resolve_delivery_text(item, {"a", "b", "c"}) is AMBIGUOUS
