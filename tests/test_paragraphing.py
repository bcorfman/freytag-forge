from __future__ import annotations

import re
from types import SimpleNamespace

from storygame.runtime import draft_web
from storygame.runtime.paragraphing import split_long_narration
from storygame.runtime.state import RuntimeState
from tests.story_words import sw
from tests.test_draft_web import PACKAGE

PASSAGE = sw(
    "$player.first moves to get down behind the pallets, trying to stay out of sight. $theorist.first follows her, "
    "his eyes scanning the area. They crouch down together, the shrink-wrapped water pallets towering "
    "above them. The steel service entrance is now closer, set in the dock wall behind the pallets. An "
    "engine growls beyond the loading docks, and $theorist.first pulls $player.first down behind the water pallets. A "
    "transfer van backs up to the top of the dock ramp. Guards walk captives out of it and down toward "
    "the service level: long grey sleeves, grey blankets, hoods up, groggy but alive. Each blanket has a "
    "number stenciled a hand high across the upper back, under the fold of the raised hood. At the top "
    "of the ramp one captive stumbles; her hood slides off, and her blanket spreads flat across her "
    "shoulders under the floodlight. Her number is half worn away: the letter and the first dash have "
    "faded past reading, and only 118-06 is left. A guard hauls her up, and the number is hidden again. "
    "Right behind her walks a hooded woman, head down, her own number hidden the same way. Off to the "
    "side, the steel service entrance sits dark and unwatched; every guard is on the ramp, and one sweeps "
    'his flashlight along the pallets each time the line stalls. "No faces. No names. No clipboard," '
    '$theorist.first breathes. "Either those guards are psychic, or every one of those people was picked out long '
    "before tonight. I've met guards. They're not psychic.\""
)


def _collapse_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def test_short_text_is_untouched():
    text = "The room is quiet. Rain taps the window. No one moves."
    assert split_long_narration(text) == text


def test_fewer_than_four_sentences_stays_untouched_even_when_long():
    text = (
        "A long observation "
        + ("continues through the darkened room " * 15)
        + ". Then the light changes. Finally, the door opens."
    )
    assert len(text) > 420
    assert split_long_narration(text) == text


def test_existing_blank_line_breaks_are_kept_exactly():
    block = " ".join(f"Sentence {index} " + ("continues through the room " * 4) + "." for index in range(5))
    separator = "\n \n\n"
    text = separator.join((block, block))
    result = split_long_narration(text)
    assert separator in result
    assert result.split(separator) == [split_long_narration(block)] * 2


def test_only_whitespace_changes():
    result = split_long_narration(PASSAGE)
    assert _collapse_whitespace(result) == _collapse_whitespace(PASSAGE)


def test_split_is_idempotent():
    result = split_long_narration(PASSAGE)
    assert split_long_narration(result) == result


def test_dialogue_run_becomes_its_own_paragraph():
    text = (
        "The first guard watches the door while the second guard checks the long, empty hall. "
        "The lights flicker overhead, making every shadow seem to move at the edge of sight. "
        "The radio hisses once, then falls silent beneath the steady hum of the ventilation system. "
        "The room settles around them, and the old building creaks as if it is listening too. "
        "No one moves until the sound fades into the distance. "
        '"Go now." "I will." "Wait for me."'
    )
    paragraphs = split_long_narration(text).split("\n\n")
    assert paragraphs[-1] == '"Go now." "I will." "Wait for me."'
    assert all(not paragraph.startswith('"') for paragraph in paragraphs[:-1])


def test_straight_quoted_sentences_are_never_split():
    text = (
        "The witness steps forward. The hallway is empty. The cameras blink. The guard says, "
        '"Wait. Stay here. Do not move." Then the elevator opens.'
    )
    result = split_long_narration(text)
    assert '"Wait. Stay here. Do not move."' in result
    assert '"Wait.\n\n' not in result
    assert "move.\n\n" not in result


def test_curly_quoted_sentences_are_never_split():
    text = (
        "The witness steps forward. The hallway is empty. The cameras blink. The guard says, "
        "“Wait. Stay here. Do not move.” Then the elevator opens."
    )
    result = split_long_narration(text)
    assert "“Wait. Stay here. Do not move.”" in result
    assert "“Wait.\n\n" not in result
    assert "move.”\n\n" not in result


def test_abbreviations_and_initials_are_not_sentence_ends():
    text = (
        "Mr. Smith arrived first. Mrs. Jones followed him. Ms. Brown called Dr. Cole. St. Peter's bell "
        "rang for Jr. Captain Lee and Sr. Captain Fox. They debated vs. the old plan. J. Smith took notes. "
        "The meeting continued while the rain fell outside."
    )
    result = split_long_narration(text)
    for phrase in (
        "Mr. Smith",
        "Mrs. Jones",
        "Ms. Brown",
        "Dr. Cole",
        "St. Peter's",
        "Jr. Captain",
        "Sr. Captain",
        "vs. the",
        "J. Smith",
    ):
        assert phrase in result
        assert f"{phrase.split()[0]}\n\n" not in result


def test_colons_and_semicolons_are_not_sentence_ends():
    text = (
        "The inventory has three items: a key, a map, and a radio. The corridor is narrow; the walls are "
        "wet. The first door is locked. The second door is open. The stairwell waits beyond it."
    )
    result = split_long_narration(text)
    assert ":\n\n" not in result
    assert ";\n\n" not in result


def test_long_sentence_alone_in_a_narration_run_stays_whole():
    long_sentence = "The observation " + ("continues through every shadow in the abandoned station " * 12) + "."
    text = f'{long_sentence} "Yes." "No." "Go."'
    paragraphs = split_long_narration(text).split("\n\n")
    assert paragraphs[0] == long_sentence
    assert paragraphs[-1] == '"Yes." "No." "Go."'


def test_owner_passage_has_bounded_paragraphs_and_last_dialogue_run():
    paragraphs = split_long_narration(PASSAGE).split("\n\n")
    assert 4 <= len(paragraphs) <= 7
    assert all(len(paragraph) <= 460 for paragraph in paragraphs)
    assert paragraphs[-1].startswith('"')
    assert paragraphs[-1].endswith("They're not psychic.\"")
    assert all(re.search(r"[.!?][\"”)]?$", paragraph) for paragraph in paragraphs)


def test_web_turn_payload_splits_only_the_published_text(monkeypatch):
    text = sw(
        "The room is quiet while the rain falls against the windows. $theorist.first checks the latch and listens "
        "for footsteps beyond the door. $player.first keeps her hands still and watches the dark corridor. "
        "A distant engine starts, and the floor trembles beneath them. The radio clicks twice before going "
        "silent. No one speaks, but the waiting becomes harder with every passing minute. The clock keeps "
        "counting above them, marking each second until someone finally decides what to do."
    )
    state = RuntimeState.bootstrap(PACKAGE)
    record = SimpleNamespace(stop=None, text=text)
    result = SimpleNamespace(published=text, question=None, records=(record,))
    monkeypatch.setattr(draft_web, "run_draft_line", lambda *_args: result)
    payload = draft_web.turn_payload(state, "Listen.", lambda _request: "unused")
    published = payload["segments"][0]["text"]
    records_text = record.text
    assert "\n\n" in published
    assert "\n\n" not in records_text
    assert payload["lines"] == [published]
    assert _collapse_whitespace(published) == _collapse_whitespace(records_text)
