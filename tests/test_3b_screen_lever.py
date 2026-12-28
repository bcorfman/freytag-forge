"""The chiming executive screen in 3B is a real lever over $executive.first before \
the bargain, and $antagonist.first's voice after it.\
"""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.fast_yaml import load as load_yaml
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.story_package.loader import load_story_package
from tests.scene_harness import authored_handoff, scene_engine
from tests.story_words import sw
from tests.test_draft_turn import reply

STORY = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(STORY)


def _source_scene(scene_id: str) -> dict:
    path = STORY / "source" / "scenes" / f"{scene_id}.yaml"
    return load_yaml(path.read_text(encoding="utf-8"), f"scenes/{scene_id}.yaml")


def _beat(scene: dict, beat_id: str) -> dict:
    return next(beat for beat in scene["beats"] if beat["id"] == beat_id)


OFFICE = ("human_security_control", "executive_office_reached")
AFTER_FALLBACK = (*OFFICE, "detention_locations_secured", "bargain_fallback_given_3b")


def _fact(state, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


def _variant(storylet_id: str, variant: str) -> dict:
    return next(r for r in _source_scene("3B")["reveals"] if r["storylet_id"] == storylet_id)["variants"][variant]


def test_the_chime_cue_names_antagonists_channel_and_executives_fear() -> None:
    says = _beat(_source_scene("3B"), "office_auto_3b")["say"]
    assert all("channel marked $antagonist.first" in item["text"] for item in says)


def test_screen_lever_commits_the_bargain_without_antagonist() -> None:
    variant = _variant("SL-3B-B", "r3")
    assert variant["commits"] == {
        "detention_locations_offer_known": True,
        "detention_locations_secured": True,
        "case_recovered": True,
    }
    assert variant["when"]["bargain_fallback_given_3b"] is False
    assert "antagonist_abandoned_executive" not in variant["commits"]
    assert "evidence_gap_marked_site_list" not in variant["commits"]


@pytest.mark.parametrize(
    "command",
    [
        "Answer the executive screen.",
        "Activate the executive screen.",
        sw("Select $antagonist.first's channel."),
        "Look at the executive screen.",
    ],
)
def test_screen_commands_before_the_bargain_route_to_the_lever(command: str) -> None:
    state, engine = scene_engine(PACKAGE, "3B", true_facts=OFFICE, turn_index=1)
    handoff = authored_handoff(engine, state, command)
    assert handoff is not None
    assert handoff.candidate.id == "k_sl_3b_b_r3"


@pytest.mark.parametrize(
    "command",
    [
        "Activate the executive screen.",
        sw("Select $antagonist.first's channel."),
        sw("Inspect $antagonist.first's feed."),
        "Switch on the executive screen.",
    ],
)
def test_screen_commands_after_the_bargain_route_to_antagonist(command: str) -> None:
    state, engine = scene_engine(PACKAGE, "3B", true_facts=AFTER_FALLBACK, turn_index=1)
    handoff = authored_handoff(engine, state, command)
    assert handoff is not None
    assert handoff.candidate.id.startswith("k_sl_3b_d_")


def test_the_lever_is_delivered_by_the_live_draft_path() -> None:
    state, _engine = scene_engine(PACKAGE, "3B", true_facts=OFFICE, turn_index=1)
    model_reply = reply(sw("$player.first turns to the screen."), attempt={"about": [], "relocates": []})
    result = run_draft_line(
        state,
        "Answer the executive screen.",
        FakeModel([{"kind": "draft", "piece": 1, "reply": model_reply}] * 3),
        earlier=[],
        line_index=1,
    )
    assert "That did not work" not in result.published
    assert "Don't let him in" in result.published
    assert _fact(state, "detention_locations_secured")
    assert not _fact(state, "antagonist_abandoned_executive")


def test_answering_after_the_lever_brings_antagonist_on() -> None:
    state, _engine = scene_engine(PACKAGE, "3B", true_facts=AFTER_FALLBACK, turn_index=1)
    model_reply = reply(sw("$player.first answers the screen."), attempt={"about": [], "relocates": []})
    result = run_draft_line(
        state,
        "Activate the executive screen.",
        FakeModel([{"kind": "draft", "piece": 1, "reply": model_reply}] * 3),
        earlier=[],
        line_index=1,
    )
    assert "That did not work" not in result.published
    assert _fact(state, "antagonist_abandoned_executive")
