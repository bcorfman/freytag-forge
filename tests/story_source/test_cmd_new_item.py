from __future__ import annotations

from pathlib import Path

import pytest

from storygame.story_cli import _build_parser
from storygame.story_cmds import cmd_new
from storygame.story_source.yamlio import load_document
from tests.story_source.helpers import compiled_story_copy


def _parse(arguments: list[str]):
    return _build_parser().parse_args(["new", "item", *arguments])


def _source_bytes(root: Path) -> dict[Path, bytes]:
    source = root / "source"
    return {path.relative_to(source): path.read_bytes() for path in source.rglob("*") if path.is_file()}


def test_new_item_creates_the_record_and_placements(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = compiled_story_copy(tmp_path) / "source"
    args = _parse(
        [
            "new_item_probe",
            "--name",
            "New item probe",
            "--kind",
            "supporter",
            "--fixed",
            "--scoped-alias",
            "probe",
            "--scoped-alias",
            "the probe",
            "--scene",
            "1A=kitchen",
            "--scene",
            "3C=broadcast_chamber",
            "--text",
            "1A=on the kitchen table",
        ]
    )

    assert cmd_new.run(args, root) == 0
    assert "catalog.yaml" in capsys.readouterr().out

    catalog = load_document(root / "catalog.yaml")
    assert catalog["items"]["new_item_probe"] == {
        "name": "New item probe",
        "scoped_aliases": ["probe", "the probe"],
        "kind": "supporter",
        "fixed": True,
    }
    first_scene = load_document(root / "scenes" / "1A.yaml")
    assert first_scene["items"][-1] == "new_item_probe"
    assert first_scene["placements"]["new_item_probe"] == {
        "parent": "kitchen",
        "text": "on the kitchen table",
    }
    second_scene = load_document(root / "scenes" / "3C.yaml")
    assert second_scene["items"][-1] == "new_item_probe"
    assert second_scene["placements"]["new_item_probe"] == {"parent": "broadcast_chamber"}


@pytest.mark.parametrize(
    "arguments",
    [
        ["Bad-ID", "--name", "Probe", "--kind", "supporter", "--scene", "1A=kitchen"],
        ["key_evidence", "--name", "Probe", "--kind", "supporter", "--scene", "1A=kitchen"],
        ["new_probe", "--name", "Probe", "--kind", "supporter", "--scene", "bad"],
        ["new_probe", "--name", "Probe", "--kind", "supporter", "--scene", "9Z=kitchen"],
        ["new_probe", "--name", "Probe", "--kind", "supporter", "--scene", "1A=kitchen", "--scene", "1A=outside_house"],
        ["new_probe", "--name", "Probe", "--kind", "supporter", "--scene", "1A=kitchen", "--text", "3C=elsewhere"],
        ["new_probe", "--name", "Probe", "--kind", "supporter", "--scene", "1A=unknown_parent"],
        ["new_probe", "--name", "Probe", "--kind", "unknown_kind", "--scene", "1A=kitchen"],
    ],
)
def test_new_item_refusals_leave_files_unchanged(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], arguments: list[str]
) -> None:
    root = compiled_story_copy(tmp_path) / "source"
    before = _source_bytes(root)

    assert cmd_new.run(_parse(arguments), root) != 0
    assert _source_bytes(root) == before
    assert capsys.readouterr().err
