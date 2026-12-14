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


def test_pressure_is_not_sent_with_its_person_or_want():
    assert cue_lines({"kind": "pressure", "entity_id": "theorist"}) == []
    assert cue_lines({"kind": "pressure", "entity_id": None}) == []


def test_authored_wants_are_safe():
    package = load_story_package(STORY)
    for scene in package.scenes:
        for character_id, want in scene.metadata.wants.items():
            _assert_authored_want_safe(want, package, scene.metadata.scene_id, character_id)

    _assert_authored_want_safe("Keep searching the room.", package, "1A", "theorist")
    with pytest.raises(AssertionError):
        _assert_authored_want_safe(sw("$friend.full knows the secret."), package, "1A", "theorist")


def test_scene_pressure_moments_load_for_2b_2c_and_1a(tmp_path):
    package = load_story_package(STORY)
    expected = {
        "2B": {
            "shift_supervisor": [
                (
                    "Two aisles over, the shift supervisor reads a badge number aloud and waits. Nobody answers. "
                    "He marks his clipboard and turns into the next row, toward them."
                ),
                (
                    "The shift supervisor stops at the end of the aisle and counts the terminals in use under his "
                    "breath. He frowns at the number and starts over."
                ),
            ],
            "theorist": [
                sw(
                    "$theorist hooks a chair out of the aisle with his foot so nothing will scrape if they have to "
                    'move. "Two minutes," he whispers. "Then we go, with it or without it."'
                ),
                sw(
                    "$theorist checks the end of the aisle, then the screen, then the aisle again. "
                    '"Whatever you are doing," he whispers, "do it in the next minute."'
                ),
                sw(
                    "$theorist has stopped whispering. He stands with his back to the shelving and his eyes on the "
                    "gap where the aisle turns, counting the supervisor's steps."
                ),
            ],
            "clock": ["Somewhere behind the terminals a door bangs shut. The audit has reached the next row."],
        },
        "2C": {
            "executive": [
                sw(
                    '$executive glances at the guard at the far end and lowers her voice. "I can keep them looking '
                    'at me for one more minute. After that, you are on your own."'
                )
            ],
            "theorist": [
                sw("$theorist steps between $player and the nearer guard, close enough to hide her hands from him.")
            ],
            "clock": [
                (
                    "A guard's radio crackles at the far end of the corridor. He listens, then starts walking toward "
                    "them."
                )
            ],
        },
        "1A": {
            "clock": [
                "A siren swells on the next street, then cuts off short, much closer than it should be.",
                "Tires slow outside the house. A car door shuts, and then another.",
            ]
        },
    }
    for scene_id, moments in expected.items():
        scene = next(scene for scene in package.scenes if scene.metadata.scene_id == scene_id)
        assert scene.metadata.pressure_moments == {key: tuple(value) for key, value in moments.items()}

    root = compiled_story_copy(tmp_path)
    patch_source(root, "source/scenes/1B.yaml", "pressure_moments", {"unknown": ["A line."]})
    with pytest.raises((StoryPackageError, SourceError), match="pressure_moments"):
        load_story_package(root)
    root = compiled_story_copy(tmp_path / "empty")
    patch_source(root, "source/scenes/1B.yaml", "pressure_moments", {"theorist": [" "]})
    with pytest.raises((StoryPackageError, SourceError), match="pressure_moments"):
        load_story_package(root)
