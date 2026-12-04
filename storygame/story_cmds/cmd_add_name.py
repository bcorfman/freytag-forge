"""Add a catalog-backed program or organisation name."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from storygame.story_source.yamlio import dumps_document, load_document

_ID = re.compile(r"^[a-z][a-z0-9_]*$")


def add_parser(commands: Any, add_global_options: Any) -> None:
    parser = commands.add_parser("add-name", help="add a catalog name definition")
    add_global_options(parser, defaults=False)
    parser.add_argument("identifier")
    parser.add_argument("name")


def run(args: Any, root: Path) -> int:
    if _ID.fullmatch(args.identifier) is None or not args.name:
        raise ValueError("invalid name identifier or literal")
    path = root / "catalog.yaml"
    document = load_document(path)
    if not isinstance(document, dict):
        raise ValueError("catalog.yaml is not a mapping")
    names = document.setdefault("names", {})
    if not isinstance(names, dict):
        raise ValueError("catalog names is not a mapping")
    if args.identifier in names or any(
        args.identifier in document.get(section, {}) for section in ("characters", "items")
    ):
        raise ValueError(f"name identifier already exists: {args.identifier}")
    names[args.identifier] = {"name": args.name}
    path.write_text(dumps_document(document), encoding="utf-8")
    return 0
