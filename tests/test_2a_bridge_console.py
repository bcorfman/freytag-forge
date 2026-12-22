from __future__ import annotations

from pathlib import Path

from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]
STORY = ROOT / "data" / "stories" / "continuity-initiative"
PACKAGE = load_story_package(STORY)


def test_the_2a_exit_bridge_names_no_console() -> None:
    """The 2A exit bridge names the cooling-service panel and records archive without mentioning a console."""
    scene = next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == "2A")
    bridge = scene.metadata.bridge_text["t_2a_2b"].casefold()

    assert "cooling-service panel" in bridge
    assert "records archive" in bridge
    assert "console" not in bridge


def test_r5_introduces_the_console_before_stating_its_limits() -> None:
    """The 2A real-leak realization introduces the inspection console before describing its limits."""
    knowledge = PACKAGE.knowledge_indexes.by_id["k_sl_2a_c_r5"]
    delivery = (knowledge.delivery_text or "").casefold()
    introduced_console = "inspection console their temporary credentials bring up the water-pressure and door readouts"
    source_lines = (STORY / "source" / "scenes" / "2A.yaml").read_text(encoding="utf-8").splitlines()
    limits_line = next(line for line in source_lines if line.strip().startswith("console_limits_2a:"))
    limits_words = " ".join(limits_line.split(":", 1)[1].split()[:6]).casefold()

    assert introduced_console in delivery
    assert delivery.index(introduced_console) < delivery.index(limits_words)
