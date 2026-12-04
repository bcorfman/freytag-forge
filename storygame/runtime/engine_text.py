"""Small text helpers shared by the runtime engine."""

from __future__ import annotations

from storygame.runtime.character_names import short_name
from storygame.runtime.world_model import display_name, world_for


def protagonist_name(package) -> str:
    protagonist = next((npc for npc in package.world.npcs if npc.id == package.protagonist_id), None)
    if protagonist is None:
        return package.protagonist_id
    return short_name(protagonist)


def draft_name(state, entity_id: str, world=None) -> str:
    """Return a draft-facing name while preserving undisclosed labels."""
    if world is None:
        world = world_for(state.package, state.facts)
    shown = display_name(state.package, state.facts, world, entity_id)
    if world.is_a(entity_id, "character") and shown == world.name(entity_id):
        return world.everyday_name(entity_id)
    return shown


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


def fixed_actor_name(state, actor_id: str, *, capitalize: bool = True) -> str:
    world = world_for(state.package, state.facts)
    if actor_id == state.package.world.protagonist_id:
        return protagonist_name(state.package)
    shown = display_name(state.package, state.facts, world, actor_id)
    if shown == world.name(actor_id):
        npc = next((npc for npc in state.package.world.npcs if npc.id == actor_id), None)
        if npc is not None:
            shown = short_name(npc)
    if shown and shown[0].islower():
        first = shown.split(maxsplit=1)[0]
        if first.casefold() not in {"a", "an", "the"}:
            shown = f"the {shown}"
        if capitalize:
            shown = shown[0].upper() + shown[1:]
    return shown


def fixed_refusal_text(
    package,
    names: tuple[str, ...],
    other_action: bool | None = False,
    *,
    actor_name: str | None = None,
    group_verb: bool = False,
) -> str:
    things = " and ".join(fixed_article_name(name) for name in names)
    actor = protagonist_name(package) if actor_name is None else actor_name
    verb = "try" if group_verb else "tries"
    if len(names) == 1:
        text = f"{actor} {verb} to move {things}, but it is fixed in place and does not budge."
    else:
        text = f"{actor} {verb} to move {things}, but they are fixed in place and do not budge."
    if other_action is not False:
        text += " Nothing else in that command was done. Say what you want to do next."
    return text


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
