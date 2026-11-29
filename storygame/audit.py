"""Deterministic, offline quality checks for a Markdown story package.

These checks are deliberately heuristic.  In particular, frame/beat checking
only compares a small vocabulary of physical states attached to shared nouns;
it catches contradictory or omitted orientation/state adjectives, not every
semantic contradiction.  The auditor never imports a provider or calls a
language model.
"""

# The multiline vocabulary is more maintainable than a generated list.
# ruff: noqa: SIM905

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

import yaml

from storygame import fast_yaml

_WORD = re.compile(r"[A-Za-z][A-Za-z'-]{2,}")
_STOPWORDS = set(  # noqa: SIM905
    """  # noqa: SIM905
a about after again all also an and are as at back be been before being but by can could did do does
for from had has have he her here him his how i if in into is it its just more most my no not of on one
only or our out over she should so some than that the their them then there these they this those to too
under up us was we were what when where which who will with would you your
""".split()
)
_STATE_WORDS = {
    "facedown": {"faceup", "face-down", "facedown", "screen visible", "screen exposed"},
    "face-down": {"faceup", "face-down", "facedown", "screen visible", "screen exposed"},
    "faceup": {"faceup", "face-down", "facedown", "screen visible", "screen exposed"},
    "undamaged": {"damaged", "broken", "intact", "undamaged"},
    "damaged": {"damaged", "broken", "intact", "undamaged"},
    "broken": {"damaged", "broken", "intact", "undamaged"},
    "overturned": {"overturned", "upright"},
    "upright": {"overturned", "upright"},
    "open": {"open", "closed", "shut"},
    "closed": {"open", "closed", "shut"},
    "shut": {"open", "closed", "shut"},
}

# This is intentionally a conservative vocabulary rather than a pretend POS
# tagger.  It catches named physical things that are useful to this audit,
# including an injected ``blood`` detail and fixture words such as ``ziggurat``;
# it cannot catch every concrete noun, compounds not listed here, or distinguish
# a physical sense from an abstract sense in ambiguous words such as ``mark``.
_CONCRETE_MATTER = {
    "archive",
    "bag",
    "battery",
    "bench",
    "blood",
    "bottle",
    "box",
    "card",
    "chair",
    "door",
    "drawer",
    "file",
    "floor",
    "gate",
    "hardware",
    "laptop",
    "mark",
    "memory",
    "number",
    "phone",
    "photograph",
    "radio",
    "recording",
    "server",
    "terminal",
    "track",
    "transit",
    "vent",
    "water",
    "workstation",
    "ziggurat",
}
_ABSTRACT_DETAIL_WORDS = {
    "absence",
    "deliberate",
    "doubt",
    "face",
    "match",
    "prove",
    "solution",
}
_OWNED_ITEM_NAME = re.compile(r"^([A-Za-z]+)['’]s\s+(.+?)\s*$")
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")
_DELIVERY_TOKEN = re.compile(r"[A-Za-z0-9]+")
_DELIVERY_STOPWORDS = {
    "a",
    "an",
    "the",
    "and",
    "or",
    "of",
    "to",
    "in",
    "on",
    "at",
    "by",
    "with",
    "for",
    "from",
    "is",
    "are",
    "was",
    "were",
    "be",
    "been",
    "it",
    "its",
    "his",
    "her",
    "their",
    "she",
    "he",
    "they",
    "them",
    "this",
    "that",
    "these",
    "those",
    "as",
    "but",
    "not",
    "no",
    "so",
    "if",
    "then",
    "than",
    "there",
    "here",
    "who",
    "which",
    "what",
    "when",
    "while",
}


def _read_yaml(path: Path) -> dict[str, Any]:
    value = fast_yaml.load(path.read_text(encoding="utf-8"), str(path))
    return value if isinstance(value, dict) else {}


