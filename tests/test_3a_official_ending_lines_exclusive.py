"""The two 3C ending lines about the senior official can never both play.

One says he stayed sealed in the treatment wing (official_left_behind). The other says he came up through the
surface gates (antagonist_framed_officials_known). Each path must rule the other out.
"""

from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.story_package.loader import load_story_package
from storygame.story_source.yamlio import load_document
from tests.scene_harness import scene_engine
from tests.test_draft_turn import reply

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
BEFORE = ("friend_reached", "official_believes")


def _has(state, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


IDLE = reply("Nothing happens.", attempt={"about": [], "relocates": []})


def _step(state, _engine=None) -> None:
    run_draft_line(
        state, "Wait.", FakeModel([{"kind": "draft", "piece": 1, "reply": IDLE}] * 3), earlier=[], line_index=1
    )


def test_when_the_lockdown_beat_fires_the_official_left_behind_path_is_exclusive() -> None:
    state, engine = scene_engine(PACKAGE, "3A", true_facts=BEFORE, turn_index=9)
    engine._activate_pacing()
    _step(state, engine)
    assert _has(state, "official_left_behind")
    assert not _has(state, "antagonist_framed_officials_known")


def test_when_the_official_is_framed_first_the_beat_does_not_leave_him_behind() -> None:
    facts = (
        "friend_reached",
        "official_believes",
        "official_freed_3a",
        "detention_lockdown_spreading",
        "blocks_sealed_late",
        "antagonist_framed_officials_known",
    )
    state, engine = scene_engine(PACKAGE, "3A", true_facts=facts, turn_index=9)
    _step(state, engine)
    assert not _has(state, "official_left_behind")
    assert _has(state, "antagonist_framed_officials_known")


def test_the_two_facts_are_only_set_by_their_own_path() -> None:
    root = Path("data/stories/continuity-initiative/source/scenes")
    beats = {}
    variants = {}
    for path in root.glob("*.yaml"):
        if path.name.endswith(".match.yaml"):
            continue
        document = load_document(path)
        for beat in document.get("beats", []):
            for fact in ("official_left_behind", "antagonist_framed_officials_known"):
                if fact in (beat.get("sets") or {}):
                    beats.setdefault(fact, set()).add(beat["id"])
        for reveal in document.get("reveals", []):
            for key, variant in reveal["variants"].items():
                for fact in ("official_left_behind", "antagonist_framed_officials_known"):
                    if fact in (variant.get("commits") or {}):
                        variants.setdefault(fact, set()).add(f"{reveal['storylet_id']}-{key}")
    assert beats == {"official_left_behind": {"lockdown_unwon_3a", "lockdown_won_3a"}}
    assert variants == {
        "official_left_behind": {"SL-3A-C-r2", "SL-3A-C-r3"},
        "antagonist_framed_officials_known": {"SL-3A-C-r1", "SL-3A-C-r4", "SL-3A-N-r1"},
    }
