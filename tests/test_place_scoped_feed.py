from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

import storygame.runtime.cloudflare as cloudflare
from storygame.runtime.capture import build_capture_provider
from storygame.runtime.facts import Fact
from storygame.runtime.item_facts import ItemFactsProvider
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import apply_scene_placements, apply_world_effects, world_for
from storygame.story_package.loader import StoryPackageError, load_story_package
from storygame.story_package.models import (
    Audience,
    Character,
    CharacterPlacement,
    FactDefinition,
    Item,
    ItemPlacement,
    KindDeclaration,
    KnowledgeCatalog,
    KnowledgeDefinition,
    KnowledgeIndexes,
    Location,
    Npc,
    PacingSource,
    RevealSource,
    RouteOperation,
    Scene,
    SceneBeat,
    SceneFrame,
    SceneMetadata,
    ScenePacing,
    StoryletRoutesSource,
    StoryPackage,
    WorldSource,
)
from storygame.story_source.diagnostics import SourceError
from tests.story_source.helpers import compiled_story_copy, load_compiled_copy
from tests.story_words import sw, sw_frozen_data

ROOT = Path(__file__).parents[1]
PACKAGE = load_story_package(ROOT / "data/stories/continuity-initiative")
GOLDENS = sw_frozen_data(json.loads((ROOT / "tests/fixtures/place_feed/baseline_prompts.json").read_text()))
REMOVED_1A_AMBIENT = sw(
    " A drawer on $friend.first's workstation has $player.first's initials, KMS, newly carved into it. $player.first did not carve them."  # noqa: E501
)
OLD_DRAWER_STATE = sw("- drawer. Place: in $friend.first's workstation. State: closed. It can be: open.")
DRAWER_STATE = f"{OLD_DRAWER_STATE} State: flush. It can be: gapped."
OLD_DEADBOLT_STATE = "- back door deadbolt. Place: on the back door."
BACK_DOOR_STATE = "- back door. Place: back hall. State: open. It can be: closed."
REWRITTEN_1A_LINES = (
    ("- back door. Place: Michelle's kitchen.", "- back door. Place: back hall."),
    (
        "- splinters around the back door frame. Place: around the back door frame.",
        "- back door frame. Place: around the back door.",
    ),
    ("- workstation. Place: across the kitchen from the back door.", "- workstation. Place: across the kitchen."),
    (
        sw("$friend.first's home is otherwise untouched, but the back door has been forced. ")
        + "The deadbolt is still thrown.",
        sw("$friend.first's home is barely disturbed, but the back door stands ajar."),
    ),
    (
        "- reading glasses. Place: folded on her manuscript pages.",
        "- reading glasses. Place: on the floor with the manuscript pages, unbroken.",
    ),
    (
        sw("- mug of tea. Place: on $friend.first's workstation.\n"),
        sw("- mug of tea. Place: on $friend.first's workstation. State: steaming. It can be: faintly warm.\n"),
    ),
    (
        "- manuscript pages. Place: marked in red pen.",
        "- manuscript pages. Place: dumped on the floor next to the workstation chair, marked in red pen.",
    ),
)


