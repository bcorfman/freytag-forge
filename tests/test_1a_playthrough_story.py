"""Story-data contracts for the scene 1A patrol playthrough."""

from pathlib import Path

from storygame.story_package.loader import load_story_package
from storygame.story_source.lookup import story_text

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def test_drawer_claims_do_not_say_who_acted() -> None:
    assert story_text("claim:k_sl_1a_f_r1.says", package=PACKAGE) == ("The workstation drawer has been opened.")
    assert story_text("claim:k_sl_1a_f_r3.says", package=PACKAGE) == (
        "The closed drawer sits high, with a gap beneath it."
    )


def test_the_second_officer_is_shown_by_a_name() -> None:
    assert PACKAGE.world.names["officer2"] == "second officer"
