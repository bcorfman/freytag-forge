"""Create records in an authored story-source scene."""

from __future__ import annotations

import difflib
import json
import re
import sys
from pathlib import Path
from typing import Any

from storygame import fast_yaml
from storygame.story_source.compiler import compile_source_tree
from storygame.story_source.diagnostics import SourceError
from storygame.story_source.yamlio import dumps_document, load_document

_ID = re.compile(r"^[a-z][a-z0-9_]*$")


def add_parser(commands: Any, add_global_options: Any) -> None:
    """Register the ``new`` command and its record kinds."""

    parser = commands.add_parser("new", help="create an authored source record")
    add_global_options(parser, defaults=False)
    kinds = parser.add_subparsers(dest="kind", required=True)

    fact = kinds.add_parser("fact", help="create a scene fact")
    fact.add_argument("scene")
    fact.add_argument("fact_id")
    fact.add_argument("--purpose", required=True)

    beat = kinds.add_parser("beat", help="create a pacing event")
    beat.add_argument("scene")
    beat.add_argument("event_id")
    beat.add_argument("--say", required=True)
    beat.add_argument("--at-turn", type=_nonnegative_int)

    claim = kinds.add_parser("claim", help="add a claim to a reveal variant")
    claim.add_argument("scene")
    claim.add_argument("reveal")
    claim.add_argument("variant_key")
    claim.add_argument("claim_id")
    claim.add_argument("--says", required=True)

    item = kinds.add_parser("item", help="create an item and place it in scenes")
    item.add_argument("item_id")
    item.add_argument("--name", required=True)
    item.add_argument("--kind", dest="item_kind", required=True)
    item.add_argument("--fixed", action="store_true")
    item.add_argument("--scoped-alias", action="append", default=[])
    item.add_argument("--scene", action="append", required=True)
    item.add_argument("--text", action="append", default=[])

    character = kinds.add_parser("character", help="create a character and place it in a scene")
    character.add_argument("character_id")
    character.add_argument("--name", required=True)
    character.add_argument("--bio", required=True)
    character.add_argument("--scene", required=True)
    character.add_argument("--parent", required=True)
    character.add_argument("--alias", action="append", default=[])
    character.add_argument("--text")

    connection = kinds.add_parser("connection", help="create a catalog connection")
    connection.add_argument("connection_id")
    connection.add_argument("--from", dest="from_place", required=True)
    connection.add_argument("--to", dest="to_place", required=True)
    connection.add_argument("--arrival", required=True)
    connection.add_argument("--access-fact")

    clue = kinds.add_parser("clue", help="create an item-backed scene clue")
    clue.add_argument("scene")
    clue.add_argument("item_id")
    clue.add_argument("--name", required=True)
    clue.add_argument("--parent", required=True)
    clue.add_argument("--placement-text", required=True)
    clue.add_argument("--fact", dest="fact_id", required=True)
    clue.add_argument("--purpose", required=True)
    clue.add_argument("--reveal", required=True)
    clue.add_argument("--title", required=True)
    clue.add_argument("--pressure-role", required=True)
    clue.add_argument("--from-outline", required=True)
    clue.add_argument("--window", required=True)
    clue.add_argument("--intent", required=True)
    clue.add_argument("--says", required=True)
    clue.add_argument("--text", required=True)
    clue.add_argument("--earn-when", required=True)
    clue.add_argument("--evidence", action="append", required=True)
    clue.add_argument("--must-convey", action="append", required=True)
    clue.add_argument("--available-while", action="append", default=[])
    clue.add_argument("--alias", action="append", default=[])
    clue.add_argument("--noun")


def _scene_path(root: Path, scene: str) -> Path:
    return root / "scenes" / f"{scene}.yaml"


def _match_path(root: Path, scene: str) -> Path:
    return root / "scenes" / f"{scene}.match.yaml"


