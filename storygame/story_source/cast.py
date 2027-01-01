"""Validate and apply an in-memory character cast override."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from copy import deepcopy
from pathlib import Path
from typing import Any

CHARACTER_IDS = ("player", "friend", "theorist", "antagonist", "executive", "officer", "neighbor")
OPTIONAL_CHARACTER_IDS = ("brother",)
# Roles the story no longer has. A deployed cast may still name one; it is dropped, not refused.
RETIRED_CHARACTER_IDS = ("sister",)
_ALLOWED_FIELDS = {"name", "nickname", "initials", "narrator_bio"}
_WORD = re.compile(r"^[A-Z][A-Za-z]+$")
_WHOLE_WORD = re.compile(r"(?<![A-Za-z])(?P<word>[A-Za-z]+)(?![A-Za-z])", re.IGNORECASE)
_TITLES = {"Dr.", "Officer"}


class StoryCastError(ValueError):
    """A requested story cast is invalid."""


def parse_story_cast(value: str) -> dict[str, dict[str, str]] | None:
    """Parse the optional JSON cast, treating an unset or empty value as absent."""

    if not value.strip():
        return None
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError as error:
        raise StoryCastError(f"STORY_CAST is not valid JSON: {error.msg}") from error
    return _validate_shape(parsed)


def apply_story_cast(
    catalog: Mapping[str, Any], cast: Mapping[str, Mapping[str, str]], source_root: Path
) -> dict[str, Any]:
    """Validate a cast against the catalog and source, then return an overridden catalog."""

    parsed = _validate_shape(cast)
    characters = catalog.get("characters")
    if not isinstance(characters, Mapping):
        raise StoryCastError("STORY_CAST cannot be applied: catalog characters is not an object")
    result = deepcopy(dict(catalog))
    result_characters = deepcopy(dict(characters))
    old_names: dict[str, str] = {}
    cast_character_ids = (
        *CHARACTER_IDS,
        *(identifier for identifier in OPTIONAL_CHARACTER_IDS if identifier in parsed),
    )
    for identifier in cast_character_ids:
        record = characters.get(identifier)
        if not isinstance(record, Mapping) or not isinstance(record.get("name"), str):
            raise StoryCastError(f"STORY_CAST cannot be applied: catalog character {identifier!r} has no name")
        old_names[identifier] = record["name"]
        _validate_name(identifier, parsed[identifier]["name"], record["name"])

    first_names = [_name_parts(parsed[identifier]["name"])[0].casefold() for identifier in cast_character_ids]
    if len(set(first_names)) != len(first_names):
        raise StoryCastError("STORY_CAST character first names must all be different")
    nickname = parsed["friend"]["nickname"]
    if _WORD.fullmatch(nickname) is None:
        raise StoryCastError(f"STORY_CAST friend.nickname word {nickname!r} is invalid")
    if nickname.casefold() in set(first_names):
        raise StoryCastError("STORY_CAST nickname must differ from every character first name")

    initials = parsed["player"]["initials"]
    if re.fullmatch(r"[A-Z]{3}", initials) is None:
        raise StoryCastError("STORY_CAST player initials must be exactly 3 capital letters")
    player_first, player_last = _name_parts(parsed["player"]["name"])
    if not initials.startswith(player_first[0]) or not initials.endswith(player_last[0]):
        raise StoryCastError(
            "STORY_CAST player initials must start with the new first initial and end with the new last initial"
        )

    excluded = {(identifier, "name") for identifier in cast_character_ids} | {("friend", "nickname")}
    source_text = "\n".join(_source_strings(source_root, excluded))
    changed_words: set[str] = set()
    for identifier in cast_character_ids:
        old_parts = set(_name_parts(old_names[identifier]))
        new_parts = set(_name_parts(parsed[identifier]["name"]))
        changed_words.update(new_parts - old_parts)
    old_nickname = str(characters["friend"].get("nickname", ""))
    if nickname.casefold() != old_nickname.casefold():
        changed_words.add(nickname)
    old_initials = str(characters["player"].get("initials", ""))
    if initials.casefold() != old_initials.casefold():
        changed_words.add(initials)
    for word in changed_words:
        if _whole_word_present(source_text, word):
            raise StoryCastError(f"STORY_CAST changed word {word!r} already occurs in story source text")

    for identifier, override in parsed.items():
        record = dict(result_characters[identifier])
        record.update(override)
        result_characters[identifier] = record
    result["characters"] = result_characters
    return result


def _validate_shape(value: object) -> dict[str, dict[str, str]]:
    if not isinstance(value, Mapping):
        raise StoryCastError("STORY_CAST must be a JSON object")
    value = {identifier: record for identifier, record in value.items() if identifier not in RETIRED_CHARACTER_IDS}
    actual = set(value)
    expected = set(CHARACTER_IDS) | set(OPTIONAL_CHARACTER_IDS)
    if unknown := actual - expected:
        raise StoryCastError(f"STORY_CAST has unknown character id(s): {sorted(unknown)}")
    if missing := set(CHARACTER_IDS) - actual:
        raise StoryCastError(f"STORY_CAST is missing character id(s): {sorted(missing)}")
    result: dict[str, dict[str, str]] = {}
    for identifier in (*CHARACTER_IDS, *(identifier for identifier in OPTIONAL_CHARACTER_IDS if identifier in actual)):
        record = value[identifier]
        if not isinstance(record, Mapping):
            raise StoryCastError(f"STORY_CAST character {identifier!r} must be an object")
        if unknown_fields := set(record) - _ALLOWED_FIELDS:
            raise StoryCastError(f"STORY_CAST character {identifier!r} has unknown field(s): {sorted(unknown_fields)}")
        required = {"name"}
        if identifier == "friend":
            required.add("nickname")
        if identifier == "player":
            required.add("initials")
        if missing_fields := required - set(record):
            raise StoryCastError(f"STORY_CAST character {identifier!r} is missing field(s): {sorted(missing_fields)}")
        for field, field_value in record.items():
            if not isinstance(field_value, str):
                raise StoryCastError(f"STORY_CAST {identifier}.{field} must be a string")
        result[identifier] = dict(record)
    return result


def _name_parts(name: str) -> tuple[str, str]:
    words = name.split()
    while words and words[0] in _TITLES:
        words.pop(0)
    return (words[0], words[-1]) if words else ("", "")


def _validate_name(identifier: str, new_name: str, old_name: str) -> None:
    old_words = old_name.split()
    new_words = new_name.split()
    if len(new_words) != len(old_words):
        raise StoryCastError(f"STORY_CAST {identifier}.name must have {len(old_words)} words")
    for old, new in zip(old_words, new_words, strict=True):
        if old in _TITLES:
            if new != old:
                raise StoryCastError(f"STORY_CAST {identifier}.name must keep title {old!r}")
        elif _WORD.fullmatch(new) is None:
            raise StoryCastError(f"STORY_CAST {identifier}.name word {new!r} is invalid")


def _source_strings(root: Path, excluded: set[tuple[str, str]]) -> list[str]:
    import yaml

    values: list[str] = []
    for path in sorted(root.rglob("*.yaml")):
        try:
            document = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError):
            continue

        def walk(value: object, path_parts: tuple[object, ...] = ()) -> None:
            if isinstance(value, Mapping):
                for key, child in value.items():
                    if (
                        len(path_parts) == 2
                        and path_parts[0] == "characters"
                        and path_parts[1] in CHARACTER_IDS + OPTIONAL_CHARACTER_IDS
                        and (str(path_parts[1]), str(key)) in excluded
                    ):
                        continue
                    walk(child, path_parts + (key,))
            elif isinstance(value, list):
                for index, child in enumerate(value):
                    walk(child, path_parts + (index,))
            elif isinstance(value, str):
                values.append(value)

        walk(document)
    return values


def _whole_word_present(text: str, word: str) -> bool:
    return any(match.group("word").casefold() == word.casefold() for match in _WHOLE_WORD.finditer(text))
