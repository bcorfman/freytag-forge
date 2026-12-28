"""Run 3 naming fixes: the officer is never named before the player learns it, and \
the story\'s nouns are things.\n\nRun 3, 1A: "Approach the federal officer" list\
ed no officer to the model (his own name was a leak term for the phone\nfind, so\
 he counted as protected), the model picked the only person it was shown outside\
, $neighbor.first, and four turns went on a\nneighbor who never spoke. Two autho\
red lines also said "$officer.last" before the player ever heard it. In 2B the a\
uthored note\nline named a folded note and a runner that were not things, so the\
 note find was refused; 3A called the runner a\nmessenger, 3B said "broadcast co\
nsole" and 1A "small white object".\n\
"""

from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.facts import Fact
from storygame.runtime.knowledge import entity_is_protected
from storygame.runtime.world_model import apply_world_effects, world_for
from storygame.story_package.loader import load_story_package
from storygame.story_source.yamlio import load_document
from tests.scene_harness import scene_engine
from tests.story_words import sw

ROOT = Path("data/stories/continuity-initiative/source")
PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
CATALOG = load_document(ROOT / "catalog.yaml")


def _scene(name: str) -> dict:
    return load_document(ROOT / "scenes" / f"{name}.yaml")


def _match(name: str) -> dict:
    return load_document(ROOT / "scenes" / f"{name}.match.yaml")


def test_the_officer_is_not_protected_by_his_own_name() -> None:
    state, _engine = scene_engine(PACKAGE, "1A", turn_index=3)
    assert not entity_is_protected(state, "officer")


def test_the_player_is_shown_the_officer_unnamed() -> None:
    officer = CATALOG["characters"]["officer"]
    assert officer["unnamed_label"] == "the officer"
    assert officer["named_by"] == "officer_name_known"
    assert "officer_name_known" in _scene("1A")["facts"]


def test_no_authored_1a_line_names_the_officer() -> None:
    document = _scene("1A")
    text = json.dumps([document["beats"], document["reveals"], document["lines"]])
    assert "$officer.last" not in text
    assert "$officer lowers" not in text
    assert sw("$officer.last") not in text


def test_the_phone_find_has_its_own_leak_terms_without_the_officer() -> None:
    claim = _match("1A")["claims"]["k_sl_1a_j_r2"] if "claims" in _match("1A") else _match("1A")["k_sl_1a_j_r2"]
    terms = [term.casefold() for term in claim["leak_terms"]]
    assert "come to the house. don't call." in terms
    assert not any("officer" in term and "watch" not in term for term in terms)
    assert "$officer" not in claim["leak_terms"]


def test_the_theorists_name_is_not_a_leak_term_of_the_plate_finds() -> None:
    for claim_id in ("k_sl_2b_b_r4", "k_sl_2b_b_r5"):
        claim = _match("2B")["claims"][claim_id] if "claims" in _match("2B") else _match("2B")[claim_id]
        assert "$theorist.first $theorist.last" not in claim["leak_terms"], claim_id


def test_the_note_and_the_runner_are_things_in_2b() -> None:
    document = _scene("2B")
    assert "reply_note" in document["items"]
    assert "messenger_3a" in document["participants"]
    assert CATALOG["items"]["reply_note"]["name"] == "folded note"
    moved = {
        operation["move"]: operation["parent"]
        for fact in ("theorist_name_kept", "theorist_name_erased")
        for operation in document["facts"][fact].get("on_assert", [])
    }
    assert moved["reply_note"] == "player"
    assert moved["messenger_3a"] == "secret_system_archive"


def test_the_note_arrives_in_the_players_hand_with_the_plate_decision() -> None:
    state, _engine = scene_engine(PACKAGE, "2B", true_facts=("case_taken",), turn_index=5)
    state.facts.assert_fact(Fact(predicate="theorist_name_kept", subject="story", value="true"))
    apply_world_effects(PACKAGE, state.facts)
    world = world_for(PACKAGE, state.facts)
    assert world.parent("reply_note") == "player"
    assert world.parent("messenger_3a") == "secret_system_archive"


def test_the_names_the_narration_uses_are_aliases() -> None:
    assert {"small white object", "white object"} <= set(CATALOG["items"]["key_evidence"]["aliases"])
    assert {"runner", "the runner"} <= set(CATALOG["characters"]["messenger_3a"]["scoped_aliases"])
    assert {"man in the treatment wing", "authorizer"} <= set(CATALOG["characters"]["senior_official"]["aliases"])
    controls = CATALOG["items"]["national_broadcast_controls"]["scoped_aliases"]
    # Plain "console" stays with the 3B wall box, so only the full phrase names the controls.
    assert "broadcast console" in controls
    assert "console" not in controls


def test_3c_pumps_text_does_not_send_the_player_to_stairs_that_do_not_exist() -> None:
    scene = _scene("3C")
    text = json.dumps(scene["beats"]) + json.dumps(scene["lines"])
    assert "maintenance stairs" not in text
    assert "flights down" not in text
    assert "they run" in scene["lines"]["tunnel_run_3c"]


def test_the_executive_lunges_for_the_case_before_the_player_pulls_it_away() -> None:
    reveal = next(r for r in _scene("3C")["reveals"] if r["id"] == "sl_3c_b")
    text = json.dumps(reveal)
    assert "lunges for the $evidence_case.noun" in text


def test_the_back_door_backup_line_leads_in_with_the_player_looking() -> None:
    beat = next(b for b in _scene("1A")["beats"] if b["id"] == "player_steadies_1a")
    assert beat["say"][0]["text"].startswith("$player's eyes go to the back door.")


def test_the_theorist_talks_in_model_turns() -> None:
    bio = CATALOG["characters"]["theorist"]["narrator_bio"]
    assert "talks fast and sideways" in bio
    assert "dark jokes" in bio
    assert "guarded" not in bio