def _scene_ids(root: Path) -> set[str]:
    story = load_document(root / "story.yaml")
    scenes = story.get("scenes", []) if isinstance(story, dict) else []
    return {str(scene) for scene in scenes} if isinstance(scenes, list) else set()


def _walk_strings(value: Any) -> set[str]:
    result: set[str] = set()
    if isinstance(value, dict):
        for key, child in value.items():
            if isinstance(key, str):
                result.add(key)
            result.update(_walk_strings(child))
    elif isinstance(value, list):
        for child in value:
            result.update(_walk_strings(child))
    elif isinstance(value, str):
        result.add(value)
    return result


def _used_ids(root: Path) -> set[str]:
    used: set[str] = set()
    for path in root.rglob("*.yaml"):
        used.update(_walk_strings(fast_yaml.load(path.read_text(encoding="utf-8"), str(path))))
    return used


def _fail(message: str, code: int = 1) -> int:
    print(message, file=sys.stderr)
    return code


def _diagnostic_text(diagnostic: Any) -> str:
    return f"{diagnostic.name}: {diagnostic.file}:{diagnostic.address}.{diagnostic.field}: {diagnostic.message}"


def _validate_id(value: str, label: str) -> int | None:
    if not _ID.fullmatch(value):
        return _fail(f"invalid {label}: {value!r}", 2)
    return None


def _nonnegative_int(value: str) -> int:
    parsed = int(value)
    if parsed < 0:
        raise ValueError("must be non-negative")
    return parsed


def _append_record(document: dict[str, Any], key: str, record: dict[str, Any]) -> None:
    values = document.setdefault(key, [])
    if not isinstance(values, list):
        raise ValueError(f"{key} is not a list")
    values.append(record)


def _make_fact(args: Any, scene: dict[str, Any]) -> None:
    facts = scene.setdefault("facts", {})
    if not isinstance(facts, dict):
        raise ValueError("facts is not a map")
    facts[args.fact_id] = {"purpose": args.purpose}


def _make_beat(args: Any, scene: dict[str, Any]) -> None:
    facts = scene.get("facts", {})
    default_fact = next(iter(facts)) if isinstance(facts, dict) and facts else None
    if default_fact is None:
        raise ValueError("scene has no declared fact for the beat effect")
    at_turn = 0 if args.at_turn is None else args.at_turn
    record = {
        "id": args.event_id,
        "at_turn": at_turn,
        "sets": {default_fact: False},
        "say": args.say,
    }
    if args.at_turn is None:
        _append_record(scene, "beats", record)
        return
    beats = scene.setdefault("beats", [])
    if not isinstance(beats, list):
        raise ValueError("beats is not a list")
    insert_at = next(
        (index for index, beat in enumerate(beats) if beat.get("at_turn", 0) > at_turn),
        len(beats),
    )
    beats.insert(insert_at, record)


def _make_claim(args: Any, scene: dict[str, Any], match: dict[str, Any]) -> None:
    reveals = scene.get("reveals", [])
    reveal = next((item for item in reveals if isinstance(item, dict) and item.get("id") == args.reveal), None)
    if reveal is None:
        raise KeyError(f"unknown reveal id: {args.reveal}")
    variants = reveal.get("variants", {})
    variant = variants.get(args.variant_key) if isinstance(variants, dict) else None
    if not isinstance(variant, dict):
        raise KeyError(f"unknown variant: {args.reveal}/{args.variant_key}")
    if "claim_id" in variant:
        raise ValueError(f"variant already has a claim: {args.reveal}/{args.variant_key}")
    variant["claim_id"] = args.claim_id
    variant["says"] = args.says
    if "audience" not in variant and "audience" not in reveal:
        variant["audience"] = "public"

    order = scene.get("order")
    knowledge_order = order.get("knowledge") if isinstance(order, dict) else None
    if isinstance(knowledge_order, list) and args.claim_id not in knowledge_order:
        knowledge_order.append(args.claim_id)

    claims = match.setdefault("claims", {})
    if not isinstance(claims, dict):
        raise ValueError("match claims is not a map")
    claims[args.claim_id] = {"aliases": [args.says]}


