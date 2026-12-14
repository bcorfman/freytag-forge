from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from storygame.story_package.loader import load_story_package


def compute_from_package(package: Any) -> dict[str, object]:
    knowledge = package.knowledge.knowledge
    return {
        "schema": 1,
        "story_id": package.story_id,
        "storylet_count": len(package.storylets),
        "source_link_count": len({link for storylet in package.storylets for link in storylet.source_links}),
        "knowledge_entry_count": len(knowledge),
        "knowledge_entry_ids_unique": len({entry.id for entry in knowledge}) == len(knowledge),
        "scenes_with_candidates": sorted(package.knowledge_indexes.scene_to_candidates),
    }


def compute(story_root: Path) -> dict[str, object]:
    return compute_from_package(load_story_package(story_root))


def golden_bytes(story_root: Path) -> bytes:
    return (json.dumps(compute(story_root), indent=2, sort_keys=True) + "\n").encode("utf-8")


def diff(expected: dict[str, object], actual: dict[str, object]) -> list[str]:
    lines = []
    for key in sorted(expected.keys() | actual.keys()):
        expected_value = expected.get(key, "<missing>")
        actual_value = actual.get(key, "<missing>")
        if expected_value != actual_value:
            lines.append(f"{key}: golden {expected_value} but the story now has {actual_value}")
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--story-root", type=Path, default=Path("data/stories/continuity-initiative"))
    parser.add_argument("--golden", type=Path, default=Path("tests/golden/continuity_universe.json"))
    flags = parser.add_mutually_exclusive_group(required=True)
    flags.add_argument("--check", action="store_true")
    flags.add_argument("--write", action="store_true")
    args = parser.parse_args(argv)

    if args.write:
        args.golden.parent.mkdir(parents=True, exist_ok=True)
        args.golden.write_bytes(golden_bytes(args.story_root))
        print(f"story golden: written {args.golden}")
        return 0

    actual = compute(args.story_root)
    expected = json.loads(args.golden.read_text(encoding="utf-8"))
    differences = diff(expected, actual)
    if differences:
        print("\n".join(differences))
        return 1
    print("story golden: unchanged")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
