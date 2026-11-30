"""Tests for round-trip YAML source formatting."""

from __future__ import annotations

from pathlib import Path

from storygame.story_source.yamlio import dumps_document, load_document

SOURCE_ROOT = Path(__file__).resolve().parents[2] / "data" / "stories" / "continuity-initiative" / "source"


def test_committed_story_source_round_trips_byte_identically() -> None:
    for path in sorted(SOURCE_ROOT.rglob("*.yaml")):
        source = path.read_text(encoding="utf-8")

        assert dumps_document(load_document(path)) == source
