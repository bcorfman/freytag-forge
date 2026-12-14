"""Remove one authored YAML mapping entry from a story source tree."""

from __future__ import annotations

import difflib
import json
import re
import sys
from pathlib import Path
from typing import Any

from storygame.story_cmds.cmd_set import (
    _AddressError,
    _diagnostics,
    _locate,
    _print_diagnostics,
    _refusal,
    _Refused,
)
from storygame.story_source.yamlio import dumps_document, load_document

_SCENE_LINE = re.compile(r"^scene:(?P<scene>[1-9][A-Z])\.lines\.(?P<line>[a-z][a-z0-9_]*)$")


def line_use_addresses(root: Path, scene_id: str, line_id: str) -> list[str]:
    """Return authored addresses whose strings use one scene-local line."""

    token = f"$lines.{line_id}"
    result: list[str] = []

    def walk(value: object, address: str) -> None:
        if isinstance(value, str):
            if token in value:
                result.append(address)
        elif isinstance(value, dict):
            for key, child in value.items():
                if key == "lines":
                    continue
                walk(child, f"{address}.{key}")
        elif isinstance(value, list):
            for index, child in enumerate(value):
                child_address = f"{address}[{index}]"
                if isinstance(child, dict) and isinstance(child.get("id"), str) and address.endswith(".beats"):
                    child_address = f"beat:{child['id']}"
                walk(child, child_address)

    for path in sorted((root / "scenes").glob(f"{scene_id}*.yaml")):
        document = load_document(path)
        if not isinstance(document, dict):
            continue
        if path.name.endswith(".match.yaml"):
            for section in ("claims", "deliveries"):
                records = document.get(section, {})
                if isinstance(records, dict):
                    for identifier, record in records.items():
                        walk(record, f"{'claim' if section == 'claims' else 'delivery'}:{identifier}")
        else:
            walk(document, f"scene:{scene_id}")
    return sorted(set(result))


def term_use_addresses(root: Path, identifier: str, part: str) -> list[str]:
    token = f"${identifier}.{part}"
    result: list[str] = []

    def walk(value: object, address: str) -> None:
        if isinstance(value, str) and token in value:
            result.append(address)
        elif isinstance(value, dict):
            for key, child in value.items():
                walk(child, f"{address}.{key}")
        elif isinstance(value, list):
            for index, child in enumerate(value):
                walk(child, f"{address}[{index}]")

    for path in sorted(root.rglob("*.yaml")):
        document = load_document(path)
        prefix = "catalog" if path.name == "catalog.yaml" else f"scene:{path.stem.replace('.match', '')}"
        walk(document, prefix)
    return sorted(set(result))


def add_parser(commands: Any, add_global_options: Any) -> None:
    """Register the ``drop`` command with the story CLI parser."""

    parser = commands.add_parser("drop", help="remove one authored YAML mapping entry")
    add_global_options(parser, defaults=False)
    parser.add_argument("address")


def run(args: Any, root: Path) -> int:
    """Remove one authored mapping key and revalidate the source tree."""

    try:
        term_match = re.fullmatch(r"catalog:terms\.([a-z][a-z0-9_]*)(?:\.([a-z][a-z0-9_]*))?", args.address)
        if term_match:
            catalog = load_document(root / "catalog.yaml")
            parts = [term_match[2]] if term_match[2] else list(catalog.get("terms", {}).get(term_match[1], {}) or {})
            uses = sorted({address for part in parts for address in term_use_addresses(root, term_match[1], part)})
            if uses:
                print(f"refused {args.address}: term part is still in use", file=sys.stderr)
                print("\n".join(uses), file=sys.stderr)
                return 2
        line_match = _SCENE_LINE.fullmatch(args.address)
        if line_match:
            uses = line_use_addresses(root, line_match["scene"], line_match["line"])
            if uses:
                print(f"refused {args.address}: line is still in use", file=sys.stderr)
                print("\n".join(uses), file=sys.stderr)
                return 2
        location = _locate(root, args.address, allow_record=True)
        _refusal(args.address, location)
        if location.missing:
            raise _AddressError(args.address)
        if isinstance(location.parent, list):
            raise _Refused("list items must be removed with set --drop")
        original = location.path.read_bytes()
        old_text = original.decode("utf-8")
        del location.parent[location.key]
        new_text = dumps_document(location.document)
        location.path.write_text(new_text, encoding="utf-8")
        diagnostics = _diagnostics(root)
        if diagnostics:
            location.path.write_bytes(original)
            _print_diagnostics(diagnostics)
            return 1
    except _AddressError:
        print(f"unknown address or missing field: {args.address}", file=sys.stderr)
        return 2
    except _Refused as error:
        print(f"refused {args.address}: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        print(str(error), file=sys.stderr)
        return 1

    relative = location.path.relative_to(root).as_posix()
    diff = "".join(
        difflib.unified_diff(old_text.splitlines(True), new_text.splitlines(True), fromfile=relative, tofile=relative)
    )
    if args.json:
        print(json.dumps({"changed": [relative], "diff": diff}, ensure_ascii=False))
    else:
        print(diff, end="")
    return 0
