"""A find sets only its own facts, and the 2C swap leaves the real case with the pl\
ayer.\n\nRun 3: earning the 1A back-door find also set the 2B fact `sweep_let_th\
em_walk` (a delivery fact with no claim was\nattached to the first player-visibl\
e claim in the whole story), so $executive.first said "The sweep let you walk" t\
o a player who\nslipped out under cover of the cart, and the back-door text repe\
ated. In 2C the swap moved only the decoy, so the real\ncase stayed with $theori\
st.first through 3A.\n\
"""

from __future__ import annotations

from pathlib import Path

from storygame.story_package.loader import load_story_package
from storygame.story_source.yamlio import load_document

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
SCENES = Path("data/stories/continuity-initiative/source/scenes")


def test_the_back_door_find_establishes_only_its_own_facts() -> None:
    claim = PACKAGE.knowledge_indexes.by_id["k_sl_1a_a_r1"]
    assert {effect.fact_id for effect in claim.establishes} == {"friend_abduction_suspicion", "back_door_examined"}


def test_the_sweep_fact_has_no_delivery_of_its_own() -> None:
    document = load_document(SCENES / "2B.yaml")
    assert "delivery" not in document["facts"]["sweep_let_them_walk"]
    assert "sweep_let_them_walk" not in document["order"]["deliveries"]


def test_the_swap_puts_the_real_case_with_the_player() -> None:
    moves = {op["move"]: op for op in load_document(SCENES / "2C.yaml")["facts"]["case_swapped"]["on_assert"]}
    assert moves["decoy_case"]["parent"] == "executive"
    assert moves["evidence_case"]["parent"] == "player"


def test_the_swap_find_accepts_the_theorist_handing_over_the_twin() -> None:
    reveal = next(r for r in load_document(SCENES / "2C.yaml")["reveals"] if r["id"] == "sl_2c_d")
    earn_when = reveal["variants"]["r5"]["earn_when"]
    assert "empty twin" in earn_when
    assert "swaps the real" in earn_when


def test_the_gate_panel_only_reads_out() -> None:
    catalog = load_document(Path("data/stories/continuity-initiative/source/catalog.yaml"))
    description = catalog["items"]["gate_status_panel"]["description"]
    assert "only reads out" in description
    assert "no slot for anything" in description


def test_the_authorization_starts_3c_with_the_player() -> None:
    placements = load_document(SCENES / "3C.yaml")["placements"]
    assert placements["override_codes"]["parent"] == "player"
