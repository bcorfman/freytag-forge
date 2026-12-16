import json
import shutil
from pathlib import Path

import pytest

from storygame.runtime.draft_travel import reachable_places
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import apply_scene_placements, world_for
from storygame.story_cli import main
from storygame.story_cmds.cmd_set import _AddressError, _find_record
from storygame.story_package.loader import load_story_package
from storygame.story_source.yamlio import dumps_document, load_document

PACKAGE_ROOT = Path("data/stories/continuity-initiative")
EXIT_IDS = ("facility_escape", "facility_perimeter", "freight_terminal")
SOURCE_ROOT = PACKAGE_ROOT / "source"


def _state(scene_id: str) -> RuntimeState:
    state = RuntimeState.bootstrap(load_story_package(PACKAGE_ROOT))
    state.current_scene_id = scene_id
    apply_scene_placements(state.package, state.facts, scene_id)
    return state


def _all_below(state: RuntimeState) -> set[str]:
    world = world_for(state.package, state.facts)
    return {area_id for exit_id in EXIT_IDS for area_id in world.areas_within(exit_id)}


def _open_route(state: RuntimeState) -> None:
    state.facts.assert_fact(Fact(predicate="evacuation_route_open", subject="story", value="true"))


def _copy_source(tmp_path: Path) -> Path:
    root = tmp_path / "source"
    shutil.copytree(SOURCE_ROOT, root)
    return root


def test_3b_and_3c_exits_are_shut_until_the_route_opens() -> None:
    for scene_id in ("3B", "3C"):
        state = _state(scene_id)
        reachable, shut = reachable_places(state)
        current_area = world_for(state.package, state.facts).area("player")
        locked = _all_below(state) - {current_area}

        assert not locked & reachable
        assert locked <= shut
        assert "regional_facility" in reachable


def test_the_exits_open_when_the_route_fact_holds() -> None:
    for scene_id in ("3B", "3C"):
        state = _state(scene_id)
        _open_route(state)

        reachable, _ = reachable_places(state)

        assert _all_below(state) <= reachable


def test_1c_and_2a_move_within_their_ground() -> None:
    for scene_id, expected_area in (("1C", "loading_docks"), ("2A", "facility_perimeter")):
        state = _state(scene_id)
        reachable, _ = reachable_places(state)

        assert expected_area in reachable


def test_connection_cli_validates_and_writes_routes(tmp_path: Path, monkeypatch, capsys) -> None:
    root = _copy_source(tmp_path)
    monkeypatch.chdir(root)
    arrival = "$player reaches café."

    assert (
        main(
            [
                "new",
                "connection",
                "test_route",
                "--from",
                "regional_facility",
                "--to",
                "facility_escape",
                "--arrival",
                arrival,
            ]
        )
        == 0
    )
    capsys.readouterr()
    connections = load_document(root / "catalog.yaml")["connections"]
    assert connections["test_route"] == {
        "from": "regional_facility",
        "to": "facility_escape",
        "arrival": arrival,
    }

    assert (
        main(
            [
                "new",
                "connection",
                "gated_route",
                "--from",
                "regional_facility",
                "--to",
                "facility_escape",
                "--arrival",
                arrival,
                "--access-fact",
                "evacuation_route_open",
            ]
        )
        == 0
    )
    connections = load_document(root / "catalog.yaml")["connections"]
    assert connections["gated_route"]["access_fact"] == "evacuation_route_open"
    assert capsys.readouterr().out.startswith("--- catalog.yaml")

    assert (
        main(
            [
                "--json",
                "new",
                "connection",
                "json_route",
                "--from",
                "regional_facility",
                "--to",
                "facility_escape",
                "--arrival",
                arrival,
            ]
        )
        == 0
    )
    output = capsys.readouterr().out
    assert json.loads(output)["changed"] == ["catalog.yaml"]
    assert "café" in output

    before = (root / "catalog.yaml").read_bytes()
    assert (
        main(
            [
                "new",
                "connection",
                "test_route",
                "--from",
                "regional_facility",
                "--to",
                "facility_escape",
                "--arrival",
                arrival,
            ]
        )
        == 1
    )
    assert "id already used: test_route" in capsys.readouterr().err
    assert (root / "catalog.yaml").read_bytes() == before


@pytest.mark.parametrize(
    ("missing", "expected"),
    [("id", "connection_id"), ("from", "--from"), ("to", "--to"), ("arrival", "--arrival")],
)
def test_connection_cli_requires_each_route_argument(
    tmp_path: Path, monkeypatch, capsys, missing: str, expected: str
) -> None:
    root = _copy_source(tmp_path)
    monkeypatch.chdir(root)
    arguments = ["new", "connection"] if missing == "id" else ["new", "connection", "test_route"]
    if missing != "from":
        arguments.extend(["--from", "regional_facility"])
    if missing != "to":
        arguments.extend(["--to", "facility_escape"])
    if missing != "arrival":
        arguments.extend(["--arrival", "$player reaches safety."])

    assert main(arguments) == 2
    assert f"the following arguments are required: {expected}" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("from_place", "to_place"),
    [("unknown_from", "facility_escape"), ("regional_facility", "unknown_to")],
)
def test_connection_cli_rejects_unknown_endpoints(
    tmp_path: Path, monkeypatch, capsys, from_place: str, to_place: str
) -> None:
    root = _copy_source(tmp_path)
    monkeypatch.chdir(root)
    before = (root / "catalog.yaml").read_bytes()

    assert (
        main(
            [
                "new",
                "connection",
                "test_route",
                "--from",
                from_place,
                "--to",
                to_place,
                "--arrival",
                "$player reaches safety.",
            ]
        )
        == 2
    )
    assert capsys.readouterr().err.strip() == "connection endpoints must be known places"
    assert (root / "catalog.yaml").read_bytes() == before


