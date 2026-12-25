"""Offline characterization of late-scene vocabulary, records, and custody."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bench.core import advance_state_to_scene
from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.contracts import NarrationSegment, ResolvedTurnProposal
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.narration_safety import NarrationSafetyValidator
from storygame.runtime.reference_resolution import resolve_references
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import ProposalValidationError
from storygame.runtime.world_model import apply_scene_placements, world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
LOCATIONS = {location.id: location for location in PACKAGE.world.locations}

EXPECTED_PLACE_FORMS_BY_SCENE = {
    "1A": (
        sw("$friend.first's house"),
        sw("$friend.first's home"),
        "the house",
        sw("$friend.first's kitchen"),
        "kitchen",
        "the kitchen",
        "back hall",
        "outside the house",
        "outside",
        "the yard",
        "the driveway",
        "the street",
        "the curb",
        "the front of the house",
        "inside",
        "indoors",
        "the living room",
        "the front room",
        "the hallway",
        "front hall",
    ),
    "1B": ("Los Angeles park",),
    "1C": ("dock ramp", "loading docks", "freight terminal", "abandoned freight terminal", "service level"),
    "2A": (
        "Facility perimeter",
        sw("$theorist.first's hideout"),
        "hideout",
        "communications center",
        "infrastructure corridors",
        "restricted infrastructure corridors",
        "infrastructure corridor",
    ),
    "2B": (
        "records archive",
        "restricted records archive",
        sw("$secret_system archive"),
        "infrastructure corridors",
        "restricted infrastructure corridors",
        "infrastructure corridor",
    ),
    "2C": ("command levels", "command level", "upper command corridors"),
    "3A": ("detention level", "Los Angeles surface"),
    "3B": (
        "Broadcast relay",
        "relay",
        "broadcast chamber",
        "security corridors",
        "executive office",
        "Los Angeles surface",
    ),
    "3C": (
        "Broadcast relay",
        "relay",
        "executive office",
        "maintenance network",
        "maintenance route",
        "maintenance routes",
        "maintenance tunnel",
        "maintenance tunnels",
        "broadcast chamber",
        "Los Angeles surface",
    ),
}

GUARD_SCENES = {"1C", "2C", "3A", "3C"}
GUARD_ALIASES = ("guard", "corridor guards", "her guards", "armored guards", "armored team", "armored teams")
EXPECTED_SCOPED_ALIASES_BY_SCENE = {
    "1A": {
        "chair": "workstation_chair",
        "front gate": "house_gate",
        "gate": "house_gate",
        "mug": "friend_tea_mug",
        "tea": "friend_tea_mug",
        "glasses": "friend_reading_glasses",
        "pages": "manuscript_pages",
        "paper": "manuscript_pages",
        "papers": "manuscript_pages",
        "frame": "back_door_splinters",
        "lock": "back_door_deadbolt",
        "door lock": "back_door_deadbolt",
        "radio": "truck_radio",
        "armrest": "truck_center_console",
        "center armrest": "truck_center_console",
        "photograph": "lake_photograph",
        "photo": "lake_photograph",
        "fridge": "kitchen_refrigerator",
        "magnet": "refrigerator_magnet",
        "phone": "friend_phone",
        "watch": "player_watch",
        "laptop": "player_laptop",
        "truck": "player_truck",
    },
    "1B": {
        "armrest": "truck_center_console",
        "center armrest": "truck_center_console",
        "bench": "park_bench",
        "drain": "storm_drain",
        "tunnel": "storm_drain",
        "photograph": "friend_photograph",
        "photo": "friend_photograph",
        "truck": "player_truck",
        "token": "route_clue",
        sw("$friend.first's photograph"): "friend_photograph",
        sw("$friend.first's photo"): "friend_photograph",
    },
    "1C": {
        "armrest": "truck_center_console",
        "center armrest": "truck_center_console",
        "captives": "captives",
        "captive": "captives",
        "prisoner": "captives",
        "prisoners": "captives",
        "vents": "air_vents",
        "pallets": "water_pallets",
        "pallet": "water_pallets",
        "speaker": "overhead_speaker",
        "truck": "player_truck",
        "watch": "player_watch",
        "stencils": "captive_numbers",
        "blanket numbers": "captive_numbers",
        "numbers": "captive_numbers",
        "van": "transfer_van",
        "token": "route_clue",
    },
    "2A": {
        "servers": "hideout_servers",
        "manifold": "cooling_manifold",
        "gate": "facility_gate",
        "front gate": "facility_gate",
        "access panel": "cooling_service_archive_panel",
        "hidden panel": "cooling_service_archive_panel",
        "concealed panel": "cooling_service_archive_panel",
        "panel": "cooling_service_archive_panel",
        "grille": "cooling_service_archive_panel",
        "ventilation grille": "cooling_service_archive_panel",
        "seam": "cooling_service_archive_panel",
        "badge": "tech_badge",
        "shed": "pump_shed",
        "pickup": "pump_truck",
        "log": "alarm_log",
        "tablet": "alarm_log",
        "camera": "security_camera",
    },
    "2B": {
        "Michelle's note": "reply_note",
        "note": "reply_note",
        "access panel": "cooling_service_archive_panel",
        "hidden panel": "cooling_service_archive_panel",
        "concealed panel": "cooling_service_archive_panel",
        "panel": "cooling_service_archive_panel",
        "radio": "audit_radio",
        "her radio": "audit_radio",
        "clerk's radio": "audit_radio",
        "grille": "cooling_service_archive_panel",
        "ventilation grille": "cooling_service_archive_panel",
        "seam": "cooling_service_archive_panel",
        "case": "evidence_case",
        "sealed case": "evidence_case",
        "steel case": "evidence_case",
        "binders": "binder_cart",
        "cart": "binder_cart",
        "cart of binders": "binder_cart",
        "sweep reader": "sweep_reader",
        "plate": "case_plate",
    },
    "2C": {
        "guard": "corridor_guards",
        "camera": "corridor_camera",
        "tags": "cart_tags",
        "tag": "cart_tags",
        "cart tag": "cart_tags",
        "token": "route_clue",
        "stair door": "transfer_stair_door",
        "case": "evidence_case",
        "sealed case": "evidence_case",
        "steel case": "evidence_case",
        "route ticket": "route_ticket",
    },
    "3A": {
        "tags": "wrist_tags",
        "treatment wing door": "treatment_wing_door",
        "door to the treatment wing": "treatment_wing_door",
        "tag": "wrist_tags",
        "wrist tag": "wrist_tags",
        "reader": "checkpoint_reader",
        "card reader": "checkpoint_reader",
        "prisoners": "captives",
        "prisoner": "captives",
        "captives": "captives",
        "captive": "captives",
        "watch": "player_watch",
        "token": "route_clue",
        "slip": "records_transfer_slip",
        "reader on the treatment-wing door": "treatment_wing_reader",
        "door reader": "treatment_wing_reader",
        "treatment wing reader": "treatment_wing_reader",
        "case": "evidence_case",
        "sealed case": "evidence_case",
        "steel case": "evidence_case",
        "authorization": "override_codes",
        "gate authorization": "override_codes",
        "emergency gate authorization": "override_codes",
        "radio": "secret_channel",
    },
    "3B": {
        "case": "evidence_case",
        "sealed case": "evidence_case",
        "steel case": "evidence_case",
        "medical records": "detention_medical_records",
        "survivor records": "detention_medical_records",
        "experiment records": "detention_medical_records",
        "records": "detention_medical_records",
        "signed records": "detention_medical_records",
        "treatment files": "detention_medical_records",
        "news networks": "national_broadcast_controls",
        "broadcast console": "national_broadcast_controls",
        "panel": "national_broadcast_controls",
        "networks": "national_broadcast_controls",
        "valves": "relief_valves",
        "valve": "relief_valves",
        "valve wheels": "relief_valves",
        "Rebecca's door": "executive_office_door",
        "executive office door": "executive_office_door",
        "wall box": "corridor_diagnostics_box",
        "console": "corridor_diagnostics_box",
        "diagnostic box": "corridor_diagnostics_box",
        "screen": "executive_screen",
        "channel": "executive_screen",
        "remote channel": "executive_screen",
        "site list": "marked_site_list",
        "list": "marked_site_list",
    },
    "3C": {
        "water": "floodwater",
        "flood": "floodwater",
        "prisoners": "captives",
        "prisoner": "captives",
        "captives": "captives",
        "captive": "captives",
        "case": "evidence_case",
        "sealed case": "evidence_case",
        "steel case": "evidence_case",
        "speakers": "emergency_speakers",
        "barrier": "watertight_barrier",
        "networks": "national_broadcast_controls",
        "news networks": "national_broadcast_controls",
        "broadcast console": "national_broadcast_controls",
        "panel": "national_broadcast_controls",
        "mast": "broadcast_mast",
        "authorization": "override_codes",
        "gate authorization": "override_codes",
        "emergency gate authorization": "override_codes",
    },
}

EXPECTED_CHARACTER_ALIASES_BY_SCENE = {
    "2A": {
        "pump tech": "pump_tech",
        "tech": "pump_tech",
        "county tech": "pump_tech",
    },
}


class _Response:
    def __init__(self, body: object) -> None:
        self.body = json.dumps(body).encode()

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self) -> bytes:
        return self.body


def _scene_state(scene_id: str) -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    scene = next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == scene_id)
    state.current_scene_id = scene_id
    state.phase = scene.metadata.freytag_phase
    state._assert_scene_entry_fact(scene_id)
    apply_scene_placements(PACKAGE, state.facts, scene_id)
    return state


def _engine(
    monkeypatch: pytest.MonkeyPatch,
    state: RuntimeState,
    *,
    text: str = "The scene continues.",
    selected: tuple[str, ...] = (),
    grounding: tuple[str, ...] = (),
) -> RuntimeEngine:
    monkeypatch.setenv("FREYTAG_SEMANTIC_REVEAL", "0")
    payload = {
        "narration": json.dumps(
            {
                "segments": [
                    {
                        "kind": "narration",
                        "text": text,
                        **({"grounding_ids": list(grounding)} if grounding else {}),
                    }
                ],
                "selected_knowledge_ids": list(selected),
            }
        )
    }
    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen",
        lambda _request, **_kwargs: _Response(payload),
    )
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    return RuntimeEngine(state, provider)


def _declared_location_ids(scene: object) -> set[str]:
    metadata = scene.metadata  # type: ignore[union-attr]
    parents = {
        placement.parent
        for placement in (*metadata.item_placements.values(), *metadata.character_placements.values())
        if hasattr(placement, "parent")
    }
    return {entity_id for entity_id in (metadata.location_id, *parents) if entity_id in LOCATIONS}


def _place_forms(scene: object) -> tuple[str, ...]:
    return tuple(
        form
        for location_id in _declared_location_ids(scene)
        for form in (LOCATIONS[location_id].name, *LOCATIONS[location_id].aliases)
    )


def _scoped_aliases(scene: object) -> dict[str, str]:
    metadata = scene.metadata  # type: ignore[union-attr]
    in_scene = set(metadata.item_ids) | set(metadata.character_placements)
    return {
        alias: entity.id
        for entity in (*PACKAGE.world.groups, *PACKAGE.world.items)
        if entity.id in in_scene
        for alias in entity.scoped_aliases
    }


def _character_aliases(scene: object) -> dict[str, str]:
    metadata = scene.metadata  # type: ignore[union-attr]
    return {
        alias: character.id
        for character in PACKAGE.world.npcs
        if character.id == "pump_tech" and character.id in metadata.character_placements
        for alias in character.aliases
    }


def test_late_scene_place_and_scoped_alias_declarations_are_characterized() -> None:
    for scene in PACKAGE.scenes:
        scene_id = scene.metadata.scene_id
        assert set(_place_forms(scene)) == set(EXPECTED_PLACE_FORMS_BY_SCENE[scene_id])
        expected = EXPECTED_SCOPED_ALIASES_BY_SCENE[scene_id]
        if scene_id == "1B":
            expected = {
                **expected,
                "bike": "park_bicycle",
                "fence": "park_fence",
                "speaker": "park_loudspeaker",
                "barrier": "checkpoint_barrier",
            }
        if scene_id in GUARD_SCENES:
            expected = {**expected, **{alias: "corridor_guards" for alias in GUARD_ALIASES}}
        assert _scoped_aliases(scene) == expected


def test_2a_pump_tech_character_aliases_are_characterized() -> None:
    scene = next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == "2A")

    assert _character_aliases(scene) == EXPECTED_CHARACTER_ALIASES_BY_SCENE["2A"]


@pytest.mark.parametrize("scene_id", tuple(EXPECTED_PLACE_FORMS_BY_SCENE))
def test_declared_place_forms_are_nameable_in_their_scene(scene_id: str) -> None:
    state = _scene_state(scene_id)
    validator = NarrationSafetyValidator()
    guarded_before_access = {
        "infrastructure corridors",
        "restricted infrastructure corridors",
        "infrastructure corridor",
        sw("$secret_system archive"),
        "maintenance route",
        "maintenance routes",
        "maintenance tunnel",
        "maintenance tunnels",
    }
    for form in EXPECTED_PLACE_FORMS_BY_SCENE[scene_id]:
        if form in guarded_before_access:
            continue
        validator.validate(
            state,
            state,
            ResolvedTurnProposal(segments=(NarrationSegment(kind="narration", text=f"{form} is quiet."),)),
            KnowledgeProjector(),
            "Look around.",
        )


def test_3c_captives_are_out_of_scope_where_the_story_places_them() -> None:
    sw(
        """The captives wait in maintenance_network (under the command levels), not in the 3C scene or with $player.first."""  # noqa: E501
    )

    result = resolve_references(_scene_state("3C"), "Inspect the captives.")
    assert result.question is None
    assert result.resolutions == ()


@pytest.mark.parametrize(
    ("scene_id", "text"),
    [
        ("2B", "A terminal hums beside the archive."),
        ("3A", "The gate opens beyond the corridor."),
    ],
)
def test_ordinary_scene_words_are_not_rejected_as_place_leaks(
    monkeypatch: pytest.MonkeyPatch, scene_id: str, text: str
) -> None:
    result = _engine(monkeypatch, _scene_state(scene_id), text=text).turn("Look around.")
    assert result.segments[0].text == text


def test_future_facility_place_is_nameable_in_2C_by_design(monkeypatch: pytest.MonkeyPatch) -> None:
    """The whole regional-facility subtree is nameable, so 'broadcast chamber' is accepted before 3C."""

    text = "The broadcast chamber is quiet."
    result = _engine(monkeypatch, _scene_state("2C"), text=text).turn("Look around.")
    assert result.segments[0].text == text


@pytest.mark.parametrize("scene_id", ("2A", "3B"))
def test_corridor_place_names_remain_guarded_before_access(scene_id: str) -> None:
    """Declared corridor vocabulary does not grant unearned access by itself."""

    state = _scene_state(scene_id)

    with pytest.raises(ProposalValidationError):
        NarrationSafetyValidator().validate(
            state,
            state,
            ResolvedTurnProposal(
                segments=(NarrationSegment(kind="narration", text="The infrastructure corridors are quiet."),)
            ),
            KnowledgeProjector(),
            "Look around.",
        )
    if scene_id == "2A":
        NarrationSafetyValidator().validate(
            state,
            state,
            ResolvedTurnProposal(
                segments=(NarrationSegment(kind="narration", text="The infrastructure corridor is quiet."),)
            ),
            KnowledgeProjector(),
            "Look around.",
        )
    else:
        with pytest.raises(ProposalValidationError):
            NarrationSafetyValidator().validate(
                state,
                state,
                ResolvedTurnProposal(
                    segments=(NarrationSegment(kind="narration", text="The infrastructure corridor is quiet."),)
                ),
                KnowledgeProjector(),
                "Look around.",
            )


def test_3a_transfer_slip_reveal_keeps_records_out_of_the_scene(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    state = _scene_state("3A")
    state.facts.assert_fact(Fact(predicate="friend_reached", subject="story", value="true"))
    state.active_event_ids.add("SL-3A-B")
    assert world_for(PACKAGE, state.facts).parent("detention_medical_records") is None

    result = _engine(
        monkeypatch,
        state,
        text="The transfer slip on the treatment-wing door points to the executive office.",
        selected=("k_sl_3a_b_r2",),
        grounding=("k_sl_3a_b_r2",),
    ).turn("Read the transfer slip.")

    assert result.selected_knowledge_ids == ("k_sl_3a_b_r2",)
    world = world_for(PACKAGE, state.facts)
    assert world.parent("detention_medical_records") is None
    assert world.parent("treatment_wing_door") == "detention_level"
    assert (world.parent("records_transfer_slip"), world.relation("records_transfer_slip")) == (
        "detention_level",
        "in",
    )


@pytest.mark.parametrize("scene_id", ("2B", "2C"))
def test_case_bare_head_resolves_to_the_evidence_case(
    scene_id: str,
) -> None:
    result = resolve_references(_scene_state(scene_id), "Read the case.")
    assert result.resolutions == (("case", "evidence_case"),)


def test_2b_case_aliases_resolve_to_the_same_audit_item() -> None:
    state = _scene_state("2B")
    specific = resolve_references(state, "Read the sealed case.")
    short = resolve_references(state, "Read the case.")

    assert specific.question is None
    assert specific.resolutions == (("case", "evidence_case"),)
    assert short.question is None
    assert short.resolutions == (("case", "evidence_case"),)


EXPECTED_HANDOFF_PLACEMENTS = {
    "2B": {
        "audit_desk": ("secret_system_archive", "on"),
        "evidence_case": ("audit_desk", "on"),
        "binder_cart": ("secret_system_archive", "on"),
        "sweep_reader": ("secret_system_archive", "on"),
        "audit_photo": ("audit_desk", "on"),
        "case_plate": ("evidence_case", "on"),
        "audit_radio": ("audit_desk", "on"),
    },
    "2C": {
        "evidence_case": ("player", "carried_by"),
        "decoy_case": ("theorist", "in"),
    },
    "3A": {
        "evidence_case": ("player", "carried_by"),
        "override_codes": ("senior_official", "carried_by"),
        "secret_channel": ("detention_level", "in"),
        "gate_status_panel": ("detention_level", "in"),
        "emergency_surface_gates": ("facility_escape", "in"),
        "captives": ("detention_level", "in"),
        "senior_official": ("detention_level", "in"),
        "records_transfer_slip": ("detention_level", "in"),
        "treatment_wing_door": ("detention_level", "in"),
        "treatment_wing_reader": ("detention_level", "in"),
        "friend": ("detention_level", "in"),
        "theorist": ("detention_level", "in"),
    },
    "3B": {
        "evidence_case": ("player", "carried_by"),
        "executive_desk": ("executive_office", "in"),
        "relief_valves": ("security_corridors", "in"),
        "corridor_diagnostics_box": ("security_corridors", "in"),
        "executive_office_door": ("security_corridors", "in"),
        "executive_screen": ("executive_office", "in"),
        "marked_site_list": ("executive_desk", "in"),
        "emergency_surface_gates": ("facility_escape", "in"),
        "theorist": ("security_corridors", "in"),
        "friend": ("security_corridors", "in"),
        "detention_medical_records": ("executive_office", "in"),
    },
    "3C": {
        "water": "floodwater",
        "flood": "floodwater",
        "evidence_case": ("player", "carried_by"),
        "broadcast_mast": ("broadcast_chamber", "in"),
        "drainage_pump_controls": ("maintenance_network", "in"),
        "emergency_surface_gates": ("facility_escape", "in"),
        "captives": ("maintenance_network", "in"),
        "theorist": ("broadcast_relay", "in"),
        "friend": ("broadcast_chamber", "in"),
        "player": ("broadcast_chamber", "in"),
    },
}


# Filler never earns an outcome. Act 2 incidents end it through their neutral recovery bridge, which is an
# earned (non-timeout) exit; the later scenes still time out.
EXPECTED_FILLER_TRANSITION_CAUSES = {"2B": "earned", "2C": "earned", "3A": "earned", "3B": "forced", "3C": "forced"}


@pytest.mark.nightly
def test_nonmatching_filler_preserves_authored_custody_across_2a_to_3c(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from storygame import personas

    select_thorough = personas._select_thorough

    def select_without_bench_discovery(package, state, candidates):
        return select_thorough(
            package,
            state,
            tuple(candidate for candidate in candidates if candidate.id != "k_sl_1b_d_r1"),
        )

    monkeypatch.setattr(personas, "_select_thorough", select_without_bench_discovery)
    state = RuntimeState.bootstrap(PACKAGE)
    advance_state_to_scene(PACKAGE, state, "2A")
    engine = _engine(monkeypatch, state)

    for target_scene, expected in EXPECTED_HANDOFF_PLACEMENTS.items():
        source_scene = state.current_scene_id
        while state.current_scene_id == source_scene:
            engine.turn("Look around.")
        assert state.current_scene_id == target_scene
        assert engine.last_attempt is not None
        assert engine.last_attempt.transition_cause == EXPECTED_FILLER_TRANSITION_CAUSES[target_scene]
        world = world_for(PACKAGE, state.facts)
        assert {entity_id: (world.parent(entity_id), world.relation(entity_id)) for entity_id in expected} == expected

    world = world_for(PACKAGE, state.facts)
    for entity_id in ("route_clue", "coded_clue", "friend_photograph"):
        assert world.parent(entity_id) != "player"
        assert world.relation(entity_id) != "carried_by"
        # Retirement may remove them entirely.
        if world.parent(entity_id) is not None:
            assert world.is_hidden(entity_id)