def _updated_baseline_order(text: str) -> str:
    home_prefixes = (
        "- house gate.",
        "- wall calendar.",
        "- refrigerator.",
        "- lake photograph.",
        "- manuscript pages.",
        sw("- $player.first."),
        sw("- $player.first's laptop."),
        sw("- $player.first's truck."),
    )

    def reorder_home_chunk(chunk: str) -> str:
        lines = chunk.splitlines(keepends=True)
        moved = [line for line in lines if line.startswith(home_prefixes)]
        if not moved or not any(line.startswith("- workstation.") for line in lines):
            return chunk
        remaining = [line for line in lines if not line.startswith(home_prefixes)]
        for index, line in enumerate(remaining):
            if line.startswith("- workstation."):
                remaining[index + 1 : index + 1] = sorted(
                    moved,
                    key=lambda value: home_prefixes.index(
                        next(prefix for prefix in home_prefixes if value.startswith(prefix))
                    ),
                )
                break
        return "".join(remaining)

    text = "\n\n".join(reorder_home_chunk(chunk) for chunk in text.split("\n\n"))
    park_truck = sw("- $player.first's truck. Place: Los Angeles park.\n")
    text = text.replace(park_truck, "")
    park_anchor = "- picnic blanket. Place: spread on the grass.\n"
    text = text.replace(park_anchor, park_anchor + park_truck)
    magnet = "- pear-shaped magnet. Place: holding the lake photograph to the refrigerator.\n"
    watch = sw("- $player.first's watch. Held by: $player.first.\n")
    drawer_items = (
        "- binder clips. Place: drawer.\n"
        "- drawer markings. Place: scratched into the drawer front.\n"
        "- pens. Place: drawer.\n"
        "- spare batteries. Place: drawer.\n"
        "- stapler. Place: drawer.\n"
    )
    old_items = (
        "- binder clips. Place: drawer.\n"
        "- pens. Place: drawer.\n"
        "- spare batteries. Place: drawer.\n"
        "- stapler. Place: drawer.\n"
    )
    drawer = "- drawer. Place: in Michelle's workstation."
    drawer_state = f"{drawer} State: closed. It can be: open. State: flush. It can be: gapped."
    text = text.replace(drawer_state + "\n" + old_items, drawer_items + drawer_state + "\n")
    text = text.replace(drawer + "\n" + old_items, drawer_items + drawer + "\n")
    return text.replace(magnet + watch, watch + magnet)


class _Response:
    def __init__(self, body: object | None = None) -> None:
        if body is None:
            body = {"narration": json.dumps({"segments": [{"kind": "narration", "text": "Fixture."}]})}
        self.body = json.dumps(body).encode()

    def read(self) -> bytes:
        return self.body

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_args: object) -> bool:
        return False


def _stub_transport(
    monkeypatch: pytest.MonkeyPatch, *, matching_reply: dict[str, object] | None = None
) -> list[dict[str, object]]:
    captured: list[dict[str, object]] = []

    def open_request(request, **_kwargs: object) -> _Response:
        payload = json.loads(request.data)
        captured.append(payload)
        if matching_reply is not None and payload["system"].startswith("You match names in a story game"):
            return _Response(matching_reply)
        return _Response()

    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "https://worker.example")
    monkeypatch.setenv("CLOUDFLARE_WORKER_TOKEN", "")
    monkeypatch.setattr(cloudflare, "urlopen", open_request)
    import storygame.runtime.jev as jev

    monkeypatch.setattr(
        jev.JevClient,
        "from_environment",
        classmethod(lambda cls: SimpleNamespace(ask=lambda *_args: {})),
    )
    return captured


def _state_at(place_id: str | None, *, scene_id: str = "1A") -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    if scene_id != "1A":
        state.current_scene_id = scene_id
        state.phase = next(
            scene.metadata.freytag_phase for scene in PACKAGE.scenes if scene.metadata.scene_id == scene_id
        )
        state._assert_scene_entry_fact(scene_id)
        apply_scene_placements(PACKAGE, state.facts, scene_id)
    if place_id is not None:
        result = world_for(PACKAGE, state.facts).move(PACKAGE.world.protagonist_id, place_id)
        assert result.ok, result.reason
    return state


def _turn_prompt(
    monkeypatch: pytest.MonkeyPatch,
    state: RuntimeState,
    command: str = "Look around.",
    *,
    match_all_things: bool = False,
) -> dict:
    matching_reply = {} if match_all_things else None
    captured = _stub_transport(monkeypatch, matching_reply=matching_reply)
    provider = build_capture_provider(state)
    if matching_reply is not None:
        matching_reply.update({"refers": list(provider.item_facts), "same_as": {}})
    provider._selected_names = list(provider.item_facts)
    if match_all_things:
        provider.prepare_turn(command)
    provider(command)
    assert captured
    return captured[-1]


