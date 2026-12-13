from __future__ import annotations

import re
from dataclasses import FrozenInstanceError
from functools import partial
from pathlib import Path

import pytest

from storygame.story_package.loader import StoryPackageError, load_legacy_story_package, load_story_package
from storygame.story_package.models import SceneMetadata
from storygame.story_package.scene_fields import (
    PER_CHARACTER_FIELDS,
    field_names,
    to_document_value,
    to_metadata_value,
)
from storygame.story_source import convert, l1_scene
from storygame.story_source.convert_scene import convert_scenes
from storygame.story_source.diagnostics import SourceError
from tests.story_source.helpers import compiled_story_copy, copy_fixture, patch_source, require_story_source


def _collect_issue(issues: list[tuple[str, str, str, str]], name: str, address: str, field: str, message: str) -> None:
    issues.append((name, address, field, message))


def test_the_registry_has_exactly_the_two_per_character_fields_with_their_exact_messages() -> None:
    assert field_names() == ("wants", "pressure_moments")
    assert [(spec.name, spec.value_kind, spec.extra_keys) for spec in PER_CHARACTER_FIELDS] == [
        ("wants", "text", ()),
        ("pressure_moments", "lines", ("clock",)),
    ]
    assert [
        (
            spec.source_messages.key_not_string,
            spec.source_messages.value_wrong_type,
            spec.source_messages.empty_value,
            spec.source_messages.multiline_value,
            spec.source_messages.line_wrong_type,
        )
        for spec in PER_CHARACTER_FIELDS
    ] == [
        (
            "want character IDs must be strings",
            "want text must be a string",
            "want text must not be empty or whitespace-only",
            "want text must be a single line",
            "",
        ),
        (
            "pressure moment keys must be strings",
            "pressure moment values must be lists",
            "pressure moment lines must not be empty",
            "",
            "pressure moment lines must be strings",
        ),
    ]
    assert [spec.loader_noun for spec in PER_CHARACTER_FIELDS] == ["wants", "pressure_moments"]
    assert [spec.protagonist_message for spec in PER_CHARACTER_FIELDS] == [
        "protagonist cannot have a wants entry",
        "protagonist cannot have pressure_moments",
    ]
    with pytest.raises(FrozenInstanceError):
        PER_CHARACTER_FIELDS[0].name = "changed"
    with pytest.raises(FrozenInstanceError):
        PER_CHARACTER_FIELDS[0].source_messages.key_not_string = "changed"


def test_every_registered_field_is_a_scene_metadata_field_a_scene_key_and_a_root_rule(tmp_path) -> None:
    assert all(spec.name in SceneMetadata.model_fields for spec in PER_CHARACTER_FIELDS)
    assert all(spec.name in convert._SCENE_KEYS for spec in PER_CHARACTER_FIELDS)
    for spec in PER_CHARACTER_FIELDS:
        root = copy_fixture("mini_ok", tmp_path / spec.name)
        patch_source(root, "scenes/1A.yaml", spec.name, {"character": [] if spec.value_kind == "lines" else "text"})
        diagnostics = require_story_source().check_source_tree(root)
        assert not any(
            diagnostic.name == "L1.unknown_key" and diagnostic.field == spec.name for diagnostic in diagnostics
        )


def test_the_shared_validator_reports_each_registered_fields_messages() -> None:
    for spec in PER_CHARACTER_FIELDS:
        issues: list[tuple[str, str, str, str]] = []

        issue = partial(_collect_issue, issues)

        l1_scene._per_character_field(
            spec, {1: [] if spec.value_kind == "lines" else "value"}, f"scene:1A.{spec.name}", issue
        )
        l1_scene._per_character_field(
            spec,
            {"character": 42 if spec.value_kind == "text" else "not a list"},
            f"scene:1A.{spec.name}",
            issue,
        )
        l1_scene._per_character_field(
            spec,
            {"character": "   " if spec.value_kind == "text" else [" "]},
            f"scene:1A.{spec.name}",
            issue,
        )
        if spec.value_kind == "lines":
            l1_scene._per_character_field(spec, {"character": [42]}, f"scene:1A.{spec.name}", issue)
        if spec.value_kind == "text":
            l1_scene._per_character_field(spec, {"character": "line\nbreak"}, f"scene:1A.{spec.name}", issue)

        messages = [item[3] for item in issues]
        expected = [spec.source_messages.key_not_string, spec.source_messages.value_wrong_type]
        expected.append(spec.source_messages.empty_value)
        if spec.source_messages.multiline_value:
            expected.append(spec.source_messages.multiline_value)
        if spec.source_messages.line_wrong_type:
            expected.append(spec.source_messages.line_wrong_type)
        assert messages == expected

        invalid_id_issues: list[tuple[str, str, str, str]] = []
        l1_scene._per_character_field(
            spec,
            {"not-a-character-id": [] if spec.value_kind == "lines" else "value"},
            "scene:1A.field",
            partial(_collect_issue, invalid_id_issues),
        )
        assert invalid_id_issues[0][0:3] == ("L1.id_pattern", "scene:1A.field", spec.name)

        extra_key_issues: list[tuple[str, str, str, str]] = []
        extra_value = ["A line."] if spec.value_kind == "lines" else "value"
        extra_key = "clock" if spec.extra_keys else "not-a-character-id"
        l1_scene._per_character_field(
            spec, {extra_key: extra_value}, "scene:1A.field", partial(_collect_issue, extra_key_issues)
        )
        if spec.extra_keys:
            assert extra_key_issues == []
        else:
            assert extra_key_issues[0][0:3] == ("L1.id_pattern", "scene:1A.field", spec.name)


