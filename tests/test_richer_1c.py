from __future__ import annotations

import re
import subprocess
from pathlib import Path

from storygame.fast_yaml import load as load_yaml
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from storygame.story_source.compiler import compile_source_tree
from storygame.story_source.lookup import story_text, story_value
from storygame.story_source.variables import resolve_text
from tests.scene_harness import authored_handoff, scene_engine
from tests.story_source.helpers import compiled_story_copy
from tests.story_words import sw

ROOT = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(ROOT)
NEW_THINGS = {
    "tire_tracks": "tire tracks",
    "air_vents": "air vents",
    "water_pallets": "water pallets",
    "captive_numbers": "stenciled numbers",
    "overhead_speaker": "overhead speaker",
    "transfer_van": "transfer van",
}


def _scene():
    return next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == "1C").metadata


def _entries() -> dict:
    return {entry.id: entry for entry in PACKAGE.knowledge.knowledge}


def _routes() -> dict:
    return {storylet.id: storylet for storylet in PACKAGE.storylet_routes.storylets}


def _engine(*, true_facts: tuple[str, ...] = ()) -> tuple[RuntimeState, RuntimeEngine]:
    return scene_engine(PACKAGE, "1C", true_facts=true_facts)


def _handoff(engine: RuntimeEngine, state: RuntimeState, command: str):
    return authored_handoff(engine, state, command)


def _source_line(line_id: str) -> str:
    scene = load_yaml((ROOT / "source/scenes/1C.yaml").read_text(encoding="utf-8"), "scenes/1C.yaml")
    catalog = load_yaml((ROOT / "source/catalog.yaml").read_text(encoding="utf-8"), "catalog.yaml")
    return resolve_text(scene["lines"][line_id], catalog)


def test_1c_shared_lines_resolve_to_the_texts_they_replaced():
    warning = _source_line("warning_1c")
    van_unload = _source_line("van_unload_1c")
    assert story_text("beat:van_arrives_1c.say[0].text", package=PACKAGE).endswith(warning)
    assert story_text("claim:k_sl_1c_b_r1.text", package=PACKAGE) == f"{van_unload} {warning}"
    assert (ROOT / "source/scenes/1C.yaml").read_text(encoding="utf-8").count("$lines.warning_1c") == 3


def test_1c_hide_and_show_texts_read_as_approved():
    v_text = story_text("beat:van_arrives_1c.say[0].text", package=PACKAGE)
    b_r2_text = story_text("claim:k_sl_1c_b_r2.text", package=PACKAGE)
    scene_source = load_yaml((ROOT / "source/scenes/1C.yaml").read_text(encoding="utf-8"), "scenes/1C.yaml")
    catalog_source = load_yaml((ROOT / "source/catalog.yaml").read_text(encoding="utf-8"), "catalog.yaml")
    placement_text = resolve_text(
        scene_source["placements"]["captive_numbers"]["text"],
        catalog_source,
    )
    assert (
        "Each blanket has a number stenciled a hand high across the upper back, under the fold of the raised hood. "
        "At the top of the ramp one captive stumbles; her hood slides off, and her blanket spreads flat across her "
        "shoulders under the floodlight. Her number is half worn away: the letter and the first dash have faded past "
        "reading, and only 118-06 is left. A guard hauls her up, and the number is hidden again. Right behind her "
        "walks a hooded woman, head down, her own number hidden the same way."
    ) in v_text
    assert (
        "Each number sits under the fold of the raised hood. Near the top one captive stumbles. For a moment her "
        "hood slides off, and her blanket spreads flat across her shoulders under the floodlight. The number is half "
        "worn away; only 118-06 is left."
    ) in b_r2_text
    assert placement_text == (
        "on each captive's blanket, stenciled a hand high across the upper back, under the fold of the raised hood"
    )


def test_1c_has_no_literal_carrier_word_outside_the_clothing_phrase():
    scene_text = (ROOT / "source/scenes/1C.yaml").read_text(encoding="utf-8")
    clothing_removed = re.sub(r"grey blankets", "", scene_text, flags=re.I)
    assert "blanket" not in clothing_removed.casefold()
    assert "stencil" not in scene_text.casefold()
    assert "blanket" not in (ROOT / "source/scenes/1C.match.yaml").read_text(encoding="utf-8").casefold()
    assert "stencil" not in (ROOT / "source/scenes/1C.match.yaml").read_text(encoding="utf-8").casefold()
    catalog_text = (ROOT / "source/catalog.yaml").read_text(encoding="utf-8")
    catalog_record = re.search(r"(?ms)^  captive_numbers:\n.*?(?=^  \w)", catalog_text).group()
    assert "blanket" not in catalog_record.casefold()
    assert "stencil" not in catalog_record.casefold()


