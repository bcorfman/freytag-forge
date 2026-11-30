"""Small text helpers shared by the runtime engine."""

from __future__ import annotations

from storygame.runtime.character_names import short_name


def protagonist_name(package) -> str:
    protagonist = next((npc for npc in package.world.npcs if npc.id == package.protagonist_id), None)
    if protagonist is None:
        return package.protagonist_id
    return short_name(protagonist)


def with_article(name: str) -> str:
    if "'s " in name:
        return name
    if len(name) > 1 and name[0].isupper() and name[1].islower():
        name = name[0].lower() + name[1:]
    return f"the {name}"


def fixed_article_name(name: str) -> str:
    if name[0].islower():
        return f"the {name}"
    return with_article(name)


def _render_option(name: str) -> str:
    if name and name[0].islower():
        return fixed_article_name(name)
    if "'s " in name:
        return fixed_article_name(name)
    return name


def clarification_text(clarification) -> str:
    """Render the fixed Inform-style question without asking the narrator."""

    rendered = tuple(_render_option(name) for _entity_id, name in clarification.options)
    choices = " or ".join(rendered) if len(rendered) == 2 else ", ".join(rendered[:-1]) + f", or {rendered[-1]}"
    return f"Do you mean {choices}?"