def _stem(word: str) -> str:
    word = word.casefold().strip("'")
    for suffix in ("ies", "ing", "ed", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            return word[: -len(suffix)] + ("y" if suffix == "ies" else "")
    return word


def _words(text: str) -> set[str]:
    return {_stem(word) for word in _WORD.findall(text.casefold()) if word.casefold() not in _STOPWORDS}


def _concrete_unknowns(text: str, plot_words: set[str]) -> set[str]:
    """Return absent words likely to name physical, observable matter.

    Without a POS tagger this deliberately favors precision: only a small
    matter vocabulary is considered.  It catches concrete details such as
    ``blood`` but can miss unlisted objects and cannot resolve ambiguous words
    (for example, ``mark``) perfectly; abstract words are explicitly excluded.
    """
    tokens = _WORD.findall(text)
    words = {_stem(word) for word in tokens if word.casefold() not in _STOPWORDS}
    candidates = words & _CONCRETE_MATTER
    return {word for word in candidates if word not in plot_words}


def _finding(check: str, scene_id: str, detail: str) -> dict[str, str]:
    return {"check": check, "scene_id": scene_id, "detail": detail}


def _plot_scenes(plot: str) -> dict[str, str]:
    matches = list(re.finditer(r"^## Scene ([1-9][A-Z]) .*$", plot, re.MULTILINE))
    return {
        match.group(1): plot[match.end() : matches[index + 1].start() if index + 1 < len(matches) else len(plot)]
        for index, match in enumerate(matches)
    }


def _source_links(storylets: str) -> dict[str, list[tuple[str, int]]]:
    result: dict[str, list[tuple[str, int]]] = {}
    blocks = list(re.finditer(r"^### (SL-[1-9][A-Z]-[A-Z]) —", storylets, re.MULTILINE))
    for index, match in enumerate(blocks):
        block = storylets[match.end() : blocks[index + 1].start() if index + 1 < len(blocks) else len(storylets)]
        links = re.findall(r"plot\.md#([^)]+)", block)
        windows = re.search(r"earliest:\s*`turn (\d+)`.*?latest:\s*`turn (\d+)`", block, re.DOTALL)
        if windows:
            result[match.group(1)] = [(link, int(windows.group(1))) for link in links]
    return result


def _owned_items(world: dict[str, Any]) -> list[tuple[str, str]]:
    """Return owner/thing pairs; this heuristic only considers named items."""
    return [(owner, thing) for _, owner, thing in _owned_items_with_ids(world)]


def _owned_items_with_ids(world: dict[str, Any]) -> list[tuple[str, str, str]]:
    """Return item-id/owner/thing triples for named owned items."""
    owned: list[tuple[str, str, str]] = []
    for item in world.get("items", []):
        match = _OWNED_ITEM_NAME.fullmatch(str(item.get("name", "")))
        if match:
            owned.append((str(item.get("id", "")), match.group(1), match.group(2)))
    return owned


def _scene_item_ids(body: str) -> set[str]:
    """Return item IDs listed in a scene's front matter."""
    front_matter = re.search(r"^---\s*$\n(.*?)^---\s*$", body, re.MULTILINE | re.DOTALL)
    if not front_matter:
        return set()
    item_ids = re.search(r"^item_ids:\s*\[([^]]*)\]", front_matter.group(1), re.MULTILINE)
    return {item_id.strip() for item_id in item_ids.group(1).split(",")} if item_ids else set()


def _scene_item_placements(body: str) -> dict[str, Any]:
    front_matter = re.search(r"^---\s*$\n(.*?)^---\s*$", body, re.MULTILINE | re.DOTALL)
    if not front_matter:
        return {}
    metadata = fast_yaml.load(front_matter.group(1))
    placements = metadata.get("item_placements", {}) if isinstance(metadata, dict) else {}
    return placements if isinstance(placements, dict) else {}


def _delivery_words(text: str) -> list[str]:
    words = []
    for token in _DELIVERY_TOKEN.findall(text.casefold()):
        if len(token) < 3 or token in _DELIVERY_STOPWORDS:
            continue
        words.append(token[:-1] if token.endswith("s") else token)
    return words


def _ambiguous_owned_item_findings(
    text: str, scene_id: str, label: str, owned_items: list[tuple[str, str]]
) -> list[dict[str, str]]:
    """Find units naming an owned thing without its owner in the same unit."""
    findings = []
    by_thing: dict[str, list[tuple[str, str]]] = {}
    for owner, thing in owned_items:
        by_thing.setdefault(thing.casefold(), []).append((owner, thing))
    for items in by_thing.values():
        owners: list[str] = []
        for owner, _ in items:
            if owner.casefold() not in {existing.casefold() for existing in owners}:
                owners.append(owner)
        if len(owners) < 2:
            continue
        thing = items[0][1]
        if not re.search(rf"\b{re.escape(thing)}\b", text, re.I):
            continue
        if any(re.search(rf"\b{re.escape(owner)}\b", text, re.I) for owner in owners):
            continue
        excerpt = text.strip()
        if len(excerpt) > 120:
            excerpt = f"{excerpt[:117].rstrip()}..."
        owner_text = " or ".join(owners)
        findings.append(
            _finding(
                "ambiguous_owned_item",
                scene_id,
                f"{label} '{excerpt}' names the {thing} without naming {owner_text}, "
                f"so the narrator cannot tell it from another {thing}.",
            )
        )
    return findings


def delivery_names_unbound_item(
    knowledge: dict[str, Any], world: dict[str, Any], scenes: dict[str, str]
) -> list[dict[str, str]]:
    # This is deliberately lexical: it cannot read pronouns or tell a handed-over
    # item from a merely observed one; bind the item, add a fact_effects move, or
    # allowlist a known item when the text is intentional.
    findings: list[dict[str, str]] = []

    def _phrase_pattern(value: object) -> re.Pattern[str] | None:
        phrase = str(value).strip()
        return re.compile(rf"\b{re.escape(phrase)}\b", re.I) if phrase else None

    def _forms(entity: dict[str, Any], *, include_scoped: bool = False) -> list[str]:
        values = [entity.get("name"), *(entity.get("aliases") or [])]
        if include_scoped:
            values.extend(entity.get("scoped_aliases") or [])
        return [str(value) for value in values if value]

    characters = [entity for entity in world.get("npcs", []) if isinstance(entity, dict)]
    protagonist = world.get("protagonist")
    if isinstance(protagonist, dict) and protagonist not in characters:
        characters.append(protagonist)

    fact_effects: dict[str, list[dict[str, Any]]] = {}
    for fact_id, effects in (world.get("fact_effects") or {}).items():
        if isinstance(effects, list):
            fact_effects[str(fact_id)] = [effect for effect in effects if isinstance(effect, dict)]
    for fact in world.get("facts", []):
        if not isinstance(fact, dict) or not fact.get("id"):
            continue
        effects = fact.get("on_assert") or []
        if isinstance(effects, list):
            fact_effects.setdefault(str(fact["id"]), []).extend(
                effect for effect in effects if isinstance(effect, dict)
            )

    for entry in knowledge.get("knowledge", []):
        delivery_text = entry.get("delivery_text") if isinstance(entry, dict) else None
        if not isinstance(delivery_text, str) or not delivery_text.strip():
            continue
        available_in_scenes = [str(scene_id) for scene_id in (entry.get("available_in_scenes") or [])]
        if not available_in_scenes:
            continue
        texts = [delivery_text]
        texts.extend(
            str(variant["text"])
            for variant in (entry.get("delivery_variants") or [])
            if isinstance(variant, dict) and str(variant.get("text", "")).strip()
        )
        scene_item_ids = {
            item_id for scene_id in available_in_scenes for item_id in _scene_item_ids(scenes.get(scene_id, ""))
        }
        listed_or_revealed = {
            str(item_id)
            for item_id in (
                *(entry.get("entity_ids") or []),
                *(entry.get("reach_entity_ids") or []),
                *((entry.get("relevance") or {}).get("entity_ids") or []),
            )
        }
        asserted_facts = {
            str(operation.get("fact_id"))
            for operation in (entry.get("establishes") or [])
            if isinstance(operation, dict) and operation.get("op") == "assert" and operation.get("fact_id")
        }

        for item in world.get("items", []):
            if not isinstance(item, dict) or item.get("fixed") is True:
                continue
            item_id = str(item.get("id", ""))
            if not item_id or item_id not in scene_item_ids:
                continue
            item_patterns = [
                pattern for pattern in (_phrase_pattern(form) for form in _forms(item, include_scoped=True)) if pattern
            ]
            character_forms = [
                (character, pattern)
                for character in characters
                for pattern in (_phrase_pattern(form) for form in _forms(character))
                if pattern
            ]
            character_name: str | None = None
            for text in texts:
                if not any(pattern.search(text) for pattern in item_patterns):
                    continue
                matches = [
                    (match.start(), character_index, character)
                    for character_index, (character, pattern) in enumerate(character_forms)
                    for match in [pattern.search(text)]
                    if match
                ]
                if matches:
                    character_name = str(min(matches, key=lambda value: (value[0], value[1]))[2].get("name", ""))
                    break
            if not character_name:
                continue

            has_fact_effect = any(
                effect.get("move") == item_id or effect.get("reveal") == item_id
                for fact_id in asserted_facts
                for effect in fact_effects.get(fact_id, [])
            )
            if item_id in listed_or_revealed or has_fact_effect:
                continue
            findings.append(
                _finding(
                    "delivery_names_unbound_item",
                    available_in_scenes[0],
                    f"Delivery of '{entry.get('id')}' names the {item.get('name')} with {character_name} "
                    "but the entry neither lists the item nor has a fact effect that moves it, "
                    "so the world never records what the text says happened to it.",
                )
            )
    return findings


def _compiled_audit_inputs(
    package: Any,
) -> tuple[str, dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any], str]:
    """Build the legacy-shaped lexical inputs used by the audit from a package."""

    scene_blocks: list[str] = []
    for scene in package.scenes:
        metadata = scene.metadata
        placements = {
            item_id: placement.model_dump(by_alias=True, exclude_none=True, exclude_defaults=True, mode="python")
            if hasattr(placement, "model_dump")
            else placement
            for item_id, placement in metadata.item_placements.items()
        }
        front_text = "\n".join(
            (
                f"scene_id: {metadata.scene_id}",
                f"participant_ids: [{', '.join(metadata.participant_ids)}]",
                f"item_ids: [{', '.join(metadata.item_ids)}]",
                "item_placements:",
                yaml.safe_dump(placements, sort_keys=False, allow_unicode=True, width=1000).rstrip(),
            )
        )
        front_text += f"\nentry_text: {json.dumps(metadata.entry_text, ensure_ascii=False)}"
        scene_blocks.append(
            f"## Scene {metadata.scene_id} — {metadata.scene_id}\n---\n{front_text}\n---\n{scene.prose}"
        )

    storylet_blocks: list[str] = []
    for storylet in sorted(package.storylets, key=lambda item: item.id):
        links = list(storylet.source_links)
        storylet_blocks.append(
            f"### {storylet.id} — {storylet.title}\n"
            f"**Source beats:** {', '.join(f'[{link}](plot.md#{link})' for link in links)}\n"
            "**Pacing window**\n"
            f"- earliest: `turn {storylet.earliest_turn}`\n"
            f"- latest: `turn {storylet.latest_turn}`\n"
        )

    routes = {
        "storylets": [
            {"id": route.id, "activation": {"pacing": {"earliest_turn": route.earliest_turn}}}
            for route in package.storylet_routes.storylets
        ]
    }
    return (
        "\n\n".join(scene_blocks),
        package.knowledge.model_dump(mode="json"),
        package.world.model_dump(mode="json"),
        package.pacing.model_dump(mode="json"),
        routes,
        "\n\n".join(storylet_blocks),
    )


