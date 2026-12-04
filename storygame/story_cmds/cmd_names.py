"""Audit and convert literal character names in story source."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from storygame.story_source.yamlio import dumps_document, load_document

_TITLE = re.compile(r"^[^\s]+\.$")
_VARIABLE_TOKEN = re.compile(r"\$[a-z][a-z0-9_]*(?:\.[a-z0-9_]+)*")
Candidate = tuple[str, str, bool]


def add_parser(commands: Any, add_global_options: Any) -> None:
    parser = commands.add_parser("names", help="check or convert literal character names")
    add_global_options(parser, defaults=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--convert", action="store_true")


def _parts(name: str) -> tuple[list[str], list[str]]:
    words = name.split()
    titles: list[str] = []
    while words and _TITLE.fullmatch(words[0]):
        titles.append(words.pop(0))
    return titles, words


def _qualified(name: str) -> bool:
    _, words = _parts(name)
    return bool(words) and all(word[:1].isupper() and not word.isupper() for word in words)


def _candidates(catalog: dict[str, Any]) -> list[Candidate]:
    from worldkeeper import everyday_name

    characters = catalog.get("characters", {})
    records: list[tuple[str, dict[str, Any]]] = [
        (str(identifier), record)
        for identifier, record in characters.items()
        if isinstance(record, dict) and isinstance(record.get("name"), str) and _qualified(record["name"])
    ]
    last_counts: dict[str, int] = {}
    for _, record in records:
        _, words = _parts(record["name"])
        if words:
            last_counts[words[-1]] = last_counts.get(words[-1], 0) + 1
    candidates: list[Candidate] = []
    for identifier, record in records:
        _, words = _parts(record["name"])
        first, last = words[0], words[-1]
        lowercase_alias_words = {
            token
            for alias in record.get("aliases", ())
            if isinstance(alias, str)
            for token in re.findall(r"[A-Za-z]+", alias)
            if token.islower()
        }
        if len(words) > 1:
            if first.casefold() in lowercase_alias_words:
                candidates.append((" ".join(words), f"{first} ${identifier}.last", False))
            else:
                candidates.append((" ".join(words), f"${identifier}.first ${identifier}.last", False))
        else:
            candidates.append((words[0], f"${identifier}.full", False))
        for literal, replacement, exact_spelling in (
            (record.get("nickname"), f"${identifier}.nickname", False),
            (everyday_name(record["name"], record.get("aliases", ())), f"${identifier}", False),
            (first, f"${identifier}.first", False)
            if first.casefold() not in lowercase_alias_words
            else (None, "", False),
        ):
            if isinstance(literal, str) and literal:
                candidates.append((literal, replacement, exact_spelling))
        if last_counts.get(last, 0) == 1:
            candidates.append((last, f"${identifier}.last", False))
    unique = {item for item in candidates if item[0]}
    items = catalog.get("items", {})
    if isinstance(items, dict):
        for identifier, record in items.items():
            if not isinstance(record, dict) or not isinstance(record.get("noun"), str):
                continue
            noun = record["noun"]
            plural = record.get("plural", f"{noun}s")
            if not isinstance(plural, str):
                continue
            unique.add((noun, f"${identifier}.noun", True))
            unique.add((plural, f"${identifier}.plural", True))
            article = "an" if noun[:1].lower() in "aeiou" else "a"
            unique.add((f"{article} {noun}", f"${identifier}.noun.a", True))
    names = catalog.get("names", {})
    if isinstance(names, dict):
        for identifier, record in names.items():
            if isinstance(record, dict) and isinstance(record.get("name"), str):
                unique.add((record["name"], f"${identifier}", True))
    return sorted(unique, key=lambda item: (-len(item[0]), item[0], item[1]))


def _replace_names(
    value: str,
    candidates: list[Candidate],
    hits: list[str] | None = None,
    *,
    first_alias: bool = False,
) -> str:
    result = value
    for literal, replacement, exact_spelling in candidates:
        pattern = re.compile(rf"(?<![A-Za-z0-9_]){re.escape(literal)}(?![A-Za-z0-9_])", re.IGNORECASE)

        def replace(
            match: re.Match[str],
            replacement_text: str = replacement,
            literal_text: str = literal,
            exact: bool = exact_spelling,
        ) -> str:
            spelling = match.group(0)
            words = spelling.split()
            title = all(word[:1].isupper() and not word.isupper() for word in words)
            first_cap = spelling[:1].isupper() and spelling[1:].islower()
            if not (spelling.islower() or spelling.isupper() or title or first_cap):
                return spelling
            if hits is not None:
                hits.append(spelling)
            if first_alias and replacement_text.startswith("$") and replacement_text.count(".") == 0:
                replacement_text += ".first"
            if exact and spelling == literal_text:
                return replacement_text
            if spelling.islower():
                replacement_text = _VARIABLE_TOKEN.sub(lambda token: token.group(0) + ".lower", replacement_text)
            elif spelling.isupper():
                replacement_text = _VARIABLE_TOKEN.sub(lambda token: token.group(0) + ".upper", replacement_text)
            elif first_cap and not title:
                replacement_text = _VARIABLE_TOKEN.sub(lambda token: token.group(0) + ".cap", replacement_text)
            elif title and replacement_text.count("$") == 1:
                replacement_text = _VARIABLE_TOKEN.sub(lambda token: token.group(0) + ".title", replacement_text)
            return replacement_text

        result = pattern.sub(replace, result)
    return result


def _convert_document(value: Any, candidates: list[tuple[str, str]], path: tuple[Any, ...] = ()) -> Any:
    if isinstance(value, dict):
        result = {}
        for key, child in value.items():
            child_path = path + (key,)
            if (
                key == "from"
                and isinstance(child, list)
                or len(child_path) >= 3
                and child_path[0] == "characters"
                and child_path[2] in {"name", "nickname"}
                or len(child_path) == 3
                and child_path[0] == "names"
                and child_path[2] == "name"
                or len(child_path) == 3
                and child_path[0] == "items"
                and child_path[2] in {"noun", "plural"}
            ):
                result[key] = child
            else:
                result[key] = _convert_document(child, candidates, child_path)
        return result
    if isinstance(value, list):
        return [_convert_document(child, candidates, path + (index,)) for index, child in enumerate(value)]
    if isinstance(value, str):
        first_alias = len(path) >= 4 and path[0] == "characters" and path[2] == "aliases" and path[3] == 0
        return _replace_names(value, candidates, first_alias=first_alias)
    return value


def _walk_strings(value: Any, path: tuple[Any, ...] = ()):
    if isinstance(value, dict):
        for key, child in value.items():
            if key == "from" and isinstance(child, list):
                continue
            if (
                len(path) == 2
                and path[0] == "names"
                and key == "name"
                or len(path) == 2
                and path[0] == "items"
                and key in {"noun", "plural"}
            ):
                continue
            yield from _walk_strings(child, path + (key,))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from _walk_strings(child, path + (index,))
    elif isinstance(value, str):
        yield path, value


def _address(path: tuple[Any, ...]) -> str:
    result = "root"
    for part in path:
        result += f"[{part}]" if isinstance(part, int) else f".{part}"
    return result


def run(args: Any, root: Path) -> int:
    catalog_path = root / "catalog.yaml"
    catalog = load_document(catalog_path)
    candidates = _candidates(catalog if isinstance(catalog, dict) else {})
    found: list[tuple[str, str, str]] = []
    documents: dict[Path, Any] = {}
    for path in sorted(root.rglob("*.yaml")):
        document = load_document(path)
        documents[path] = document
        for yaml_path, value in _walk_strings(document):
            if (
                len(yaml_path) >= 3
                and yaml_path[0] == "characters"
                and yaml_path[2] in {"name", "nickname"}
                or len(yaml_path) == 3
                and yaml_path[0] == "names"
                and yaml_path[2] == "name"
                or len(yaml_path) == 3
                and yaml_path[0] == "items"
                and yaml_path[2] in {"noun", "plural"}
            ):
                continue
            hits: list[str] = []
            _replace_names(value, candidates, hits)
            found.extend((path.relative_to(root).as_posix(), _address(yaml_path), hit) for hit in hits)
    if args.check:
        for file, address, literal in found:
            print(f"{file}:{address}: {literal}")
        return 1 if found else 0
    for path, document in documents.items():
        converted = _convert_document(document, candidates)
        rendered = dumps_document(converted)
        if rendered != path.read_text(encoding="utf-8"):
            path.write_text(rendered, encoding="utf-8")
            print(path.relative_to(root).as_posix())
    return 0