def _assignment(value: str, label: str) -> tuple[str, str] | None:
    scene, separator, detail = value.partition("=")
    if not separator or not scene or not detail:
        _fail(f"invalid {label}: {value!r}", 2)
        return None
    return scene, detail


def _make_item(args: Any, root: Path) -> tuple[dict[Path, tuple[bytes, str]], int] | int:
    scene_specs = [_assignment(value, "scene") for value in args.scene]
    text_specs = [_assignment(value, "text") for value in args.text]
    if any(spec is None for spec in (*scene_specs, *text_specs)):
        return 2
    parsed_scenes = [spec for spec in scene_specs if spec is not None]
    parsed_text = {scene: text for scene, text in text_specs if text is not None}
    scene_ids = [scene for scene, _ in parsed_scenes]
    if len(scene_ids) != len(set(scene_ids)):
        return _fail("same scene given more than once", 2)
    known_scenes = _scene_ids(root)
    unknown = next((scene for scene in scene_ids if scene not in known_scenes), None)
    if unknown is not None:
        return _fail(f"unknown scene id: {unknown}", 2)
    missing_text_scene = next((scene for scene in parsed_text if scene not in scene_ids), None)
    if missing_text_scene is not None:
        return _fail(f"text supplied for scene not given with --scene: {missing_text_scene}", 2)

    catalog_path = root / "catalog.yaml"
    original_catalog = catalog_path.read_bytes()
    catalog = load_document(catalog_path)
    items = catalog.setdefault("items", {})
    if not isinstance(items, dict):
        return _fail("catalog items is not a map")
    if args.item_id in items:
        return _fail(f"id already used: {args.item_id}")
    record: dict[str, Any] = {"name": args.name}
    if args.scoped_alias:
        record["scoped_aliases"] = args.scoped_alias
    record["kind"] = args.item_kind
    if args.fixed:
        record["fixed"] = True
    items[args.item_id] = record

    changes: dict[Path, tuple[bytes, str]] = {catalog_path: (original_catalog, dumps_document(catalog))}
    for scene_id, parent in parsed_scenes:
        scene_path = _scene_path(root, scene_id)
        original_scene = scene_path.read_bytes()
        scene = load_document(scene_path)
        _append_record(scene, "items", args.item_id)
        placements = scene.setdefault("placements", {})
        if not isinstance(placements, dict):
            return _fail("placements is not a map")
        placement: dict[str, str] = {"parent": parent}
        if scene_id in parsed_text:
            placement["text"] = parsed_text[scene_id]
        placements[args.item_id] = placement
        changes[scene_path] = (original_scene, dumps_document(scene))
    return changes, 0


def _make_character(args: Any, root: Path) -> tuple[dict[Path, tuple[bytes, str]], int] | int:
    catalog_path = root / "catalog.yaml"
    original_catalog = catalog_path.read_bytes()
    catalog = load_document(catalog_path)
    places = catalog.get("places", {})
    if not isinstance(places, dict):
        return _fail("catalog places is not a map")
    if args.parent not in places:
        return _fail(f"unknown place id: {args.parent}", 2)
    characters = catalog.setdefault("characters", {})
    if not isinstance(characters, dict):
        return _fail("catalog characters is not a map")
    if args.character_id in characters:
        return _fail(f"id already used: {args.character_id}")

    record: dict[str, Any] = {"name": args.name}
    if args.alias:
        record["aliases"] = args.alias
    record["narrator_bio"] = args.bio
    characters[args.character_id] = record

    scene_path = _scene_path(root, args.scene)
    original_scene = scene_path.read_bytes()
    scene = load_document(scene_path)
    placements = scene.setdefault("placements", {})
    if not isinstance(placements, dict):
        return _fail("placements is not a map")
    placement: dict[str, str] = {"parent": args.parent}
    if args.text is not None:
        placement["text"] = args.text
    placements[args.character_id] = placement

    changes = {
        catalog_path: (original_catalog, dumps_document(catalog)),
        scene_path: (original_scene, dumps_document(scene)),
    }
    return changes, 0


