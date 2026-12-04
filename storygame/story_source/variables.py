"""Resolve character variables in authored story source."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

import yaml

_VARIABLE = re.compile(r"\$(?P<id>[A-Za-z][A-Za-z0-9_-]*)(?P<parts>(?:\.[A-Za-z0-9_-]+)*)")
_TITLE = re.compile(r"^[^\s]+\.$")


class VariableError(ValueError):
    """An authored variable cannot be resolved."""

    def __init__(self, variable: str) -> None:
        self.variable = variable
        super().__init__(f"unknown story variable {variable}")


def _name_parts(record_name: str) -> tuple[str, str]:
    words = record_name.split()
    while words and _TITLE.fullmatch(words[0]):
        words.pop(0)
    if not words:
        return "", ""
    return words[0], words[-1]


def _catalog_values(catalog: Mapping[str, Any]) -> dict[str, dict[str, str]]:
    from worldkeeper import everyday_name

    characters = catalog.get("characters", {})
    if not isinstance(characters, Mapping):
        return {}
    values: dict[str, dict[str, str]] = {}
    for identifier, record in characters.items():
        if not isinstance(record, Mapping) or not isinstance(record.get("name"), str):
            continue
        first, last = _name_parts(record["name"])
        aliases = record.get("aliases", ())
        aliases = list(aliases) if isinstance(aliases, (list, tuple)) else []
        values[str(identifier)] = {
            "full": record["name"],
            "first": first,
            "last": last,
            "nickname": str(record["nickname"]) if isinstance(record.get("nickname"), str) else "",
        }
        # First aliases may use only forms independent of the everyday name.
        for index, alias in enumerate(aliases):
            if isinstance(alias, str):
                values[str(identifier)][f"alias:{index}"] = _resolve_string(alias, values, first_alias=index == 0)
        values[str(identifier)]["everyday"] = everyday_name(
            record["name"], [values[str(identifier)].get(f"alias:{i}", "") for i in range(len(aliases))]
        )
    return values


def _resolve_string(value: str, values: Mapping[str, Mapping[str, str]], *, first_alias: bool = False) -> str:
    def replace(match: re.Match[str]) -> str:
        identifier = match.group("id")
        variable = match.group(0)
        parts = [part for part in match.group("parts").split(".") if part]
        case = parts[-1] if parts and parts[-1] in {"lower", "upper"} else ""
        if case:
            parts.pop()
        if identifier not in values:
            raise VariableError(variable)
        if first_alias and (not parts or parts[0] not in {"full", "first", "last"} or len(parts) > 1):
            raise VariableError(variable)
        form = parts[0] if parts else "everyday"
        if form not in {"everyday", "full", "first", "last", "nickname"} or len(parts) > 1:
            raise VariableError(variable)
        result = values[identifier].get(form, "")
        if form == "nickname" and not result:
            raise VariableError(variable)
        return result.lower() if case == "lower" else result.upper() if case == "upper" else result

    return _VARIABLE.sub(replace, value)


def resolve_source_files(files: dict[str, object]) -> dict[str, object]:
    """Resolve all source string values, preserving catalog name definitions."""

    catalog = files.get("catalog.yaml")
    values = _catalog_values(catalog if isinstance(catalog, Mapping) else {})

    def walk(value: object, path: tuple[object, ...] = ()) -> object:
        if isinstance(value, dict):
            return {
                key: child if key == "from" and isinstance(child, list) else walk(child, path + (key,))
                for key, child in value.items()
            }
        if isinstance(value, list):
            return [walk(child, path + (index,)) for index, child in enumerate(value)]
        if isinstance(value, str):
            if len(path) >= 3 and path[0] == "characters" and path[2] in {"name", "nickname"}:
                return value
            return _resolve_string(value, values)
        return value

    resolved: dict[str, object] = {}
    for file, value in files.items():
        try:
            resolved[file] = walk(value)
        except VariableError as error:
            error.file = file
            raise
    return resolved


def resolve_text(value: str, catalog: Mapping[str, Any]) -> str:
    """Resolve one authored string using a catalog document."""

    return _resolve_string(value, _catalog_values(catalog))


def resolve_source_text(value: str, catalog: Mapping[str, Any]) -> str:
    """Resolve variables in raw source text without changing its YAML layout."""

    values = _catalog_values(catalog)
    protected: list[tuple[int, int]] = []
    try:
        document = yaml.compose(value, Loader=yaml.CSafeLoader)
    except yaml.YAMLError:
        document = None

    def collect(node: yaml.Node | None) -> None:
        if node is None:
            return
        if isinstance(node, yaml.MappingNode):
            for key, child in node.value:
                if isinstance(key, yaml.ScalarNode) and key.value == "from" and isinstance(child, yaml.SequenceNode):
                    protected.append((child.start_mark.index, child.end_mark.index))
                collect(key)
                collect(child)
        elif isinstance(node, yaml.SequenceNode):
            for child in node.value:
                collect(child)

    collect(document)

    def replace(match: re.Match[str]) -> str:
        if any(start <= match.start() < end for start, end in protected):
            return match.group(0)
        return _resolve_string(match.group(0), values)

    return _VARIABLE.sub(replace, value)
