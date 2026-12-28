"""Text fixes from the blind-15 rescore: where $friend.first stands, the silenced voice, the gate split, the paper ask."""

from __future__ import annotations

from pathlib import Path

from storygame.story_source.yamlio import load_document

SCENES = Path("data/stories/continuity-initiative/source/scenes")
SCENE_3A = (SCENES / "3A.yaml").read_text()
SCENE_3C = (SCENES / "3C.yaml").read_text()
MATCH_3A = load_document(SCENES / "3A.match.yaml")


def test_the_missing_runners_are_counted_where_friend_actually_stands() -> None:
    entry = load_document(SCENES / "3C.yaml")["entry_additions"]
    runners = next(item["text"] for item in entry if item["when"] == ["radio_feint_used"])
    assert "Two are missing." in runners
    assert "at the barrier" not in runners


def test_the_silenced_voice_comes_back_for_the_farewell_so_it_only_stops_for_a_while() -> None:
    assert "and it does not start again." not in SCENE_3C
    assert "for a while it does not start again" in SCENE_3C


def test_the_early_gate_refusal_splits_the_work_between_player_and_friend() -> None:
    assert "The water first: the pumps, the barrier." not in SCENE_3C
    assert "I'll take the paper" in SCENE_3C


def test_friend_asks_for_the_paper_as_a_team_not_as_a_handoff() -> None:
    assert "Get us that paper, and I'll get them moving." in SCENE_3A
    assert "Get me that paper" not in SCENE_3A


def _strings(node, path=()):
    if isinstance(node, str):
        yield path, node
    elif isinstance(node, dict):
        for key, value in node.items():
            yield from _strings(value, (*path, str(key)))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from _strings(value, (*path, str(index)))


def test_executive_returns_the_case_once_as_good_faith_and_no_later_variant_prints_the_return_again() -> None:
    doc = load_document(SCENES / "3B.yaml")
    opening = next(beat for beat in doc["beats"] if beat["id"] == "office_auto_3b")
    returns_in_opening = [text for _, text in _strings(opening) if "is waiting where" in text]
    assert returns_in_opening
    assert all("That is my good faith" in text for text in returns_in_opening)
    other = {key: value for key, value in doc.items() if key not in ("beats", "reveals")}
    elsewhere = [path for path, text in _strings(other) if "is waiting where" in text]
    reveal_returns = [text for _, text in _strings(doc["reveals"]) if "is waiting where" in text]
    assert all("That is my good faith" in text for text in reveal_returns)
    later_beats = [
        beat["id"]
        for beat in doc["beats"]
        if beat["id"] != "office_auto_3b" and any("is waiting where" in text for _, text in _strings(beat))
    ]
    assert elsewhere == [] and later_beats == []
    assert "Then see what it buys you" not in (SCENES / "3B.yaml").read_text()


def test_the_door_opens_before_theorist_says_it_was_easy_and_the_official_is_not_placed_twice() -> None:
    texts = [
        text for _, text in _strings(load_document(SCENES / "3A.yaml")) if "Do not tell anyone that was easy" in text
    ]
    assert texts
    for text in texts:
        assert text.index("swings wide") < text.index("Do not tell anyone that was easy")
        assert "stands at $friend's shoulder" not in text


def test_executive_trades_tonights_transfers_because_the_case_already_holds_every_site() -> None:
    text = (SCENES / "3B.yaml").read_text()
    assert "every site, every transfer" not in text
    assert "every transfer under way tonight" in text


def test_3b_entry_does_not_say_dianas_guards_wait_for_the_case_and_also_that_she_opened_an_empty_box() -> None:
    additions = [item["text"] for item in load_document(SCENES / "3B.yaml")["entry_additions"]]
    assert not any("waiting for the case she was promised" in text for text in additions)
    assert any("opened an empty box" in text for text in additions)
