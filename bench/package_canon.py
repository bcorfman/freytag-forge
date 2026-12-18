"""Build judge canon from a loaded story package."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from storygame.story_package.loader import load_story_package


def _scene_block(scene: Any) -> str:
    metadata = scene.metadata
    lines = [
        f"## Scene {metadata.scene_id} - {metadata.objective}",
        scene.prose,
        f"objective: {metadata.objective}",
    ]
    for label in ("situation", "pressure"):
        value = getattr(metadata, label, None)
        if value:
            lines.append(f"{label}: {value}")
    return "\n".join(lines)


def _storylets(package: Any, scene_id: str) -> str:
    blocks = []
    for storylet in package.storylets:
        if storylet.scene_id != scene_id:
            continue
        sections = "\n".join(f"**{name}** {text}" for name, text in storylet.sections.items())
        timing = (
            f"earliest_turn: {storylet.earliest_turn}; target_turn: {storylet.target_turn}; "
            f"latest_turn: {storylet.latest_turn}"
        )
        blocks.append(f"### {storylet.id} - {storylet.title}\n{sections}\n{timing}")
    return "\n\n".join(blocks)


def _routes(package: Any, scene_id: str) -> str:
    return "\n".join(
        route.model_dump_json() for route in package.storylet_routes.storylets if route.scene_id == scene_id
    )


def _pacing(package: Any, scene_id: str) -> str:
    scene = next(item for item in package.pacing.scenes if item.scene_id == scene_id)
    return (
        f"scene_id: {scene.scene_id}; min_turns: {scene.min_turns}; "
        f"nudge_after_turns: {scene.nudge_after_turns}; handoff_after_turns: {scene.handoff_after_turns}\n"
        f"budget_seconds: {package.pacing.budget_seconds}"
    )


def package_canon(package_path: Path | str, scene_id: str, extra_scene_ids: tuple[str, ...] = ()) -> dict[str, str]:
    package = load_story_package(Path(package_path))
    scenes = {scene.metadata.scene_id: scene for scene in package.scenes}
    if scene_id not in scenes:
        raise ValueError(f"Unknown scene id: {scene_id}")
    selected_ids = [scene_id]
    for extra_scene_id in extra_scene_ids:
        if extra_scene_id not in scenes:
            raise ValueError(f"Unknown scene id: {extra_scene_id}")
        if extra_scene_id not in selected_ids:
            selected_ids.append(extra_scene_id)
    return {
        "scene_id": scene_id,
        "plot": "\n\n".join(_scene_block(scenes[item]) for item in selected_ids),
        "storylets": _storylets(package, scene_id),
        "routes": _routes(package, scene_id),
        "pacing": _pacing(package, scene_id),
        "world": package.world.model_dump_json(),
    }


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", required=True, type=Path)
    parser.add_argument("--scene", required=True)
    parser.add_argument("--extra", action="append", default=[])
    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    try:
        result = package_canon(args.package, args.scene, tuple(args.extra))
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
