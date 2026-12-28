"""Waiting costs something, and active play earns a better moment, across the forced finds.

One thread: when $player.first waits, someone else makes the move, and later scenes read it.
"""

from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.story_package.loader import load_story_package
from storygame.story_source.yamlio import load_document
from tests.scene_harness import scene_engine
from tests.story_words import sw
from tests.test_draft_turn import reply

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
SCENES = Path("data/stories/continuity-initiative/source/scenes")
IDLE = reply("Nothing happens.", attempt={"about": [], "relocates": []})


def _doc(scene: str) -> dict:
    return load_document(SCENES / f"{scene}.yaml")


def _beat(scene: str, beat_id: str) -> dict:
    return next(beat for beat in _doc(scene)["beats"] if beat["id"] == beat_id)


def _variant(scene: str, storylet: str, key: str) -> dict:
    return next(r for r in _doc(scene)["reveals"] if r["storylet_id"] == storylet)["variants"][key]


def _scene(scene_id: str):
    return next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == scene_id)


def _has(state, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


def _wait(state) -> str:
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": IDLE}] * 3)
    return run_draft_line(state, "Wait.", model, earlier=[], line_index=1).published


def _all_texts(variant: dict) -> list[str]:
    return [variant["text"], *(item["text"] for item in variant.get("text_when", []))]


# 1B idle: the stranger takes over and the patrol sees her


def test_the_takeover_marks_her_and_the_text_says_why() -> None:
    beat = _beat("1B", "stranger_takes_over_1b")
    assert beat["sets"]["player_marked_by_patrol"] is True
    assert all("a flashlight finds" in item["text"] for item in beat["say"])


def test_an_idle_player_is_marked_at_the_takeover() -> None:
    state, engine = scene_engine(PACKAGE, "1B", true_facts=(), turn_index=5)
    engine._activate_pacing()
    text = " ".join([_wait(state), _wait(state)])
    assert _has(state, "stranger_took_over_1b")
    assert _has(state, "player_marked_by_patrol")
    assert sw("a flashlight finds $player.first's face") in text


def test_the_idle_player_carries_both_costs_into_1c() -> None:
    state, engine = scene_engine(PACKAGE, "1B", true_facts=(), turn_index=5)
    engine._activate_pacing()
    text = " ".join([_wait(state), _wait(state), _wait(state)])
    assert "Stay behind the pallets." in text
    assert "checks every corner before she can" in text


def test_an_active_player_is_not_marked_by_the_takeover() -> None:
    state, _engine = scene_engine(PACKAGE, "1B", true_facts=("park_pursuit_resolved",), turn_index=6)
    _wait(state)
    assert not _has(state, "stranger_took_over_1b")
    assert not _has(state, "player_marked_by_patrol")


# 1C reads both costs


def _additions_for(fact: str) -> list[str]:
    return [variant.text for variant in _scene("1C").metadata.entry_variants if fact in variant.requires]


def test_1c_entry_reads_the_patrol_mark() -> None:
    texts = _additions_for("player_marked_by_patrol")
    assert len(texts) == 1
    assert "description" in texts[0]
    assert "stay behind the pallets" in texts[0].casefold()


def test_1c_entry_reads_the_takeover() -> None:
    texts = _additions_for("stranger_took_over_1b")
    assert len(texts) == 1
    assert "checks every corner" in texts[0]


def test_the_two_1c_lines_are_separate_so_each_cost_shows_alone() -> None:
    marked = [v for v in _scene("1C").metadata.entry_variants if "player_marked_by_patrol" in v.requires]
    assert all("stranger_took_over_1b" not in v.requires for v in marked)


# 1B gate code: show, don't tell; 2A reads the trust fact


def test_the_gate_code_line_shows_the_unease() -> None:
    text = _variant("1B", "SL-1B-C", "r2")["text"]
    assert "trusts him less" not in text
    assert "how fast his fingers know it" in text
    assert "without a glance at the keypad" in text


def test_2a_reader_remembers_the_gate_code_when_trust_was_lost() -> None:
    variant = _variant("2A", "SL-2A-E", "r1")
    alternates = [item for item in variant.get("text_when", []) if "theorist_retains_system_access" in item["when"]]
    assert len(alternates) == 1
    assert "the code he never looked down to enter" in alternates[0]["text"]
    assert alternates[0]["text"].startswith(variant["text"])
    assert "the code he never looked down to enter" not in variant["text"]


# 3B active reward: the live voice, and the false flood he opens


def test_the_active_voice_reveal_has_the_false_flood_line() -> None:
    variant = _variant("3B", "SL-3B-D", "r1")
    flood = [item for item in variant["text_when"] if "false_flood_set" in item["when"]]
    assert len(flood) == 1
    assert "That is what the country will hear by morning." in flood[0]["text"]
    assert variant["text_when"][0] is flood[0]  # the more specific line is tried first


def test_the_active_voice_reveal_keeps_the_live_voice_line() -> None:
    variant = _variant("3B", "SL-3B-D", "r1")
    assert any("live this time" in item["text"] for item in variant["text_when"])
    assert "live this time" not in variant["text"]


# 3B idle cost is paid off in 3C


def test_3c_prisoners_scene_answers_the_forced_bargain() -> None:
    beat = _beat("3C", "prisoners_take_executive_3c")
    forced = [item for item in beat["say"] if item.get("when", {}).get("bargain_fallback_given_3b") is True]
    assert len(forced) == 2  # with and without the sealed-blocks line that follows in the tunnel
    for item in forced:
        assert '"You gave us a list," $friend says. "That was the deal."' in item["text"]
        assert item["text"].startswith(beat["say"][-1]["text"].split(" $friend copies")[0][:60])
        assert beat["say"].index(item) < len(beat["say"]) - 1  # the plain version stays as the fallback


def test_3c_prisoners_beat_still_sets_the_same_facts() -> None:
    beat = _beat("3C", "prisoners_take_executive_3c")
    assert {"executive_captured", "executive_taken_by_prisoners_3c", "archive_copies_distributed"} <= set(beat["sets"])


# 3C active reward: the pumps and the barrier


def test_the_pump_step_is_a_scene_not_a_summary() -> None:
    variant = _variant("3C", "SL-3C-C", "r1")
    for text in _all_texts(variant):
        assert "drainage pumps coughing back to life" in text
        assert "wet to the knees" in text
        assert "the surface gates release once" in text
        assert "The lower levels still stand." in text


def test_the_pump_step_keeps_its_facts() -> None:
    variant = _variant("3C", "SL-3C-C", "r1")
    assert variant["draft_exact_handoff"] is True
    assert {"evacuation_route_open", "evacuation_complete"} <= set(variant["commits"])