def test_one_carrier_edit_rewrites_every_carrier_text(tmp_path: Path):
    copied_root = compiled_story_copy(tmp_path)
    source_root = copied_root / "source"
    subprocess.run(
        [
            str(Path(__file__).parents[1] / ".venv/bin/python"),
            "-m",
            "storygame.story_cli",
            "--story",
            "continuity-initiative",
            "set",
            "catalog:terms.number_carrier",
            "{one: wristband, many: wristbands, marking: printed along the inside of the band, "
            'cover: under the cuff of the long sleeve, reveal: "her sleeve rides up, and her wristband shows", '
            "shown_name: printed numbers, short_name: bands}",
        ],
        cwd=source_root,
        check=True,
    )
    package = compile_source_tree(source_root)
    resolved = "\n".join(
        [
            story_text("outline:1C.2.prose", package=package),
            *story_value("outline:1C.2.details", package=package),
            story_text("scene:1C.placements.captive_numbers.text", package=package),
            story_text("scene:1C.brief", package=package),
            story_text("entity:captive_numbers.name", package=package),
            story_text("entity:captive_numbers.scoped_aliases[0]", package=package),
            story_text("entity:captive_numbers.scoped_aliases[1]", package=package),
            story_text("claim:k_sl_1c_h_r1.text", package=package),
            story_text("claim:k_sl_1c_b_r1.text", package=package),
        ]
    )
    assert "wristband" in story_text("outline:1C.2.prose", package=package)
    assert "stencil" not in resolved.casefold()
    assert "blanket" not in resolved.casefold().replace("grey blankets", "")


def test_the_dock_and_line_things_are_declared_plainly_and_placed_in_1c():
    items = {item.id: item for item in PACKAGE.world.items}
    for item_id, name in NEW_THINGS.items():
        assert item_id in items, f"missing world item {item_id}"
        item = items[item_id]
        assert item.name == name
        assert item.fixed is True
        assert item.owner is None and "'s " not in item.name
        assert item_id in _scene().item_ids and item_id in _scene().item_placements, item_id
    assert items["air_vents"].scoped_aliases == ("vents",)
    assert items["water_pallets"].scoped_aliases == ("pallets", "pallet")
    assert items["overhead_speaker"].scoped_aliases == ("speaker",)
    placements = _scene().item_placements
    assert placements["tire_tracks"].parent == "loading_docks"
    assert placements["air_vents"].parent == "loading_docks"
    assert placements["water_pallets"].parent == "loading_docks"
    assert placements["captive_numbers"].parent == "service_level"
    assert placements["overhead_speaker"].parent == "dock_ramp"
    assert placements["transfer_van"].parent == "service_level"
    assert all(placements[item_id].text for item_id in NEW_THINGS)
    assert {"dock_water_matched", "theorist_watches_door", "line_broadcast_heard"} <= set(PACKAGE.world.facts)


def test_three_new_optional_storylets_share_their_beats_windows_and_conditions():
    routes = _routes()
    expected_conditions = {
        "SL-1C-E": {("transfer_window_missed", False), ("emergency_water_label_read", True)},
        "SL-1C-F": {("facility_proof", True), ("transfer_window_missed", False)},
        "SL-1C-G": {("transfer_window_missed", False)},
    }
    for storylet_id, conditions in expected_conditions.items():
        route = routes[storylet_id]
        assert route.scene_id == "1C"
        assert len(route.realizations) == 1
        assert (route.earliest_turn, route.target_turn, route.latest_turn) == (0, 2, 4)
        actual = {(item.fact_id, item.equals) for item in route.activation_conditions}
        assert actual == conditions


def test_the_new_reveals_are_quiet_short_and_exact():
    entries = _entries()
    expected_evidence = {
        "k_sl_1c_e_r1": (
            ["look", "examine", "inspect", "read", "check", "search"],
            ["pallets", "pallet", "bottles", "water", "label"],
        ),
        "k_sl_1c_f_r1": (["watch", "study", "look at", "glance at", "notice"], [sw("$theorist.first")]),
        "k_sl_1c_g_r1": (
            ["listen", "hear"],
            ["vents", "speaker", "sound", "statement", "announcement", "broadcast", "hum"],
        ),
    }
    expected_requires = {
        "k_sl_1c_e_r1": {("transfer_window_missed", False), ("emergency_water_label_read", True)},
        "k_sl_1c_f_r1": {("facility_proof", True), ("transfer_window_missed", False)},
        "k_sl_1c_g_r1": {("transfer_window_missed", False)},
    }
    for entry_id, groups in expected_evidence.items():
        entry = entries[entry_id]
        assert entry.audience.kind == "public" and entry.audience.player_visible is True
        assert entry.available_in_scenes == ("1C",)
        assert entry.voiceable is False
        assert entry.relevance.priority == -1
        assert {(requirement.fact_id, requirement.equals) for requirement in entry.requires} == expected_requires[
            entry_id
        ]
        assert [list(group) for group in entry.action_evidence] == [*groups]
        assert entry.must_convey
        assert len(entry.statement) <= 90
        assert not any(
            word in entry.delivery_text.casefold() for word in ("selected", "janus", "selection", "contaminated")
        )
    assert {(operation.fact_id, operation.value) for operation in entries["k_sl_1c_e_r1"].establishes} == {
        ("dock_water_matched", True)
    }
    assert {(operation.fact_id, operation.value) for operation in entries["k_sl_1c_f_r1"].establishes} == {
        ("theorist_watches_door", True)
    }
    assert {(operation.fact_id, operation.value) for operation in entries["k_sl_1c_g_r1"].establishes} == {
        ("line_broadcast_heard", True),
        ("loop_voice_heard", True),
    }
    assert all(
        phrase in entries["k_sl_1c_e_r1"].delivery_text.casefold()
        for phrase in ("county label", "lot number", "thermos")
    )
    assert all(
        phrase in entries["k_sl_1c_f_r1"].delivery_text.casefold()
        for phrase in ("door", "somebody has to watch the door")
    )
    assert all(
        phrase in entries["k_sl_1c_g_r1"].delivery_text.casefold()
        for phrase in ("speaker", "emergency statement", "word for word")
    )