def _opening_prompt(monkeypatch: pytest.MonkeyPatch, state: RuntimeState) -> dict:
    captured = _stub_transport(monkeypatch)
    provider = build_capture_provider(state)
    provider.opening()
    assert captured
    return captured[-1]


@pytest.mark.parametrize(
    ("label", "place", "command"),
    (
        ("1a_mcgehee_home_look_around", "friend_home", "Look around."),
        ("1a_kitchen_look_around", "kitchen", "Look around."),
    ),
)
def test_in_scene_prompts_are_byte_identical_to_baselines(
    monkeypatch: pytest.MonkeyPatch, label: str, place: str, command: str
) -> None:
    prompt = _turn_prompt(monkeypatch, _state_at(place), command)
    expected = GOLDENS[label]["requests"][0]
    assert prompt["system"] == expected["system"]
    expected_user = (
        expected["user"]
        .replace(REMOVED_1A_AMBIENT, "")
        .replace(OLD_DRAWER_STATE, DRAWER_STATE)
        .replace("- back door. Place: Michelle's kitchen.", BACK_DOOR_STATE, 1)
        .replace(
            "- center console. Place: Kristin's truck.",
            "- Kristin's watch. Held by: Kristin.\n- center console. Place: Kristin's truck.",
        )
    )
    for old, new in REWRITTEN_1A_LINES:
        # The mug's state shows only on its first, in-scene listing.
        expected_user = expected_user.replace(old, new, 1 if "mug of tea" in old else -1)
    expected_user = _updated_baseline_order(expected_user)
    assert prompt["user"] == expected_user


@pytest.mark.parametrize(("label", "scene_id"), (("1b_entry_opening", "1B"),))
def test_entry_prompts_are_byte_identical_to_baselines(
    monkeypatch: pytest.MonkeyPatch, label: str, scene_id: str
) -> None:
    prompt = _opening_prompt(monkeypatch, _state_at(None, scene_id=scene_id))
    expected = GOLDENS[label]["requests"][0]
    assert prompt["system"] == expected["system"]
    assert prompt["user"] == _updated_baseline_order(expected["user"])


def test_2a_entry_prompt_uses_the_facility_gate_contract(monkeypatch: pytest.MonkeyPatch) -> None:
    prompt = _opening_prompt(monkeypatch, _state_at(None, scene_id="2A"))
    assert "The scene takes place at Facility perimeter." in prompt["user"]
    assert "a shift supervisor walks out to meet them" in prompt["user"]
    assert "Prove the cooling system is failing to get inside" in prompt["user"]


@pytest.mark.parametrize("place", ("outside_house", "truck_driver_seat"))
def test_outside_feed_uses_the_visible_place_and_local_things(monkeypatch: pytest.MonkeyPatch, place: str) -> None:
    prompt = _turn_prompt(monkeypatch, _state_at(place))
    user = prompt["user"]
    assert sw("$friend.first's house stands behind a low gate.") in user
    assert sw("$player.first's truck") in user
    assert sw("$player.first's laptop") in user
    assert "house gate" in user
    if place == "outside_house":
        assert sw("SCENE:\n- $player.first is outside the house.") in user
    for hidden in (
        "drawer",
        "pens",
        "stapler",
        "spare batteries",
        sw("$friend.first's phone"),
        "workstation",
        "wooden chair",
        "back door has been forced",
        "thin gap",
    ):
        assert hidden.casefold() not in user.casefold()


@pytest.mark.parametrize("place", ("outside_house", "truck_driver_seat"))
def test_matcher_refers_do_not_defeat_place_scope(monkeypatch: pytest.MonkeyPatch, place: str) -> None:
    user = _turn_prompt(monkeypatch, _state_at(place), match_all_things=True)["user"]

    for hidden in (
        "drawer",
        "pens",
        "stapler",
        "spare batteries",
        sw("$friend.first's phone"),
        "workstation",
        "wooden chair",
        "kitchen floor",
    ):
        assert hidden.casefold() not in user.casefold()


