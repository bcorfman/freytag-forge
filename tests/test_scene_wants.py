from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

from storygame.runtime.draft_cues import cue_lines
from storygame.story_package import StoryPackageError, load_story_package
from storygame.story_source.diagnostics import SourceError
from tests.story_source.helpers import compiled_story_copy, patch_source
from tests.story_words import sw

ROOT = Path(__file__).parents[1]
STORY = ROOT / "data" / "stories" / "continuity-initiative"


def _name_words(name: str) -> set[str]:
    ignored = {"officer", "dr", "official", "supervisor", "shift", "senior", "imprisoned"}
    words = {word.casefold() for word in re.findall(r"[A-Za-z]+", name)}
    return {word for word in words if len(word) > 2 and word not in ignored}


def _assert_authored_want_safe(want: str, package, scene_id: str, character_id: str) -> None:
    assert len(want) <= 160
    assert "\n" not in want and "\r" not in want
    knowledge = package.knowledge.knowledge
    for item in knowledge:
        deliveries = [item.delivery_text or "", *(variant.text for variant in item.delivery_variants)]
        assert all(delivery not in want for delivery in deliveries if delivery)
        for leak_term in item.leak_terms or ():
            assert not re.search(rf"\b{re.escape(leak_term)}\b", want, re.IGNORECASE)
    protagonist_id = package.protagonist_id
    npc_names = {word for npc in package.world.npcs if npc.id != protagonist_id for word in _name_words(npc.name)}
    assert not any(re.search(rf"\b{re.escape(word)}\b", want, re.IGNORECASE) for word in npc_names)


def test_wants_load_and_default(tmp_path):
    unauthored = load_story_package(ROOT / "tests" / "fixtures" / "stories" / "lighthouse-keeper")
    assert all(scene.metadata.wants == {} for scene in unauthored.scenes)

    root = compiled_story_copy(tmp_path)
    patch_source(root, "source/scenes/1B.yaml", "wants", {"theorist": "Find a safe way through the park."})
    loaded = load_story_package(root)
    scene = next(scene for scene in loaded.scenes if scene.metadata.scene_id == "1B")
    assert scene.metadata.wants == {"theorist": "Find a safe way through the park."}

    source = root / "source"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "storygame.story_cli",
            "set",
            "scene:1B.wants",
            sw("{theorist: 'Keep $player.first moving.'}"),
        ],
        cwd=source,
        env={
            "PATH": "/usr/bin:/bin",
            "PYTHONPATH": f"{ROOT}:{ROOT / 'packages' / 'worldkeeper' / 'src'}",
        },
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert sw("Keep $player.first moving.") in (source / "scenes" / "1B.yaml").read_text(encoding="utf-8")


def test_bad_wants_are_refused(tmp_path):
    cases = (
        ({"antagonist": "Watch the park."}, "wants"),
        ({"player": "Watch the park."}, "wants"),
        ({"los_angeles_park": "Watch the park."}, "wants"),
        ({"theorist": "   "}, "wants"),
        ({"theorist": "Watch\nthe park."}, "wants"),
    )
    for wants, message in cases:
        root = compiled_story_copy(tmp_path / str(len(list((tmp_path).iterdir()))))
        patch_source(root, "source/scenes/1B.yaml", "wants", wants)
        with pytest.raises((StoryPackageError, SourceError), match=message):
            load_story_package(root)


def test_want_is_sent_only_with_its_person():
    want = "Find a safe way through the park."
    assert cue_lines({"kind": "pressure", "entity_id": "theorist"}, name=sw("$theorist.first"), wants=want)[-1] == (
        sw("What $theorist.first wants: Find a safe way through the park.")
    )
    assert cue_lines({"kind": "pressure", "entity_id": "friend"}, name=sw("$friend.first"), wants=None) == [
        "Make one person or the clock act now.",
        sw("This time use $friend.first."),
    ]
    assert cue_lines({"kind": "pressure", "entity_id": None}, pressure="Follow the lead", wants=want) == [
        "Make one person or the clock act now.",
        "This time use the clock.",
        "What presses now: Follow the lead",
    ]


def test_authored_wants_are_safe():
    package = load_story_package(STORY)
    for scene in package.scenes:
        for character_id, want in scene.metadata.wants.items():
            _assert_authored_want_safe(want, package, scene.metadata.scene_id, character_id)

    _assert_authored_want_safe("Keep searching the room.", package, "1A", "theorist")
    with pytest.raises(AssertionError):
        _assert_authored_want_safe(sw("$friend.full knows the secret."), package, "1A", "theorist")