def test_friend_glimpse_contract_is_uncertain_and_preserves_its_metadata():
    entries = _entries()
    entry = entries["k_sl_1c_b_r2"]
    assert entry.voiceable is False
    assert entry.earn_when == sw("searches the ramp or the captives for $friend.first")
    assert entry.action_evidence == (
        ("search", "watch", "look for", "look at", "study", "scan"),
        (sw("$friend.first"), sw("$friend.nickname"), "woman", "hooded woman"),
        ("ramp", "captives", "prisoners", "van"),
    )
    assert entry.entity_ids == ()
    assert entry.aliases == ("captives confirmed alive", sw("$friend.first possible sighting").casefold())
    assert (entry.audience.kind, entry.audience.character_ids, entry.audience.player_visible) == ("public", (), True)
    assert entry.available_in_scenes == ("1C",)
    assert {(item.fact_id, item.equals) for item in entry.requires} == {
        ("facility_proof", True),
        ("transfer_window_missed", False),
    }
    assert [(item.op, item.fact_id, item.value) for item in entry.establishes] == [
        ("assert", "captives_confirmed_alive", True),
        ("assert", "friend_possible_sighting", True),
    ]
    assert (entry.source.kind, entry.source.storylet_id, entry.source.realization_id) == (
        "storylet_realization",
        "SL-1C-B",
        "SL-1C-B-R2",
    )
    assert (entry.relevance.entity_ids, entry.relevance.priority) == ((), 0)

    uncertain_text = f"{entry.statement} {entry.delivery_text}".casefold()
    assert not any(
        term in uncertain_text
        for term in (
            sw("is $friend.first.lower"),
            sw("was $friend.first.lower"),
            "it was her",
            sw("found $friend.first.lower"),
            "confirmed",
            "recogni",
        )
    )
    routes_text = repr(PACKAGE.storylet_routes.model_dump()).casefold()
    assert "friend_confirmed" not in routes_text
    assert "friend_found" not in routes_text


def _one_c_entry_text(entry) -> str:
    return f"{entry.statement} {entry.delivery_text or ''}"


def test_sl_1c_b_names_only_the_ramp_designation() -> None:
    designation_pattern = re.compile(r"\bC-\d{3}-\d{2}\b")
    entries = _entries()
    for entry_id in ("k_sl_1c_b_r1", "k_sl_1c_b_r2"):
        text = _one_c_entry_text(entries[entry_id])
        assert "118-06" in text
        assert set(designation_pattern.findall(text)) == set()


def test_friend_designation_appears_only_in_sl_1c_h() -> None:
    entries = _entries()
    for entry in entries.values():
        if "1C" in entry.available_in_scenes and entry.source.storylet_id != "SL-1C-H":
            assert "C-118-07" not in _one_c_entry_text(entry)


def test_1c_text_never_says_in_order_or_in_sequence() -> None:
    entries = _entries()
    for entry in entries.values():
        if "1C" in entry.available_in_scenes:
            text = _one_c_entry_text(entry).casefold()
            assert "in order" not in text
            assert "in sequence" not in text


def test_the_water_pallets_are_earned_only_after_the_thermos_label():
    state, engine = _engine(true_facts=("emergency_water_label_read",))
    handoff = _handoff(engine, state, "Inspect the water pallets.")
    assert handoff is not None and handoff.candidate.id == "k_sl_1c_e_r1"
    for facts in ((), ("emergency_water_label_read", "transfer_window_missed")):
        state, engine = _engine(true_facts=facts)
        handoff = _handoff(engine, state, "Inspect the water pallets.")
        assert handoff is None or handoff.candidate.id != "k_sl_1c_e_r1"


def test_watching_theorist_and_listening_to_the_vents_reach_their_reveals():
    state, engine = _engine(true_facts=("facility_proof",))
    handoff = _handoff(engine, state, sw("Watch $theorist.first."))
    assert handoff is not None and handoff.candidate.id == "k_sl_1c_f_r1"
    state, engine = _engine()
    handoff = _handoff(engine, state, sw("Watch $theorist.first."))
    assert handoff is None or handoff.candidate.id != "k_sl_1c_f_r1"
    state, engine = _engine()
    handoff = _handoff(engine, state, "Listen to the air vents.")
    assert handoff is not None and handoff.candidate.id == "k_sl_1c_g_r1"