def _make_connection(args: Any, root: Path) -> tuple[dict[Path, tuple[bytes, str]], int] | int:
    catalog_path = root / "catalog.yaml"
    original_catalog = catalog_path.read_bytes()
    catalog = load_document(catalog_path)
    places = catalog.get("places", {})
    if not isinstance(places, dict) or args.from_place not in places or args.to_place not in places:
        return _fail("connection endpoints must be known places", 2)
    connections = catalog.setdefault("connections", {})
    if not isinstance(connections, dict):
        return _fail("connections is not a map")
    if args.connection_id in connections:
        return _fail(f"id already used: {args.connection_id}")
    record: dict[str, str] = {
        "from": args.from_place,
        "to": args.to_place,
        "arrival": args.arrival,
    }
    if args.access_fact is not None:
        record["access_fact"] = args.access_fact
    connections[args.connection_id] = record
    return {catalog_path: (original_catalog, dumps_document(catalog))}, 0


def _split_groups(values: list[str]) -> list[list[str]]:
    return [[part.strip() for part in value.split(",")] for value in values]


def _parse_assignments(values: list[str]) -> dict[str, bool] | None:
    parsed: dict[str, bool] = {}
    for value in values:
        key, separator, raw = value.partition("=")
        if not separator or not key or raw not in {"true", "false"}:
            return None
        parsed[key] = raw == "true"
    return parsed


def _make_clue(args: Any, root: Path) -> tuple[dict[Path, tuple[bytes, str]], int] | int:
    scene_path = _scene_path(root, args.scene)
    match_path = _match_path(root, args.scene)
    catalog_path = root / "catalog.yaml"
    scene = load_document(scene_path)
    match = load_document(match_path) if match_path.is_file() else {"schema": 1, "scene": args.scene}
    catalog = load_document(catalog_path)
    items = catalog.setdefault("items", {})
    facts = scene.setdefault("facts", {})
    reveals = scene.setdefault("reveals", [])
    claims = match.setdefault("claims", {})
    if (
        not isinstance(items, dict)
        or not isinstance(facts, dict)
        or not isinstance(reveals, list)
        or not isinstance(claims, dict)
    ):
        return _fail("clue source records have invalid shapes")
    if args.item_id in items:
        return _fail(f"id already used: {args.item_id}")
    if args.fact_id in facts:
        return _fail(f"id already used: {args.fact_id}")
    if any(isinstance(item, dict) and item.get("id") == args.reveal for item in reveals):
        return _fail(f"id already used: {args.reveal}")

    claim_id = f"k_{args.reveal}_r1"
    if claim_id in claims:
        return _fail(f"id already used: {claim_id}")
    if not re.fullmatch(rf"sl_{re.escape(args.scene.lower())}_[a-z0-9]+", args.reveal):
        return _fail(f"reveal id does not match scene: {args.reveal}", 2)
    try:
        earliest, target, latest = (int(value) for value in args.window.split("/"))
    except (ValueError, TypeError):
        return _fail("window must be three integers", 2)
    if earliest > target or target > latest:
        return _fail("window must satisfy earliest <= target <= latest", 2)
    available_while = _parse_assignments(args.available_while)
    if available_while is None:
        return _fail("available-while must be FACT=true|false", 2)

    record: dict[str, Any] = {"name": args.name}
    if args.noun is not None:
        record["noun"] = args.noun
    items[args.item_id] = record
    _append_record(scene, "items", args.item_id)
    placements = scene.setdefault("placements", {})
    if not isinstance(placements, dict):
        return _fail("placements is not a map")
    placements[args.item_id] = {"parent": args.parent, "text": args.placement_text}
    _make_fact(args, scene)

    boundary_lists = [
        item.get("guidance", {}).get("boundaries")
        if isinstance(item, dict) and isinstance(item.get("guidance"), dict)
        else None
        for item in reveals
    ]
    boundaries = (
        boundary_lists[0]
        if boundary_lists and None not in boundary_lists and all(value == boundary_lists[0] for value in boundary_lists)
        else None
    )
    guidance: dict[str, Any] = {
        "pressure_role": args.pressure_role,
        "window": {"earliest_turn": earliest, "target_turn": target, "latest_turn": latest},
    }
    if available_while:
        guidance["available_while"] = available_while
    if boundaries is not None:
        guidance["boundaries"] = boundaries
    variant: dict[str, Any] = {
        "realization_id": f"SL-{args.scene.upper()}-{args.reveal.rsplit('_', 1)[1].upper()}-R1",
        "intent": args.intent,
        "commits": {args.fact_id: True},
        "helps_exit": [],
        "from_outline": [args.from_outline],
        "claim_id": claim_id,
        "says": args.says,
        "entities": ["player", args.item_id],
        "reach": [args.item_id],
        "relevance": {"entity_ids": [args.item_id], "priority": -1},
        "audience": {"kind": "public", "character_ids": [], "player_visible": True},
        "voiceable": False,
        "repeatable": False,
        "text": args.text,
        "earn_when": args.earn_when,
    }
    if available_while:
        variant["when"] = available_while
    _append_record(
        scene,
        "reveals",
        {
            "id": args.reveal,
            "storylet_id": f"SL-{args.scene.upper()}-{args.reveal.rsplit('_', 1)[1].upper()}",
            "title": args.title,
            "guidance": guidance,
            "from_outline": [args.from_outline],
            "variants": {"r1": variant},
        },
    )
    claims[claim_id] = {
        "aliases": args.alias or [args.says],
        "action_evidence": _split_groups(args.evidence),
        "must_convey": _split_groups(args.must_convey),
    }
    order = scene.get("order")
    if isinstance(order, dict) and isinstance(order.get("knowledge"), list):
        order["knowledge"].append(claim_id)
    changes = {
        catalog_path: (catalog_path.read_bytes(), dumps_document(catalog)),
        scene_path: (scene_path.read_bytes(), dumps_document(scene)),
        match_path: (match_path.read_bytes() if match_path.is_file() else b"", dumps_document(match)),
    }
    return changes, 0