def test_literal_command_keeps_a_distant_thing_despite_matcher_refers(monkeypatch: pytest.MonkeyPatch) -> None:
    user = _turn_prompt(
        monkeypatch,
        _state_at("outside_house"),
        "Open the drawer.",
        match_all_things=True,
    )["user"]

    assert "- drawer." in user


def test_seated_outside_feed_has_exact_where_bullet(monkeypatch: pytest.MonkeyPatch) -> None:
    user = _turn_prompt(monkeypatch, _state_at("truck_driver_seat"))["user"]
    assert sw("SCENE:\n- $player.first is in the driver's seat of $player.first's truck, outside the house.") in user
    assert sw("$player.first. Place: driver's seat.") in user


def test_unplaced_protagonist_gets_the_in_house_feed(monkeypatch: pytest.MonkeyPatch) -> None:
    unplaced = _state_at("friend_home")
    assert world_for(PACKAGE, unplaced.facts).set_unplaced("player", "unknown").ok

    unplaced_prompt = _turn_prompt(monkeypatch, unplaced)
    in_house_prompt = _turn_prompt(monkeypatch, _state_at("friend_home"))

    assert unplaced_prompt["system"] == in_house_prompt["system"]
    assert "\n".join(
        line for line in unplaced_prompt["user"].splitlines() if not line.startswith(sw("- $player.first."))
    ) == "\n".join(line for line in in_house_prompt["user"].splitlines() if not line.startswith(sw("- $player.first.")))
    assert sw("$friend.first's home is barely disturbed") in unplaced_prompt["user"]
    assert sw("- drawer. Place: in $friend.first's workstation.") in unplaced_prompt["user"]
    assert "WHERE:" not in unplaced_prompt["user"]


def test_protagonist_in_narrator_named_house_room_gets_the_in_house_feed(monkeypatch: pytest.MonkeyPatch) -> None:
    state = _state_at("friend_home")
    world = world_for(PACKAGE, state.facts)
    created = world.create("a narrator named room", parent="friend_home", kind="area")
    assert created.ok and created.id
    assert world.move("player", created.id).ok

    prompt = _turn_prompt(monkeypatch, state)

    assert sw("- drawer. Place: in $friend.first's workstation.") in prompt["user"]
    assert sw("$friend.first's house stands behind a low gate.") not in prompt["user"]


def test_command_referred_distant_thing_remains_in_things(monkeypatch: pytest.MonkeyPatch) -> None:
    state = _state_at("outside_house")
    _stub_transport(monkeypatch)
    provider = build_capture_provider(state)
    provider._selected_names = list(provider.item_facts)
    provider._referred_names = ["drawer"]
    user = provider._section_user_prompt(provider.assemble_turn_prompt("Open the drawer.")["context"])
    assert "- drawer." in user


def test_name_matching_prompt_keeps_the_full_scene_list(monkeypatch: pytest.MonkeyPatch) -> None:
    state = _state_at("outside_house")
    _stub_transport(monkeypatch)
    provider = build_capture_provider(state)
    matching = provider._match_payload("Look around.", [])
    assert matching["system"].startswith("You match names in a story game")
    for name in ("drawer", "pens", "stapler", sw("$friend.first's phone"), "workstation", "back door"):
        assert f"- {name}." in matching["user"]


def test_loader_rejects_blank_location_description(tmp_path: Path) -> None:
    root = compiled_story_copy(tmp_path)
    catalog_path = root / "source/catalog.yaml"
    catalog = yaml.safe_load(catalog_path.read_text(encoding="utf-8"))
    catalog["places"]["outside_house"]["description"] = "  "
    catalog_path.write_text(yaml.safe_dump(catalog, sort_keys=False), encoding="utf-8")
    with pytest.raises((StoryPackageError, SourceError), match="description must be a non-blank string"):
        load_compiled_copy(root)


