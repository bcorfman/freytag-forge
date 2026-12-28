"""The 2B confession is spoken in $theorist.first\'s voice, and the bait photograph\
 names who was kept.\n\nFull-run review: the confession read as a summary ("$the\
orist.first admits that he helped write JANUS. He says he tried to\nstop it...")\
, and "She was not lost. She was kept here for $theorist.first to find" garbled \
the fact that $player.first was the one\nleft free on purpose.\n\
"""

from __future__ import annotations

from pathlib import Path

SOURCE = Path("data/stories/continuity-initiative/source/scenes/2B.yaml").read_text()


def test_the_confession_is_in_his_own_voice() -> None:
    assert "I helped write $secret_system" in SOURCE
    assert "I tried to stop it" in SOURCE
    assert "admits that he helped write $secret_system" not in SOURCE
    assert "He says he tried to stop it" not in SOURCE


def test_the_photograph_lines_name_player_as_the_one_left_free() -> None:
    assert "kept here for $theorist to find" not in SOURCE
    assert "$player was not missed when the others were taken" in SOURCE
    assert "$player was left behind as bait, free on purpose so she would lead them to $theorist." in SOURCE