def _write_and_check(root: Path, changes: dict[Path, tuple[bytes, str]]) -> tuple[int, str]:
    for path, (_, text) in changes.items():
        path.write_text(text, encoding="utf-8")
    try:
        compile_source_tree(root)
    except SourceError as error:
        for path, (original, _) in changes.items():
            path.write_bytes(original)
        for diagnostic in error.diagnostics:
            print(_diagnostic_text(diagnostic), file=sys.stderr)
        return 1, ""
    except Exception as error:
        for path, (original, _) in changes.items():
            path.write_bytes(original)
        print(str(error), file=sys.stderr)
        return 1, ""
    diff_parts: list[str] = []
    for path, (original, text) in changes.items():
        diff_parts.extend(
            difflib.unified_diff(
                original.decode("utf-8").splitlines(keepends=True),
                text.splitlines(keepends=True),
                fromfile=path.relative_to(root).as_posix(),
                tofile=path.relative_to(root).as_posix(),
            )
        )
    return 0, "".join(diff_parts)


def run(args: Any, root: Path) -> int:
    """Create one fact, pacing beat, or reveal claim."""

    if args.kind == "clue":
        if args.scene not in _scene_ids(root) or not _scene_path(root, args.scene).is_file():
            return _fail(f"unknown scene id: {args.scene}", 2)
        for value, label in ((args.item_id, "item id"), (args.fact_id, "fact id")):
            if (bad_id := _validate_id(value, label)) is not None:
                return bad_id
        result = _make_clue(args, root)
        if isinstance(result, int):
            return result
        changes, _ = result
        code, diff = _write_and_check(root, changes)
        if code:
            if not changes[_match_path(root, args.scene)][0] and _match_path(root, args.scene).is_file():
                _match_path(root, args.scene).unlink()
            return code
        changed = [path.relative_to(root).as_posix() for path in changes]
        if args.json:
            print(json.dumps({"changed": changed, "diff": diff}, ensure_ascii=False))
        else:
            print(diff, end="")
        return 0

    if args.kind == "connection":
        if (bad_id := _validate_id(args.connection_id, "connection id")) is not None:
            return bad_id
        result = _make_connection(args, root)
        if isinstance(result, int):
            return result
        changes, _ = result
        code, diff = _write_and_check(root, changes)
        if code:
            return code
        changed = [path.relative_to(root).as_posix() for path in changes]
        if args.json:
            print(json.dumps({"changed": changed, "diff": diff}, ensure_ascii=False))
        else:
            print(diff, end="")
        return 0

    if args.kind == "item":
        used = _used_ids(root)
        if (bad_id := _validate_id(args.item_id, "item id")) is not None:
            return bad_id
        if args.item_id in used:
            return _fail(f"id already used: {args.item_id}")
        result = _make_item(args, root)
        if isinstance(result, int):
            return result
        changes, _ = result
        code, diff = _write_and_check(root, changes)
        if code:
            return code
        changed = [path.relative_to(root).as_posix() for path in changes]
        if args.json:
            print(json.dumps({"changed": changed, "diff": diff}, ensure_ascii=False))
        else:
            print(diff, end="")
        return 0

    if args.kind == "character":
        used = _used_ids(root)
        if (bad_id := _validate_id(args.character_id, "character id")) is not None:
            return bad_id
        if args.character_id in used:
            return _fail(f"id already used: {args.character_id}")
        if args.scene not in _scene_ids(root) or not _scene_path(root, args.scene).is_file():
            return _fail(f"unknown scene id: {args.scene}", 2)
        result = _make_character(args, root)
        if isinstance(result, int):
            return result
        changes, _ = result
        code, diff = _write_and_check(root, changes)
        if code:
            return code
        changed = [path.relative_to(root).as_posix() for path in changes]
        if args.json:
            print(json.dumps({"changed": changed, "diff": diff}, ensure_ascii=False))
        else:
            print(diff, end="")
        return 0

    if args.scene not in _scene_ids(root):
        return _fail(f"unknown scene id: {args.scene}", 2)
    scene_path = _scene_path(root, args.scene)
    match_path = _match_path(root, args.scene)
    used = _used_ids(root)
    identifier = args.fact_id if args.kind == "fact" else args.event_id if args.kind == "beat" else args.claim_id
    if (bad_id := _validate_id(identifier, f"{args.kind} id")) is not None:
        return bad_id
    if identifier in used:
        return _fail(f"id already used: {identifier}")

    scene = load_document(scene_path)
    match = load_document(match_path) if match_path.is_file() else {"schema": 1, "scene": args.scene}
    original_scene = scene_path.read_bytes()
    original_match = match_path.read_bytes() if match_path.is_file() else None
    try:
        if args.kind == "fact":
            _make_fact(args, scene)
        elif args.kind == "beat":
            _make_beat(args, scene)
        else:
            _make_claim(args, scene, match)
    except (KeyError, ValueError) as error:
        return _fail(str(error), 2 if isinstance(error, KeyError) else 1)

    changes = {scene_path: (original_scene, dumps_document(scene))}
    if args.kind == "claim":
        changes[match_path] = (original_match or b"", dumps_document(match))
    code, diff = _write_and_check(root, changes)
    if code:
        if args.kind == "claim" and original_match is None and match_path.is_file():
            match_path.unlink()
        return code
    changed = [path.relative_to(root).as_posix() for path in changes]
    if args.json:
        print(json.dumps({"changed": changed, "diff": diff}, ensure_ascii=False))
    else:
        print(diff, end="")
    return 0
