from __future__ import annotations

import re
from pathlib import Path

import yaml

from storygame.story_package.loader import load_story_package

ROOT = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(ROOT)
SCENES = {scene.metadata.scene_id: scene.metadata for scene in PACKAGE.scenes}
SOURCE_3A = yaml.safe_load((ROOT / "source" / "scenes" / "3A.yaml").read_text(encoding="utf-8"))


def _routes() -> dict:
    return {storylet.id: storylet for storylet in PACKAGE.storylet_routes.storylets}


def _reveal_source(storylet_id: str) -> dict:
    return next(reveal for reveal in SOURCE_3A["reveals"] if reveal["storylet_id"] == storylet_id)


def test_u2_adds_fixed_treatment_wing_door_reader_and_transfer_slip_to_3a() -> None:
    """The treatment-wing door, its reader, and the transfer slip are fixed in 3A."""
    items = {item.id: item for item in PACKAGE.world.items}
    new_ids = {"treatment_wing_door", "treatment_wing_reader", "records_transfer_slip"}

    assert new_ids <= items.keys()
    assert all(items[item_id].fixed is True for item_id in new_ids)

    scene = SCENES["3A"]
    assert new_ids <= set(scene.item_ids)
    assert all(scene.item_placements[item_id].parent == "detention_level" for item_id in new_ids)


def test_u2_places_experiment_records_in_the_executive_office() -> None:
    """The detention medical records belong in 3B's executive office and accept the experiment-records alias."""
    records = next(item for item in PACKAGE.world.items if item.id == "detention_medical_records")
    scene = SCENES["3B"]

    assert "detention_medical_records" in scene.item_ids
    assert scene.item_placements["detention_medical_records"].parent == "executive_office"
    assert "experiment records" in records.scoped_aliases


def test_u2_behavioral_experiments_do_not_move_the_records() -> None:
    """Learning the behavioral experiments no longer moves the records as a fact effect."""
    effects = PACKAGE.world.fact_effects.get("behavioral_experiments_known", ())

    assert all(effect.move != "detention_medical_records" for effect in effects)


def test_u2_places_the_senior_official_behind_the_treatment_wing_door() -> None:
    """The senior official is encountered in detention behind the treatment-wing door."""
    placement = SCENES["3A"].character_placements.get("senior_official")

    assert placement is not None
    assert placement.parent == "detention_level"


def test_u2_official_codes_require_belief_not_experiment_knowledge() -> None:
    """The official's code storylet requires official_believes and not behavioral experiment knowledge."""
    routes = _routes()
    route = routes.get("SL-3A-J")

    assert "official_believes" in PACKAGE.world.facts
    assert route is not None
    required = {condition.fact_id for condition in route.activation_conditions}
    assert "official_believes" in required
    assert "behavioral_experiments_known" not in required
    assert "military_override_codes_available" in {
        operation.fact_id for realization in route.realizations for operation in realization.operations
    }


def test_u2_retires_the_sl_3a_e_storylet() -> None:
    """3A no longer contains the retired SL-3A-E conditioning-records storylet."""
    assert "SL-3A-E" not in _routes()


def test_u2_authorization_pointer_line_points_to_the_treatment_wing_door() -> None:
    """3A points to the official behind the treatment-wing door, not a medical-level trip."""
    lines = SOURCE_3A["lines"]

    assert "medical_point_3a" not in lines
    assert "treatment-wing door" in lines["friend_points_3a"]
    assert "authorization" in lines["friend_points_3a"]


def test_u2_josephine_problem_line_mentions_authorization_or_the_official() -> None:
    """SL-3A-A states Josephine's gate problem by mentioning authorization or the official."""
    reveal = _reveal_source("SL-3A-A")
    lines = SOURCE_3A["lines"]

    def resolve_lines(text: str) -> str:
        return re.sub(
            r"\$lines\.([A-Za-z0-9_]+)",
            lambda match: lines[match.group(1)],
            text,
        )

    texts = [resolve_lines(variant["text"]) for variant in reveal["variants"].values()]

    assert any("authorization" in text.casefold() or "official" in text.casefold() for text in texts)
