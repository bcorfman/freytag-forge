from __future__ import annotations

import re
from pathlib import Path

from storygame.story_source.yamlio import load_document

SOURCE = Path(__file__).parents[1] / "data" / "stories" / "continuity-initiative" / "source"
FRAMED_BY_VILLAIN = re.compile(r"official \$antagonist\.first\b")


def test_no_authored_text_reads_as_the_senior_official_being_the_villain() -> None:
    """'the senior official $antagonist.first framed' made the narrator treat $antagonist.first as the framed man."""
    offenders = [
        f"{path.relative_to(SOURCE)}:{number}"
        for path in sorted(SOURCE.rglob("*.yaml"))
        for number, line in enumerate(path.read_text().splitlines(), 1)
        if FRAMED_BY_VILLAIN.search(line)
    ]
    assert offenders == []


def test_only_the_framed_official_is_called_a_senior_official_in_the_catalog() -> None:
    catalog = load_document(SOURCE / "catalog.yaml")
    holders = [
        key
        for section in ("people", "characters", "items")
        for key, value in (catalog.get(section) or {}).items()
        if "senior" in str((value or {}).get("narrator_bio", "")).lower()
    ]
    assert len(holders) == 1, holders


def test_the_treatment_wing_door_and_reader_are_nameable_items() -> None:
    catalog = load_document(SOURCE / "catalog.yaml")["items"]
    assert {"treatment wing door", "door to the treatment wing"} <= set(
        catalog["treatment_wing_door"].get("scoped_aliases", [])
    )
    assert {"reader on the treatment-wing door", "door reader", "treatment wing reader"} <= set(
        catalog["treatment_wing_reader"].get("scoped_aliases", [])
    )


def test_the_official_can_be_won_while_he_is_still_behind_the_window() -> None:
    scene = load_document(SOURCE / "scenes" / "3A.yaml")
    storylet = next(s for s in scene["reveals"] if s["storylet_id"] == "SL-3A-J")
    assert storylet["guidance"]["available_while"] == {
        "official_believes": False,
        "official_left_behind": False,
        "detention_lockdown_spreading": False,
    }
