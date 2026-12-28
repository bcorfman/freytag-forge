from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from storygame.fast_yaml import load as load_yaml
from storygame.personas import _ScriptedProvider
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.item_facts import ItemFactsProvider
from storygame.runtime.seating import _command_names_thing
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

ROOT = Path(__file__).parents[1]
STORY = ROOT / "data" / "stories" / "continuity-initiative"
PACKAGE = load_story_package(STORY)
STALL_COMMAND = "Inspect the nearest concrete feature for a safe route."


def _source_scene(scene_id: str, match: bool = False) -> dict[str, Any]:
    suffix = ".match.yaml" if match else ".yaml"
    path = STORY / "source" / "scenes" / f"{scene_id}{suffix}"
    return load_yaml(path.read_text(encoding="utf-8"), f"scenes/{scene_id}{suffix}")


def _source_texts(value: Any, *, path: tuple[str, ...] = ()) -> list[tuple[tuple[str, ...], str]]:
    if isinstance(value, str):
        return [(path, value)]
    if isinstance(value, Mapping):
        return [item for key, child in value.items() for item in _source_texts(child, path=(*path, str(key)))]
    if isinstance(value, list):
        return [item for index, child in enumerate(value) for item in _source_texts(child, path=(*path, str(index)))]
    return []


def _start_3a(facts: tuple[str, ...] = ()) -> tuple[RuntimeState, RuntimeEngine, _ScriptedProvider]:
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = "3A"
    state.phase = next(scene.metadata.freytag_phase for scene in PACKAGE.scenes if scene.metadata.scene_id == "3A")
    state._assert_scene_entry_fact("3A")
    for fact_id in facts:
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    provider = _ScriptedProvider(PACKAGE, state)
    return state, RuntimeEngine(state, provider), provider


def test_override_codes_use_the_one_use_authorization_lexicon() -> None:
    """The authorization item has the player-facing name and every required matching alias."""
    item = next((item for item in PACKAGE.world.items if item.id == "override_codes"), None)
    assert item is not None
    if item is None:
        return

    facts = RuntimeState.bootstrap(PACKAGE).facts
    names = {*world_for(PACKAGE, facts).names("override_codes"), *item.scoped_aliases}

    assert item.name == "one-use authorization"
    assert {
        "one-use authorization",
        "authorization",
        "gate authorization",
        "emergency gate authorization",
        "override codes",
        "emergency override codes",
    } <= names


def test_3a_authorization_fact_leaves_a_visible_carried_item() -> None:
    """Asserting military override availability in 3A leaves the authorization carried and visible."""
    state, engine, provider = _start_3a(("military_override_codes_available",))
    provider.selected = ()
    engine.turn(STALL_COMMAND)
    world = world_for(PACKAGE, state.facts)

    assert world.holder("override_codes") == PACKAGE.world.protagonist_id
    assert world.is_visible("override_codes")


def test_3a_authorization_commands_match_the_carried_item_and_show_it_to_narrator() -> None:
    """Both authorization phrasings resolve to the carried item and its held line reaches narration."""
    state, engine, provider = _start_3a(("military_override_codes_available",))
    provider.selected = ()
    engine.turn(STALL_COMMAND)
    world = world_for(PACKAGE, state.facts)
    item = next(item for item in PACKAGE.world.items if item.id == "override_codes")
    names = (*world.names("override_codes"), *item.scoped_aliases)

    commands = (
        "Use my one-use authorization on the emergency surface gates.",
        "Show the authorization to the gate reader.",
    )
    assert all(_command_names_thing(command, names) for command in commands)

    narrator = ItemFactsProvider(
        worker_url="",
        token="",
        state=state,
        item_facts={},
        mode="single_call",
        seed_from_package=True,
    )
    item_name = world.name("override_codes")
    narrator._selected_names = [item_name]
    narrator._referred_names = [item_name]
    held_lines = narrator._things_block(narration=True).splitlines()

    assert any(
        "one-use authorization" in line.casefold() and sw("held by: $player.first.lower") in line.casefold()
        for line in held_lines
    )


def test_authorization_text_in_act_three_has_one_catalog_item_cover() -> None:
    """Every act-three authorization mention is covered by override_codes, which is the only 3A item with that name."""
    facts = RuntimeState.bootstrap(PACKAGE).facts
    world = world_for(PACKAGE, facts)
    auth_items = [
        item.id
        for item in PACKAGE.world.items
        if any("authorization" in name.casefold() for name in world.names(item.id))
    ]
    assert auth_items == ["override_codes"]

    scene = _source_scene("3A")
    scene_item_ids = tuple(scene.get("items", ()) or ())
    auth_scene_items = [
        item_id
        for item_id in scene_item_ids
        if any("authorization" in name.casefold() for name in world.names(item_id))
    ]
    assert auth_scene_items == ["override_codes"]

    authorization_text = []
    for scene_id in ("3A", "3B", "3C"):
        for match in (False, True):
            for path, text in _source_texts(_source_scene(scene_id, match)):
                if "authorization" in text.casefold():
                    authorization_text.append((scene_id, match, path, text))
    assert authorization_text
    uncovered = [entry for entry in authorization_text if not auth_items]
    assert uncovered == []


def test_authorization_alias_does_not_leak_into_early_scene_catalog_entries() -> None:
    """Early-scene items and places do not acquire the authorization aliases."""
    state = RuntimeState.bootstrap(PACKAGE)
    world = world_for(PACKAGE, state.facts)
    early_scene_ids = {"1A", "1B", "1C", "2A", "2B", "2C"}
    placed_ids: set[str] = set()
    for scene in PACKAGE.scenes:
        if scene.metadata.scene_id not in early_scene_ids:
            continue
        placed_ids.add(scene.metadata.location_id)
        placed_ids.update(scene.metadata.item_placements)
    for entity_id in tuple(placed_ids):
        placed_ids.update(world.chain(entity_id))

    leaked = []
    for entity_id in sorted(placed_ids):
        if entity_id == "override_codes" or not world.exists(entity_id):
            continue
        if not (world.is_a(entity_id, "item") or world.is_a(entity_id, "area")):
            continue
        names = {name.casefold() for name in world.names(entity_id)}
        if names & {"authorization", "gate authorization"}:
            leaked.append(entity_id)

    assert leaked == []