def test_conversion_round_trips_every_registered_field() -> None:
    for spec in PER_CHARACTER_FIELDS:
        raw = {"character": ["first line", "second line"]} if spec.value_kind == "lines" else {"character": "text"}
        metadata = to_metadata_value(spec, raw)
        document = to_document_value(spec, metadata)
        assert document == raw
        if spec.value_kind == "lines":
            assert metadata == {"character": ("first line", "second line")}

    package = load_legacy_story_package(Path("tests/fixtures/parity/continuity-initiative/legacy"))
    result = convert_scenes(package)
    for scene in package.scenes:
        document = result.scene_docs[scene.metadata.scene_id]
        for spec in PER_CHARACTER_FIELDS:
            value = getattr(scene.metadata, spec.name)
            if value:
                assert document[spec.name] == to_document_value(spec, value)
            else:
                assert spec.name not in document


def test_a_bare_carriage_return_makes_a_want_multi_line() -> None:
    issues: list[tuple[str, str, str, str]] = []
    issue = partial(_collect_issue, issues)

    l1_scene._per_character_field(PER_CHARACTER_FIELDS[0], {"character": "first\rsecond"}, "scene:1A.wants", issue)
    assert issues == [
        ("L1.value", "scene:1A.wants", "wants", "want text must be a single line"),
    ]

    issues.clear()
    l1_scene._per_character_field(PER_CHARACTER_FIELDS[0], {"character": "first second"}, "scene:1A.wants", issue)
    assert issues == []


def test_empty_per_character_fields_are_left_out_of_the_scene_document() -> None:
    package = load_legacy_story_package(Path("tests/fixtures/parity/continuity-initiative/legacy"))
    scene = package.scenes[0]

    def package_with_fields(wants: dict[str, str], pressure_moments: dict[str, tuple[str, ...]]) -> object:
        metadata = scene.metadata.model_copy(update={"wants": wants, "pressure_moments": pressure_moments})
        return package.model_copy(update={"scenes": (scene.model_copy(update={"metadata": metadata}),)})

    empty_document = convert_scenes(package_with_fields({}, {})).scene_docs[scene.metadata.scene_id]
    assert "wants" not in empty_document
    assert "pressure_moments" not in empty_document

    wants = {"character": "text"}
    wants_document = convert_scenes(package_with_fields(wants, {})).scene_docs[scene.metadata.scene_id]
    assert wants_document["wants"] == wants
    assert "pressure_moments" not in wants_document


def test_unused_source_messages_are_empty_strings() -> None:
    assert PER_CHARACTER_FIELDS[0].source_messages.line_wrong_type == ""
    assert PER_CHARACTER_FIELDS[1].source_messages.multiline_value == ""


@pytest.mark.parametrize("field_name", field_names())
def test_the_loader_rejects_a_non_participant_a_non_npc_and_the_protagonist_for_each_registered_field(
    tmp_path, field_name: str
) -> None:
    spec = next(spec for spec in PER_CHARACTER_FIELDS if spec.name == field_name)
    values = {"character": []} if spec.value_kind == "lines" else {"character": "text"}
    for label, field_value, expected in (
        (
            "non-participant",
            {"shift_supervisor": values["character"] if spec.value_kind == "text" else []},
            f"scene 1B {spec.loader_noun} must name participants: ['shift_supervisor']",
        ),
        (
            "non-npc",
            {"friend_home": values["character"] if spec.value_kind == "text" else []},
            f"scene 1B {spec.loader_noun} must name NPCs: ['friend_home']",
        ),
        (
            "protagonist",
            {"player": values["character"] if spec.value_kind == "text" else []},
            f"scene 1B {spec.protagonist_message}",
        ),
    ):
        root = compiled_story_copy(tmp_path / f"{field_name}-{label}")
        if label == "non-npc":
            patch_source(root, "source/scenes/1B.yaml", "participants", ["player", "theorist", "friend", "friend_home"])
        patch_source(root, "source/scenes/1B.yaml", field_name, field_value)
        with pytest.raises((StoryPackageError, SourceError), match=re.escape(expected)):
            load_story_package(root)

    if field_name == "pressure_moments":
        root = compiled_story_copy(tmp_path / f"{field_name}-clock")
        patch_source(root, "source/scenes/1B.yaml", field_name, {"clock": ["A line."]})
        load_story_package(root)
    else:
        root = compiled_story_copy(tmp_path / f"{field_name}-clock")
        patch_source(root, "source/scenes/1B.yaml", field_name, {"clock": "A line."})
        with pytest.raises(SourceError, match="wants"):
            load_story_package(root)
