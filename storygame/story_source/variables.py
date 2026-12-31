"""Resolve catalog-backed variables in authored story source."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

import yaml

_VARIABLE = re.compile(r"\$(?P<id>[A-Za-z][A-Za-z0-9_]*)(?P<parts>(?:\.[A-Za-z][A-Za-z0-9_]*)*)")
_TITLE = re.compile(r"^[^\s]+\.$")
_CASES = {"cap", "title", "lower", "upper"}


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


def _case(value: str, form: str) -> str:
    return {
        "cap": value[:1].upper() + value[1:],
        "title": value.title(),
        "lower": value.lower(),
        "upper": value.upper(),
    }.get(form, value)


def _resolve_string(
    value: str,
    values: Mapping[str, Mapping[str, Any]],
    stack: tuple[str, ...] = (),
    *,
    first_alias: bool = False,
) -> str:
    def replace(match: re.Match[str]) -> str:
        identifier = match.group("id")
        variable = match.group(0)
        parts = [part for part in match.group("parts").split(".") if part]
        case = parts.pop() if parts and parts[-1] in _CASES else ""
        self_form = bool(parts) and parts[0] in {"noun", "plural"}
        reference = f"{identifier}.{parts[0]}" if identifier == "lines" and parts else identifier
        if (
            identifier not in values
            or len(parts) > 2
            or (reference in stack and not (reference == stack[-1] and self_form and len(stack) == 1))
        ):
            raise VariableError(variable)
        if first_alias and (not parts or parts[0] not in {"full", "first", "last"} or len(parts) > 1):
            raise VariableError(variable)
        if parts == ["noun", "a"]:
            noun = values[identifier].get("noun", "")
            if not noun:
                raise VariableError(variable)
            result = f"{'an' if noun[:1].lower() in 'aeiou' else 'a'} {noun}"
        elif not parts:
            result = values[identifier].get("default", "")
        elif len(parts) == 1 and parts[0] in values[identifier]:
            result = values[identifier][parts[0]]
        else:
            raise VariableError(variable)
        if not result:
            raise VariableError(variable)
        if "$" in result:
            result = _resolve_string(result, values, stack + (reference,))
        return _case(result, case)

    return _VARIABLE.sub(replace, value)


def _catalog_values(catalog: Mapping[str, Any]) -> dict[str, dict[str, str]]:
    from worldkeeper import everyday_name

    values: dict[str, dict[str, str]] = {}
    characters = catalog.get("characters", {})
    if isinstance(characters, Mapping):
        for identifier, record in characters.items():
            if not isinstance(record, Mapping) or not isinstance(record.get("name"), str):
                continue
            first, last = _name_parts(record["name"])
            values[str(identifier)] = {
                "default": "",
                "full": record["name"],
                "first": first,
                "initial": first[:1],
                "last": last,
                "nickname": str(record["nickname"]) if isinstance(record.get("nickname"), str) else "",
            }
            initials = record.get("initials")
            if isinstance(initials, str) and len(initials) in {2, 3}:
                letters = list(initials)
                values[str(identifier)].update(
                    {
                        "initials": initials,
                        "initials_spaced": " ".join(letters),
                        "initials_hyphen": "-".join(letters),
                        "initials_and": " and ".join(letters)
                        if len(letters) == 2
                        else f"{', '.join(letters[:-1])}, and {letters[-1]}",
                        "initials_commas": ", ".join(letters),
                        "initials_dotted_spaced": ". ".join(letters),
                        "initials_dotted": ".".join(letters),
                    }
                )
            aliases = record.get("aliases", ())
            aliases = list(aliases) if isinstance(aliases, (list, tuple)) else []
            for index, alias in enumerate(aliases):
                if isinstance(alias, str):
                    values[str(identifier)][f"alias:{index}"] = _resolve_string(alias, values, first_alias=index == 0)
            values[str(identifier)]["everyday"] = everyday_name(
                record["name"], [values[str(identifier)].get(f"alias:{i}", "") for i in range(len(aliases))]
            )
            values[str(identifier)]["default"] = values[str(identifier)]["everyday"]

    names = catalog.get("names", {})
    if isinstance(names, Mapping):
        for identifier, record in names.items():
            if isinstance(record, Mapping) and isinstance(record.get("name"), str):
                values[str(identifier)] = {"default": record["name"]}

    items = catalog.get("items", {})
    if isinstance(items, Mapping):
        for identifier, record in items.items():
            if not isinstance(record, Mapping) or not isinstance(record.get("noun"), str):
                continue
            noun = record["noun"]
            plural = record.get("plural", f"{noun}s")
            if not isinstance(plural, str):
                continue
            values[str(identifier)] = {"default": "", "noun": noun, "plural": plural}
            if isinstance(record.get("name"), str):
                values[str(identifier)]["default"] = record["name"]
    terms = catalog.get("terms", {})
    if isinstance(terms, Mapping):
        for identifier, record in terms.items():
            if isinstance(record, Mapping):
                values[str(identifier)] = {
                    str(part): part_value for part, part_value in record.items() if isinstance(part_value, str)
                }
    for identifier, record in values.items():
        for form in tuple(record):
            if record[form] and "$" in record[form]:
                record[form] = _resolve_string(record[form], values, (identifier,))
    return values


def resolve_source_files(files: dict[str, object]) -> dict[str, object]:
    """Resolve all source string values, preserving lexicon references."""

    catalog = files.get("catalog.yaml")
    values = _catalog_values(catalog if isinstance(catalog, Mapping) else {})

    def walk(
        value: object, path: tuple[object, ...] = (), local_values: Mapping[str, Mapping[str, Any]] = values
    ) -> object:
        if isinstance(value, dict):
            return {
                key: child if key == "from" and isinstance(child, list) else walk(child, path + (key,), local_values)
                for key, child in value.items()
            }
        if isinstance(value, list):
            return [walk(child, path + (index,), local_values) for index, child in enumerate(value)]
        if isinstance(value, str):
            if (
                len(path) >= 3
                and path[0] == "characters"
                and path[2] in {"name", "nickname", "initials"}
                and "$" not in value
            ):
                return value
            return _resolve_string(value, local_values)
        return value

    resolved: dict[str, object] = {}
    for file, value in files.items():
        try:
            scene_match = re.fullmatch(r"scenes/([^/.]+)(\.match)?\.yaml", file)
            local_values = values
            if scene_match:
                scene = files.get(f"scenes/{scene_match[1]}.yaml")
                lines = scene.get("lines") if isinstance(scene, Mapping) else None
                if isinstance(lines, Mapping):
                    line_values = {
                        str(identifier): line
                        for identifier, line in lines.items()
                        if isinstance(identifier, str) and isinstance(line, str)
                    }
                    local_values = {**values, "lines": line_values}
            resolved[file] = walk(value, local_values=local_values)
        except VariableError as error:
            error.file = file
            raise
    return resolved


def resolve_text(value: str, catalog: Mapping[str, Any]) -> str:
    """Resolve one authored string using a catalog document."""

    return _resolve_string(value, _catalog_values(catalog))


def resolve_source_text(value: str, catalog: Mapping[str, Any], lines: Mapping[str, Any] | None = None) -> str:
    """Resolve variables in raw source text without changing its YAML layout."""

    values = _catalog_values(catalog)
    protected: list[tuple[int, int]] = []
    lines_span: tuple[int, int] | None = None
    own_lines: Mapping[str, Any] | None = None
    try:
        document = yaml.compose(value, Loader=yaml.CSafeLoader)
    except yaml.YAMLError:
        document = None

    if isinstance(document, yaml.MappingNode):
        for key, child in document.value:
            if getattr(key, "value", None) != "lines":
                continue
            if not isinstance(child, yaml.MappingNode):
                continue
            lines_span = (key.start_mark.index, child.end_mark.index)
            loaded = yaml.safe_load(value)
            own_lines = loaded.get("lines") if isinstance(loaded, Mapping) else None
            break

    if lines is None:
        lines = own_lines

    if isinstance(lines, Mapping):
        line_values = {}
        for identifier, line in lines.items():
            if not isinstance(line, str):
                continue
            line_values[str(identifier)] = line
        values = {**values, "lines": line_values}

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

    def append_without_lines(result: list[str], start: int, end: int) -> None:
        if lines_span is None:
            result.append(value[start:end])
            return
        before = value[start : min(end, lines_span[0])]
        after = value[max(start, lines_span[1]) : end]
        result.extend(part for part in (before, after) if part)

    result: list[str] = []
    cursor = 0
    for match in _VARIABLE.finditer(value):
        append_without_lines(result, cursor, match.start())
        if lines_span is not None and lines_span[0] <= match.start() < lines_span[1]:
            cursor = match.end()
            continue
        if any(start <= match.start() < end for start, end in protected):
            result.append(match.group(0))
        else:
            result.append(_resolve_string(match.group(0), values))
        cursor = match.end()
    append_without_lines(result, cursor, len(value))
    return "".join(result)