def test_connection_cli_rejects_non_map_connections(tmp_path: Path, monkeypatch, capsys) -> None:
    root = _copy_source(tmp_path)
    catalog_path = root / "catalog.yaml"
    catalog = load_document(catalog_path)
    catalog["connections"] = []
    catalog_path.write_text(dumps_document(catalog), encoding="utf-8")
    monkeypatch.chdir(root)

    assert (
        main(
            [
                "new",
                "connection",
                "test_route",
                "--from",
                "regional_facility",
                "--to",
                "facility_escape",
                "--arrival",
                "$player reaches safety.",
            ]
        )
        == 1
    )
    assert capsys.readouterr().err.strip() == "connections is not a map"


def test_connection_cli_handles_invalid_id_and_compile_failure(tmp_path: Path, monkeypatch, capsys) -> None:
    root = _copy_source(tmp_path)
    monkeypatch.chdir(root)
    arguments = [
        "new",
        "connection",
        "not valid",
        "--from",
        "regional_facility",
        "--to",
        "facility_escape",
        "--arrival",
        "$player reaches safety.",
    ]
    assert main(arguments) == 2
    assert "invalid connection id" in capsys.readouterr().err

    before = (root / "catalog.yaml").read_bytes()
    arguments[2] = "bad_fact_route"
    arguments.extend(["--access-fact", "unknown_fact"])
    assert main(arguments) == 1
    assert (root / "catalog.yaml").read_bytes() == before


def test_connection_cli_rejects_non_map_places(tmp_path: Path, monkeypatch, capsys) -> None:
    root = _copy_source(tmp_path)
    catalog_path = root / "catalog.yaml"
    catalog = load_document(catalog_path)
    catalog["places"] = None
    catalog_path.write_text(dumps_document(catalog), encoding="utf-8")
    monkeypatch.chdir(root)

    assert (
        main(
            [
                "new",
                "connection",
                "test_route",
                "--from",
                "regional_facility",
                "--to",
                "facility_escape",
                "--arrival",
                "$player reaches safety.",
            ]
        )
        == 2
    )
    assert capsys.readouterr().err.strip() == "connection endpoints must be known places"


def test_set_connection_field_on_the_top_level_story_fixture(tmp_path: Path, monkeypatch) -> None:
    root = _copy_source(tmp_path)
    monkeypatch.chdir(root)
    assert main(["set", "connection:house_to_outside.arrival", "A revised arrival."]) == 0
    connections = load_document(root / "catalog.yaml")["connections"]
    assert connections["house_to_outside"]["arrival"] == "A revised arrival."


def test_connection_lookup_does_not_capture_other_set_addresses(tmp_path: Path, monkeypatch) -> None:
    root = _copy_source(tmp_path)
    monkeypatch.chdir(root)
    assert main(["set", "scene:1A.situation", "A revised situation."]) == 0


def test_connection_lookup_requires_a_mapping_and_known_id(tmp_path: Path, monkeypatch, capsys) -> None:
    root = _copy_source(tmp_path)
    catalog_path = root / "catalog.yaml"
    catalog = load_document(catalog_path)
    catalog["connections"] = ["house_to_outside"]
    catalog_path.write_text(dumps_document(catalog), encoding="utf-8")
    monkeypatch.chdir(root)

    assert main(["set", "connection:house_to_outside.arrival", "A revised arrival."]) == 2
    assert "unknown address" in capsys.readouterr().err

    catalog["connections"] = {"house_to_outside": {"arrival": "old"}}
    catalog_path.write_text(dumps_document(catalog), encoding="utf-8")
    assert main(["set", "connection:not_a_route.arrival", "A revised arrival."]) == 2
    assert "unknown address" in capsys.readouterr().err


def test_find_record_keeps_scene_and_connection_lookup_boundaries(tmp_path: Path) -> None:
    root = _copy_source(tmp_path)
    scene_path, _, _ = _find_record(root, "scene", "1A", "scene:1A")
    assert scene_path == root / "scenes/1A.yaml"

    with pytest.raises(_AddressError):
        _find_record(root, "connection", "not_a_route", "connection:not_a_route")
    with pytest.raises(_AddressError):
        _find_record(root, "unknown", "house_to_outside", "unknown:house_to_outside")

    catalog_path = root / "catalog.yaml"
    catalog = load_document(catalog_path)
    catalog["connections"] = ["house_to_outside"]
    catalog_path.write_text(dumps_document(catalog), encoding="utf-8")
    with pytest.raises(_AddressError):
        _find_record(root, "connection", "house_to_outside", "connection:house_to_outside")
