"""Remove one authored YAML mapping entry from a story source tree."""

from __future__ import annotations

import difflib
import json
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
from storygame.story_source.yamlio import dumps_document


def add_parser(commands: Any, add_global_options: Any) -> None:
    """Register the ``drop`` command with the story CLI parser."""

    parser = commands.add_parser("drop", help="remove one authored YAML mapping entry")
    add_global_options(parser, defaults=False)
    parser.add_argument("address")


def run(args: Any, root: Path) -> int:
    """Remove one authored mapping key and revalidate the source tree."""

    try:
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
