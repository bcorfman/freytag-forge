from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from storygame.runtime.draft_packet import (
    MatchedPair,
    build_packet,
    combine_preferences,
    mask_game_text,
    render_sheet,
)


def test_mask_game_text_handles_literals_whitespace_longer_wins_and_merged_spans():
    reply = "Use a+b. Fixed\tanswer final answer."
    assert mask_game_text(reply, ("a+b", "Fixed answer", "answer", "final answer")) == (
        "Use [GAME TEXT: a+b]. [GAME TEXT: Fixed\tanswer final answer]."
    )
    assert mask_game_text("abc def ghi", ("abc def", "def ghi")) == "[GAME TEXT: abc def ghi]"


def test_mask_game_text_ignores_empty_text_and_keeps_unmatched_text():
    assert mask_game_text("Nothing changes.", ("", "  ", "changed")) == "Nothing changes."


def test_matched_pair_is_frozen():
    pair = MatchedPair("p", "look", (), "one", "two", ())
    with pytest.raises(FrozenInstanceError):
        pair.pair_id = "changed"


def test_mask_game_text_does_not_rewrap_a_shorter_contained_match():
    assert mask_game_text("prefix long text suffix", ("long text", "text")) == ("prefix [GAME TEXT: long text] suffix")


def test_packet_masks_both_arms_and_produces_both_blind_orders():
    pair = MatchedPair(
        pair_id="pair-7",
        command="open the door",
        context=("A quiet hall.",),
        reply_a="The door opens. Fixed result.",
        reply_b="The door stays shut. Fixed result.",
        game_texts=("Fixed result.",),
    )
    items, key = build_packet((pair,), seed=4)

    assert len(items) == 2
    assert {item["reply_1"] for item in items} == {
        "The door opens. [GAME TEXT: Fixed result.]",
        "The door stays shut. [GAME TEXT: Fixed result.]",
    }
    assert all(item.keys() == {"item", "context", "command", "reply_1", "reply_2"} for item in items)
    assert all("pair-7" not in repr(item) and item["item"].startswith("it-") for item in items)
    assert {tuple(entry.values()) for entry in key.values()} == {
        ("pair-7", "a", "b"),
        ("pair-7", "b", "a"),
    }

    sheet = render_sheet(items)
    assert "pair-7" not in sheet
    assert "Reply A" not in sheet and "Reply B" not in sheet
    assert "[GAME TEXT: Fixed result.]" in sheet
    assert sheet.count("Answer:") == 18


def test_packet_ids_are_opaque_and_sheet_renders_every_field_with_line_breaks():
    pair = MatchedPair("a", "open it", ("before",), "first", "second", ())
    items, key = build_packet((pair,), seed=12)
    assert all("a" not in item["item"] for item in items)
    assert {item["item"] for item in items} == {"it-d2fcb1f4", "it-d10e96f1"}
    sheet = render_sheet(items)
    assert "before\nCommand: open it\n\nReply 1:" in sheet
    assert "\nReply 2:\n> " in sheet
    assert "Reply 1:\n> " in sheet
    assert "\nWhich reply would" in sheet
    assert "\nAnswer:\n\n" in sheet
    assert "\n> first\n\nDoes the reply" in sheet or "\n> second\n\nDoes the reply" in sheet
    assert list(key) == [item["item"] for item in items] or set(key) == {item["item"] for item in items}


def test_packet_is_deterministic_and_seed_changes_order_or_ids():
    pairs = tuple(MatchedPair(pair_id, "look", ("room",), "one", "two", ()) for pair_id in ("p", "q", "r"))
    first = build_packet(pairs, seed=11)
    assert first == build_packet(pairs, seed=11)
    changed = build_packet(pairs, seed=12)
    assert first != changed
    assert [item["item"] for item in first[0]] != [item["item"] for item in changed[0]]
    assert [first[1][item["item"]]["pair"] + first[1][item["item"]]["reply_1"] for item in first[0]] == [
        "qa",
        "pa",
        "pb",
        "rb",
        "ra",
        "qb",
    ]


def test_build_packet_rejects_repeated_pair_id():
    pair = MatchedPair("same", "look", (), "one", "two", ())
    with pytest.raises(ValueError):
        build_packet((pair, pair), seed=1)


def test_combine_preferences_requires_agreement_for_an_arm():
    pair = MatchedPair("p", "look", (), "a", "b", ())
    items, key = build_packet((pair,), seed=2)
    first, second = items
    prefer_a = {item["item"]: "1" if key[item["item"]]["reply_1"] == "a" else "2" for item in items}
    prefer_b = {item["item"]: "2" if key[item["item"]]["reply_1"] == "a" else "1" for item in items}
    assert combine_preferences(key, prefer_a) == {"p": "a"}
    assert combine_preferences(key, prefer_b) == {"p": "b"}
    assert combine_preferences(key, {first["item"]: "1", second["item"]: "1"}) == {"p": "tie"}
    assert combine_preferences(key, {first["item"]: "tie", second["item"]: "tie"}) == {"p": "tie"}


def test_combine_preferences_needs_both_orders_for_a_preference():
    key = {"it-only": {"pair": "p", "reply_1": "a", "reply_2": "b"}}
    assert combine_preferences(key, {"it-only": "1"}) == {"p": "tie"}


@pytest.mark.parametrize(
    ("answers", "expected"),
    [
        ({"unknown": "1"}, "unknown item id"),
        ({}, "missing answer"),
        ({"it-00000000": "3"}, "answer"),
    ],
)
def test_combine_preferences_rejects_invalid_answers(answers, expected):
    key = {
        "it-00000000": {"pair": "p", "reply_1": "a", "reply_2": "b"},
    }
    with pytest.raises(ValueError, match=expected):
        combine_preferences(key, answers)
