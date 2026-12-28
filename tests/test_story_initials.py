from pathlib import Path

from storygame.story_source.variables import resolve_text
from tests.story_words import sw


def test_player_initials_variables() -> None:
    catalog = {"characters": {"player": {"name": "Alex Brown", "initials": "ABC"}}}
    expected = {
        "$player.initials": "ABC",
        "$player.initials_spaced": "A B C",
        "$player.initials_hyphen": "A-B-C",
        "$player.initials_and": "A, B, and C",
        "$player.initials_commas": "A, B, C",
        "$player.initials_dotted_spaced": "A. B. C",
        "$player.initials_dotted": "A.B.C",
    }

    assert {variable: resolve_text(variable, catalog) for variable in expected} == expected


def test_story_source_uses_catalog_initials() -> None:
    source = Path(__file__).parents[1] / "data" / "stories" / "continuity-initiative" / "source"
    allowed = source / "catalog.yaml"

    for path in source.rglob("*"):
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if any(term in line for term in (sw("$player.initials.upper"), "C.J.D", "C J D")):
                assert path == allowed
                assert line.strip() == sw("initials: $player.initials.upper")