def audit_package(root: Path) -> dict[str, Any]:
    """Return deterministic findings for every scene in *root*.

    The expected package files are ``plot.md``, ``knowledge.yaml``,
    ``world.yaml``, ``pacing.yaml``, ``storylets.md``, and
    ``storylet-routes.yaml``.  Missing optional structures simply produce no
    finding for that check, which keeps small fixture packages useful.
    """
    root = Path(root)
    from storygame.story_package.loader import StoryPackageError, load_story_package

    package = None
    if not (root / "plot.md").exists():
        try:
            package = load_story_package(root)
        except StoryPackageError:
            package = None
    compiled_storylets: str | None = None
    if package is not None:
        plot, knowledge, world, pacing, routes, compiled_storylets = _compiled_audit_inputs(package)
    else:
        plot = (root / "plot.md").read_text(encoding="utf-8")
        knowledge = _read_yaml(root / "knowledge.yaml")
        world = _read_yaml(root / "world.yaml")
        pacing = _read_yaml(root / "pacing.yaml")
        routes = _read_yaml(root / "storylet-routes.yaml")
    scenes = _plot_scenes(plot)
    findings: list[dict[str, str]] = []
    pacing_scene_ids = tuple(
        str(item.get("scene_id"))
        for item in pacing.get("scenes", [])
        if isinstance(item, dict) and item.get("scene_id")
    )
    scene_ids = pacing_scene_ids or tuple(scenes)

    # This is deliberately lexical: it catches bare owned things, but cannot
    # resolve pronouns, aliases, or ownership expressed outside the same unit.
    owned_items = _owned_items_with_ids(world)
    for scene_id, body in scenes.items():
        item_ids = _scene_item_ids(body)
        scene_owned_items = [(owner, thing) for item_id, owner, thing in owned_items if item_id in item_ids]
        for match in re.finditer(r"^\*\*Details:\*\*\s*(.*?)\s*$", body, re.MULTILINE):
            for detail in match.group(1).split(";"):
                findings.extend(_ambiguous_owned_item_findings(detail, scene_id, "Beat detail", scene_owned_items))
    for item in knowledge.get("knowledge", []):
        scene_id = (item.get("available_in_scenes") or [scene_ids[0]])[0]
        scene_owned_items = [
            (owner, thing)
            for item_id, owner, thing in owned_items
            if item_id in _scene_item_ids(scenes.get(scene_id, ""))
        ]
        for sentence in _SENTENCE_SPLIT.split(str(item.get("statement", ""))):
            findings.extend(
                _ambiguous_owned_item_findings(sentence, scene_id, "Knowledge statement", scene_owned_items)
            )
    for frame in knowledge.get("scene_frames", []):
        scene_id = str(frame.get("scene_id"))
        scene_owned_items = [
            (owner, thing)
            for item_id, owner, thing in owned_items
            if item_id in _scene_item_ids(scenes.get(scene_id, ""))
        ]
        for sentence in _SENTENCE_SPLIT.split(str(frame.get("situation", ""))):
            findings.extend(_ambiguous_owned_item_findings(sentence, scene_id, "Scene frame", scene_owned_items))

    plot_words = _words(plot)
    for item in knowledge.get("knowledge", []):
        text = str(item.get("statement", ""))
        unknown = sorted(_concrete_unknowns(text, plot_words))
        if unknown:
            scene_id = (item.get("available_in_scenes") or [scene_ids[0]])[0]
            findings.append(
                _finding(
                    "unattested_detail",
                    scene_id,
                    f"Knowledge {item.get('id')} adds '{unknown[0]}', absent from plot.md.",
                )
            )
    for frame in knowledge.get("scene_frames", []):
        unknown = sorted(_concrete_unknowns(str(frame.get("situation", "")), plot_words))
        if unknown:
            findings.append(
                _finding(
                    "unattested_detail",
                    str(frame.get("scene_id")),
                    f"Scene frame adds '{unknown[0]}', absent from plot.md.",
                )
            )

    world_entities = {
        str(entity.get("id")): entity
        for entity in [*world.get("items", []), *world.get("npcs", [])]
        if isinstance(entity, dict) and entity.get("id")
    }
    findings.extend(delivery_names_unbound_item(knowledge, world, scenes))
    for item in knowledge.get("knowledge", []):
        delivery_text = str(item.get("delivery_text", "")).strip()
        reach_entity_ids = item.get("reach_entity_ids") or []
        available_in_scenes = item.get("available_in_scenes") or []
        if not delivery_text or not reach_entity_ids or not available_in_scenes:
            continue
        scene_id = str(available_in_scenes[0])
        placements = _scene_item_placements(scenes.get(scene_id, ""))
        given: set[str] = set()
        for entity_id in reach_entity_ids:
            entity = world_entities.get(str(entity_id))
            if not entity:
                continue
            given.update(_delivery_words(str(entity.get("name", ""))))
            placement = placements.get(str(entity_id))
            if isinstance(placement, dict) and placement.get("text"):
                given.update(_delivery_words(str(placement["text"])))
        if not given:
            continue
        for sentence in _SENTENCE_SPLIT.split(delivery_text):
            sentence = sentence.strip()
            words = _delivery_words(sentence)
            if len(words) >= 4 and sum(word in given for word in words) / len(words) >= 0.6:
                findings.append(
                    _finding(
                        "delivery_restates_scene",
                        scene_id,
                        f"Delivery of '{item.get('id')}' restates the scene: '{sentence}'",
                    )
                )

    if package is not None:
        scene_order = {scene.metadata.scene_id: index for index, scene in enumerate(package.scenes)}
        entity_terms = {
            re.sub(r"\s+", " ", term.casefold()).strip()
            for entity in [*package.world.npcs, *package.world.locations, *package.world.items]
            for term in (entity.name, *entity.aliases, *entity.scoped_aliases)
        }
        for term, owner_ids in package.knowledge_indexes.leak_term_to_knowledge.items():
            normalized_term = re.sub(r"\s+", " ", term.casefold()).strip()
            if len(normalized_term.split()) <= 1 or normalized_term in entity_terms:
                continue
            owners = [package.knowledge_indexes.by_id[owner_id] for owner_id in owner_ids]
            owner_first_scenes = [
                min(scene_order[scene_id] for scene_id in owner.available_in_scenes) for owner in owners
            ]
            earliest_owner_scene = min(owner_first_scenes)
            term_pattern = re.compile(rf"\b{re.escape(normalized_term)}\b")
            for entry in package.knowledge.knowledge:
                if not entry.audience.player_visible or entry.id in owner_ids:
                    continue
                entry_first_scene = min(scene_order[scene_id] for scene_id in entry.available_in_scenes)
                if entry_first_scene >= earliest_owner_scene:
                    continue
                if any(
                    term_pattern.search(re.sub(r"\s+", " ", text.casefold()).strip())
                    for text in (entry.statement, entry.delivery_text or "")
                ):
                    findings.append(
                        _finding(
                            "earlier_scene_uses_later_owned_term",
                            min(entry.available_in_scenes, key=scene_order.__getitem__),
                            f"Term '{term}' appears in earlier entry '{entry.id}' and is owned by "
                            f"{', '.join(owner_ids)}.",
                        )
                    )

    for frame in knowledge.get("scene_frames", []):
        scene_id = str(frame.get("scene_id"))
        situation = str(frame.get("situation", ""))
        beat_text = scenes.get(scene_id, "")
        for entity in re.findall(
            r"\b(?:phone|laptop|work bag|chair|door|drawer|card|bench|terminal|archive|relay)\b", situation.casefold()
        ):
            frame_states = {
                state for state in _STATE_WORDS if re.search(rf"\b{re.escape(state)}\b", situation.casefold())
            }
            beat_states = {
                state for state in _STATE_WORDS if re.search(rf"\b{re.escape(state)}\b", beat_text.casefold())
            }
            if not frame_states:
                continue
            relevant = set().union(*(_STATE_WORDS[state] for state in frame_states))
            if not (beat_states & relevant):
                state = sorted(frame_states)[0]
                findings.append(
                    _finding(
                        "frame_beat_conflict",
                        scene_id,
                        f"Frame says the {entity} is '{state}', but scene beats do not state that physical state.",
                    )
                )
                break

    entities = [*world.get("npcs", []), *world.get("locations", []), *world.get("items", [])]
    for scene_id, body in scenes.items():
        metadata = re.search(r"participant_ids:\s*\[([^]]*)\]", body)
        participants = re.findall(r"[a-z][a-z0-9_]*", metadata.group(1)) if metadata else []
        for participant in participants:
            entity = next((item for item in entities if item.get("id") == participant), None)
            if not entity:
                continue
            names = [str(entity.get("name", "")), *map(str, entity.get("aliases", []))]
            if participant == world.get("protagonist_id"):
                continue
            authored_presence = any(
                re.search(
                    rf"\b{re.escape(name)}\b[^.\n]{{0,80}}\b(?:arrive|enter|find|follow|help|meet|say|save|speak|stop|tell|watch|work)\w*\b",
                    body,
                    re.I,
                )
                for name in names
                if name
            )
            if authored_presence:
                continue
            if any(
                re.search(
                    rf"(?:{re.escape(name)})[^.\n]{{0,70}}(?:missing|gone|absent|disappeared|not present)", body, re.I
                )
                for name in names
                if name
            ):
                findings.append(
                    _finding(
                        "absent_speaker",
                        scene_id,
                        f"Participant '{participant}' is missing and cannot be offered as a present speaker.",
                    )
                )
            elif re.search(
                r"through recordings and evidence|only through .* possessions|prior presence", body, re.I
            ) and participant != world.get("protagonist_id"):
                findings.append(
                    _finding(
                        "absent_speaker",
                        scene_id,
                        f"Participant '{participant}' appears only through evidence, not as a present speaker.",
                    )
                )

    if compiled_storylets is not None:
        links = _source_links(compiled_storylets)
    else:
        links = (
            _source_links((root / "storylets.md").read_text(encoding="utf-8"))
            if (root / "storylets.md").exists()
            else {}
        )
    route_windows = {
        item.get("id"): item.get("activation", {}).get("pacing", {}) for item in routes.get("storylets", [])
    }
    beat_sources: dict[str, list[tuple[str, int]]] = {}
    for storylet_id, values in links.items():
        earliest = int(route_windows.get(storylet_id, {}).get("earliest_turn", values[0][1] if values else 0))
        for anchor, _ in values:
            beat_sources.setdefault(anchor, []).append((storylet_id, earliest))
    for beat, sources in beat_sources.items():
        earliest = min(turn for _, turn in sources)
        latest = max(turn for _, turn in sources)
        if earliest < latest:
            scene_id = next(
                (sid for sid in scene_ids if f"scene-{sid.lower()}" in beat),
                beat.split("-")[0].upper() if beat else scene_ids[0],
            )
            findings.append(
                _finding(
                    "beat_overprojection",
                    scene_id,
                    f"Beat '{beat}' projects at turn {earliest}; its later reveal is not earnable until turn {latest}.",
                )
            )

    runtime = root.parent.parent.parent / "storygame" / "runtime" / "cloudflare.py"
    if not runtime.exists() and package is not None:
        runtime = Path(__file__).resolve().parent / "runtime" / "cloudflare.py"
    runtime_text = runtime.read_text(encoding="utf-8") if runtime.exists() else ""
    for scene_id, body in scenes.items():
        entry = re.search(r"entry_text:\s*(['\"])(.*?)\1", body, re.DOTALL)
        if entry and (entry.group(2).endswith("\\n") or entry.group(2).endswith(" ")):
            findings.append(_finding("prompt_hygiene", scene_id, "entry_text ends with stray whitespace."))
        if "You must also tell it:" in runtime_text:
            findings.append(
                _finding("prompt_hygiene", scene_id, "Prompt contains the garbled clause 'You must also tell it:'.")
            )
        estimate = len(body) + sum(
            len(str(item)) for item in knowledge.get("knowledge", []) if scene_id in item.get("available_in_scenes", [])
        )
        if estimate > 12000:
            findings.append(
                _finding(
                    "prompt_hygiene",
                    scene_id,
                    f"Estimated turn payload is {estimate} characters, exceeding the 12000-character budget.",
                )
            )
    if len(runtime_text) > 18000:
        findings.append(
            _finding(
                "prompt_hygiene", "package", "Prompt boilerplate is oversized at more than 18000 source characters."
            )
        )

    handoff = {item.get("scene_id"): item.get("handoff_after_turns", 0) for item in pacing.get("scenes", [])}
    for scene_id, body in scenes.items():
        beats = len(re.findall(rf"^### Scene {re.escape(scene_id)}\.\d+\b", body, re.MULTILINE))
        if scene_id in handoff and handoff[scene_id] < beats:
            findings.append(
                _finding(
                    "beats_without_turns",
                    scene_id,
                    f"Scene has {beats} beats but only {handoff[scene_id]} handoff turns.",
                )
            )
    return {"scenes": list(scene_ids), "findings": findings}


def _markdown(report: dict[str, Any]) -> str:
    findings = report["findings"]
    lines = ["# Story package audit", "", f"**Findings:** {len(findings)}", ""]
    for scene_id in report["scenes"]:
        lines.extend([f"## Scene {scene_id}", ""])
        scene_findings = [item for item in findings if item["scene_id"] == scene_id]
        lines.extend([f"- **{item['check']}** — {item['detail']}" for item in scene_findings] or ["No findings."])
        lines.append("")
    package_findings = [item for item in findings if item["scene_id"] not in report["scenes"]]
    if package_findings:
        lines.extend(["## Package", ""])
        lines.extend(f"- **{item['check']}** — {item['detail']}" for item in package_findings)
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit a freytag-forge story package.")
    parser.add_argument("package_root", type=Path)
    parser.add_argument("--markdown", type=Path)
    args = parser.parse_args()
    report = audit_package(args.package_root)
    if args.markdown:
        args.markdown.write_text(_markdown(report), encoding="utf-8")
    else:
        print(json.dumps(report, indent=2))
    return int(bool(report["findings"]))


if __name__ == "__main__":
    raise SystemExit(main())