def test_reach_scoped_committed_statements_follow_the_protagonist(monkeypatch: pytest.MonkeyPatch) -> None:
    inside = _state_at("friend_home")
    outside = _state_at("outside_house")
    for state in (inside, outside):
        state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="false"))
        state.facts.assert_fact(Fact(predicate="drawer_gap_pointed_out", subject="story", value="true"))
        state.facts.assert_fact(Fact(predicate="drawer_gap_rechecked", subject="story", value="true"))
        state.facts.assert_fact(Fact(predicate="drawer_opened", subject="story", value="true"))
        state.facts.assert_fact(Fact(predicate="drawer_initials_found", subject="story", value="true"))
        apply_world_effects(PACKAGE, state.facts)
    inside_user = _turn_prompt(monkeypatch, inside)["user"]
    outside_user = _turn_prompt(monkeypatch, outside)["user"]
    assert sw("$player.first looks over the drawer.") in inside_user
    assert "The workstation drawer has been opened." in inside_user
    assert "thin gap" not in outside_user


def _synthetic_package() -> StoryPackage:
    scene = Scene(
        metadata=SceneMetadata(
            scene_id="1A",
            location_id="room",
            freytag_phase="exposition",
            objective="find the key",
            item_ids=("car", "driver_seat", "held_key", "lamp", "remote_statue"),
            entry_text="A room waits.",
            item_placements={
                "car": ItemPlacement(parent="yard"),
                "driver_seat": ItemPlacement(parent="car"),
                "held_key": ItemPlacement(parent="hero"),
                "lamp": ItemPlacement(parent="room"),
                "remote_statue": ItemPlacement(parent="room"),
            },
            character_placements={"hero": CharacterPlacement(parent="room")},
        ),
        prose="A room.",
        beats={
            "opening": SceneBeat(
                id="1A.1", anchor="opening", title="Opening", prose="A room.", details=("One.", "Two.", "Three.")
            )
        },
        opening_beat=SceneBeat(
            id="1A.1", anchor="opening", title="Opening", prose="A room.", details=("One.", "Two.", "Three.")
        ),
    )
    knowledge = KnowledgeDefinition(
        id="near_statue",
        statement="The statue bears a blue mark.",
        entity_ids=("remote_statue",),
        reach_entity_ids=("remote_statue",),
        aliases=("blue statue",),
        audience=Audience(kind="public", player_visible=True),
        available_in_scenes=("1A",),
        establishes=(RouteOperation(op="assert", fact_id="statue_known", value=True),),
        source=RevealSource(kind="scene_entry"),
    )
    world = WorldSource(
        story_id="second_story",
        protagonist_id="hero",
        locations=(
            Location(id="room", name="the room"),
            Location(id="yard", name="the yard", description="A small yard surrounds the room."),
        ),
        npcs=(Npc(id="hero", name="Ari"),),
        items=(
            Item(id="car", name="a blue car", kind="vehicle"),
            Item(
                id="driver_seat",
                name="driver seat",
                kind="seat",
                seat_for="car",
                enter_text="Ari sits down.",
                leave_text="Ari stands up.",
            ),
            Item(id="held_key", name="brass key"),
            Item(id="lamp", name="lamp"),
            Item(id="remote_statue", name="stone statue"),
        ),
        kinds=(KindDeclaration(id="seat", is_=("furniture", "supporter"), enterable=True),),
        facts=("scene_1a_entry_known", "statue_known"),
    )
    catalog = KnowledgeCatalog(
        schema_version="2.0",
        facts=(
            FactDefinition(id="scene_1a_entry_known", purpose="entry"),
            FactDefinition(id="statue_known", purpose="statue"),
        ),
        scene_frames=(SceneFrame(scene_id="1A", situation="The room is ready.", pressure="Find the key"),),
        knowledge=(knowledge,),
    )
    indexes = KnowledgeIndexes(
        by_id={knowledge.id: knowledge},
        facts_to_knowledge={},
        source_to_knowledge={},
        scene_to_candidates={"1A": ()},
        alias_to_knowledge={},
        audience_to_known_terms={},
        prerequisite_dependents={},
    )
    return StoryPackage(
        story_id="second_story",
        protagonist_id="hero",
        characters=(Character(id="hero", name="Ari", bio="A traveler."),),
        scenes=(scene,),
        world=world,
        pacing=PacingSource(
            budget_seconds=10,
            scenes=(ScenePacing(scene_id="1A", min_turns=0, nudge_after_turns=1, handoff_after_turns=1),),
            transitions=(),
        ),
        storylets=(),
        storylet_routes=StoryletRoutesSource(
            story_id="second_story", canonical_scene_chain=("1A",), sole_ending_scene_id="1A", storylets=()
        ),
        knowledge=catalog,
        knowledge_indexes=indexes,
        deliveries=(),
    )


