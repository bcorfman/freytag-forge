"""Format authored story-source YAML files."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from storygame import fast_yaml
from storygame.story_source.yamlio import dumps_document, load_document


def add_parser(commands: Any, add_global_options: Any) -> None:
    """Register the ``fmt`` command with the story CLI parser."""

    parser = commands.add_parser("fmt", help="format authored YAML source")
    add_global_options(parser, defaults=False)
    parser.add_argument("scene", nargs="?")
    parser.add_argument("--check", action="store_true")


def _paths(root: Path, scene: str | None) -> list[Path]:
    if scene is None:
        return sorted(root.rglob("*.yaml"))
    candidates = [root / "scenes" / f"{scene}.yaml", root / "scenes" / f"{scene}.match.yaml"]
    return [path for path in candidates if path.is_file()]


def _values_equal(old_text: str, new_text: str) -> bool:
    return fast_yaml.load(old_text) == fast_yaml.load(new_text)


def _format_path(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def _format_paths(paths: list[Path], root: Path, *, check: bool) -> tuple[list[str], list[str]]:
    changed: list[str] = []
    refused: list[str] = []
    for path in paths:
        old_text = path.read_text(encoding="utf-8")
        relative = _format_path(path, root)
        try:
            new_text = dumps_document(load_document(path))
        except Exception as error:
            print(f"{relative}: {error}", file=sys.stderr)
            refused.append(relative)
            continue
        if old_text == new_text:
            continue
        try:
            values_equal = _values_equal(old_text, new_text)
        except Exception as error:
            print(f"{relative}: {error}", file=sys.stderr)
            refused.append(relative)
            continue
        if not values_equal:
            refused.append(relative)
            continue
        changed.append(relative)
        if not check:
            path.write_text(new_text, encoding="utf-8")
    return changed, refused


def format_source_tree(root: Path, *, check: bool) -> tuple[list[str], list[str]]:
    """Format every YAML file below ``root`` and report changed and refused paths."""

    return _format_paths(_paths(root, None), root, check=check)


def run(args: Any, root: Path) -> int:
    """Format selected source files, or report files that need formatting."""

    paths = _paths(root, args.scene)
    if args.scene is not None and not paths:
        print(f"unknown scene id: {args.scene}", file=sys.stderr)
        return 2

    changed, refused = _format_paths(paths, root, check=args.check)
    for path in refused:
        print(f"{path}: value changed, not written", file=sys.stderr)
    safety_failed = bool(refused)

    if args.json:
        print(json.dumps({"checked": len(paths), "changed": changed}, ensure_ascii=False))
    elif args.check:
        for path in changed:
            print(f"would reformat {path}")
    else:
        for path in changed:
            print(f"reformatted {path}")
    return 1 if safety_failed or (args.check and changed) else 0
