"""Coverage for conditionally suppressing a delivery's first cue."""

from __future__ import annotations

import shutil
from pathlib import Path

from storygame.runtime.contracts import NarrationSegment, ResolvedTurnProposal
from storygame.runtime.draft_nudge import apply_nudges, nudge_delivery_for_turn
from storygame.story_cli import main
from storygame.story_package.loader import load_story_package
from storygame.story_source import check_source_tree
from storygame.story_source.yamlio import dumps_document, load_document
from tests.test_1a_arrival_glance import _engine

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
KMS_HINT = next(item.cue_text for item in PACKAGE.deliveries if item.fact_id == "federal_program_known")
LATE_NUDGE = next(item.nudge_text for item in PACKAGE.deliveries if item.fact_id == "federal_program_known")


def _texts(result) -> tuple[str, ...]:
    return tuple(segment.text for segment in result.segments)


def test_a_cue_with_no_skip_setting_still_comes_control(monkeypatch) -> None:
    _, engine = _engine(monkeypatch)
    turns = [engine.turn("Wait and observe.") for _ in range(2)]

    assert sum(KMS_HINT in _texts(turn) for turn in turns) == 1


def test_the_first_hint_is_skipped_once_the_initials_are_found(monkeypatch) -> None:
    state, engine = _engine(monkeypatch)
    turns = [engine.turn("Open the drawer.")]
    turns.extend(engine.turn("Wait and observe.") for _ in range(4))

    assert any(
        fact.predicate == "drawer_initials_found" and str(fact.value).lower() == "true" for fact in state.facts.asserted
    )
    assert all(KMS_HINT not in _texts(turn) for turn in turns)


def test_a_skipped_hint_still_lets_the_late_nudge_come(monkeypatch) -> None:
    state, engine = _engine(monkeypatch)
    turns = [engine.turn("Open the drawer.")]
    turns.extend(engine.turn("Wait and observe.") for _ in range(13))

    delivery = nudge_delivery_for_turn(state, state.facts, "The room remains quiet.")
    proposal = apply_nudges(
        ResolvedTurnProposal(segments=(NarrationSegment(kind="narration", text="The room remains quiet."),)),
        state,
        {delivery.fact_id: delivery} if delivery is not None else {},
    )

    assert delivery is not None and delivery.nudge_text == LATE_NUDGE
    assert sum(segment.text == LATE_NUDGE for segment in proposal.segments) == 1


def test_skip_cue_when_loads_as_fact_predicates() -> None:
    delivery = next(item for item in PACKAGE.deliveries if item.fact_id == "federal_program_known")

    assert [(item.fact_id, item.equals) for item in delivery.skip_cue_when] == [("drawer_initials_found", True)]


def test_skip_cue_when_names_a_known_fact(tmp_path: Path) -> None:
    source = tmp_path / "source"
    shutil.copytree(Path("data/stories/continuity-initiative/source"), source)
    scene_path = source / "scenes/1A.yaml"
    scene = load_document(scene_path)
    scene["facts"]["federal_program_known"]["delivery"]["skip_cue_when"] = {"not_a_fact": True}
    scene_path.write_text(dumps_document(scene), encoding="utf-8")

    diagnostics = check_source_tree(source)

    assert any(diagnostic.field == "not_a_fact" and "not_a_fact" in str(diagnostic) for diagnostic in diagnostics)


def test_story_cli_can_set_a_new_skip_condition(tmp_path: Path, monkeypatch) -> None:
    source = tmp_path / "source"
    shutil.copytree(Path("data/stories/continuity-initiative/source"), source)
    monkeypatch.chdir(source)

    assert main(["set", "delivery:federal_program_known.skip_cue_when.drawer_initials_found", "true"]) == 0
    scene = load_document(source / "scenes/1A.yaml")
    assert scene["facts"]["federal_program_known"]["delivery"]["skip_cue_when"] == {"drawer_initials_found": True}
