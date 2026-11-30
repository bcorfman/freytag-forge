"""Prevent commands from narrating movement of fixed things."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from storygame.runtime.engine_text import (
    fixed_article_name as _fixed_article_name,
)
from storygame.runtime.engine_text import fixed_refusal_text as fixed_refusal_text
from storygame.runtime.engine_text import (
    protagonist_name as _protagonist_name,
)
from storygame.runtime.seating import _command_names_thing


@dataclass(frozen=True)
class FixedRefusalResult:
    command: str
    steps: tuple[str, ...]
    asked: bool
    issues: tuple[str, ...]
    refused: tuple[str, ...]


def refuse_fixed_move(
    world,
    package,
    player_input: str,
    relocates_thing: Callable[[str, str], bool | None],
    *,
    in_scope: Callable[[str], bool] | None = None,
) -> FixedRefusalResult:
    item_ids = tuple(item.id for item in package.world.items)
    fixed_ids = {item.id for item in package.world.items if item.fixed}
    scope_ids = {item_id for item_id in item_ids if in_scope(item_id)} if in_scope is not None else None
    candidates = world.fixed_visible_items(item_ids, package.protagonist_id, fixed_ids, scope_ids)

    asked = False
    issues: list[str] = []
    steps: list[str] = []
    refused: list[str] = []
    for item_id in sorted(candidates):
        if not _command_names_thing(player_input, world.names(item_id)):
            continue
        name = world.name(item_id)
        answer = relocates_thing(player_input, name)
        asked = True
        if answer is None:
            issues.append(f"fixed move question unanswered for '{name}'")
            continue
        if answer:
            steps.append(
                f"{_protagonist_name(package)} tried to move {_fixed_article_name(name)}. "
                "It is fixed in place and did not move."
            )
            refused.append(name)

    return FixedRefusalResult(
        " ".join((*steps, player_input)) if steps else player_input, tuple(steps), asked, tuple(issues), tuple(refused)
    )