def _synthetic_provider(state: RuntimeState) -> ItemFactsProvider:
    provider = ItemFactsProvider(
        worker_url="",
        token="",
        state=state,
        item_facts={},
        mode="single_call",
        seed_from_package=True,
        held_by=True,
    )
    provider._selected_names = list(provider.item_facts)
    return provider


def test_synthetic_story_proves_place_scope_and_literal_command_scope() -> None:
    package = _synthetic_package()
    inside = RuntimeState.bootstrap(package)
    inside.facts.assert_fact(Fact(predicate="statue_known", subject="story", value="true"))
    inside_provider = _synthetic_provider(inside)
    inside_user = inside_provider._section_user_prompt(inside_provider.assemble_turn_prompt("Look around.")["context"])
    assert "The room is ready." in inside_user
    assert "The statue bears a blue mark." in inside_user
    assert "SCENE:" in inside_user and "Ari is" not in inside_user.split("SCENE:", 1)[1].split("\n\n", 1)[0]

    outside = RuntimeState.bootstrap(package)
    outside.facts.assert_fact(Fact(predicate="statue_known", subject="story", value="true"))
    assert world_for(package, outside.facts).move("hero", "yard").ok
    outside_provider = _synthetic_provider(outside)
    outside_provider._referred_names = list(outside_provider.item_facts)
    bare_user = outside_provider._section_user_prompt(outside_provider.assemble_turn_prompt("Look around.")["context"])
    assert "- stone statue." not in bare_user
    assert "- lamp." not in bare_user

    outside_provider._referred_names = ["stone statue"]
    outside_user = outside_provider._section_user_prompt(
        outside_provider.assemble_turn_prompt("Look at the stone statue.")["context"]
    )
    assert "A small yard surrounds the room." in outside_user
    assert "The room is ready." not in outside_user
    assert "The statue bears a blue mark." not in outside_user
    assert "- stone statue." in outside_user
    assert "- lamp." not in outside_user

    seated = RuntimeState.bootstrap(package)
    assert world_for(package, seated.facts).move("hero", "driver_seat").ok
    seated_provider = _synthetic_provider(seated)
    seated_user = seated_provider._section_user_prompt(seated_provider.assemble_turn_prompt("Look around.")["context"])
    assert "SCENE:\n- Ari is in the driver seat of a blue car, the yard." in seated_user


def test_synthetic_unplaced_protagonist_gets_the_in_scene_feed() -> None:
    package = _synthetic_package()
    unplaced = RuntimeState.bootstrap(package)
    unplaced.facts.assert_fact(Fact(predicate="statue_known", subject="story", value="true"))
    assert world_for(package, unplaced.facts).set_unplaced("hero", "unknown").ok

    provider = _synthetic_provider(unplaced)
    user = provider._section_user_prompt(provider.assemble_turn_prompt("Look around.")["context"])

    assert "The room is ready." in user
    assert "The statue bears a blue mark." in user
    assert "- lamp." in user
    assert "WHERE:" not in user
