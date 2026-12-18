import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from bench.package_canon import package_canon
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_ROOT = ROOT / "data" / "stories" / "continuity-initiative"


def test_package_canon_has_plot_for_the_selected_scene_only():
    canon = package_canon(PACKAGE_ROOT, "1B")

    assert "## Scene 1B" in canon["plot"]
    assert "## Scene 1C" not in canon["plot"]
    assert "## Scene 1A" not in canon["plot"]


def test_package_canon_extra_scenes_add_their_plot_blocks_in_order():
    plot = package_canon(PACKAGE_ROOT, "1A", ("1B", "1B", "1A"))["plot"]

    assert plot.index("## Scene 1A") < plot.index("## Scene 1B")
    assert plot.count("## Scene 1A - ") == 1
    assert plot.count("## Scene 1B - ") == 1


def test_package_canon_storylets_routes_pacing_world_are_not_empty():
    package = load_story_package(PACKAGE_ROOT)
    handoff = next(item for item in package.pacing.scenes if item.scene_id == "1A").handoff_after_turns
    canon = package_canon(PACKAGE_ROOT, "1A")

    assert all(canon[key] for key in ("storylets", "routes", "pacing", "world"))
    assert "SL-1A-A" in canon["storylets"]
    assert str(handoff) in canon["pacing"]


def test_package_canon_cli_prints_json_for_a_scene():
    environment = os.environ.copy()
    environment["PYTHONPATH"] = f"{ROOT}:{ROOT / 'packages/worldkeeper/src'}"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "bench.package_canon",
            "--package",
            "data/stories/continuity-initiative",
            "--scene",
            "1A",
        ],
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert json.loads(result.stdout)["scene_id"] == "1A"


def test_package_canon_unknown_scene_is_an_error():
    with pytest.raises(ValueError, match="9Z"):
        package_canon(PACKAGE_ROOT, "9Z")

    environment = os.environ.copy()
    environment["PYTHONPATH"] = f"{ROOT}:{ROOT / 'packages/worldkeeper/src'}"
    result = subprocess.run(
        [sys.executable, "-m", "bench.package_canon", "--package", str(PACKAGE_ROOT), "--scene", "9Z"],
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 2
    assert "9Z" in result.stderr


def test_package_canon_never_reads_the_legacy_file_names():
    paths = (
        ROOT / "bench/package_canon.py",
        ROOT / "bench/package-canon.mjs",
        ROOT / "bench/judge-canon.mjs",
        ROOT / "bench/continuity-judge.mjs",
        ROOT / "bench/fact-tracking-judge.mjs",
    )
    forbidden = ("plot.md", "storylets.md", "storylet-routes.yaml", "pacing.yaml", "world.yaml")

    source = "\n".join(path.read_text(encoding="utf-8") for path in paths)
    assert not any(name in source for name in forbidden)
