"""Implicit seating actions for seated-use items."""

from __future__ import annotations

import re
from collections.abc import Callable, Collection
from dataclasses import dataclass

from storygame.runtime.engine_text import protagonist_name as _protagonist_name


@dataclass(frozen=True)
class SeatingResult:
    command: str
    steps: tuple[str, ...]
    asked: bool
    issues: tuple[str, ...]
    command_consumed: bool = False
    notice_steps: tuple[str, ...] = ()
    vehicle_id: str | None = None
    already_aboard: bool = False


def _command_names_thing(command: str, names: tuple[str, ...]) -> bool:
    command = command.replace("’", "'").casefold()
    for name in names:
        normalized_name = name.replace("’", "'").casefold().strip()
        if re.search(rf"(?<!\w){re.escape(normalized_name)}(?!\w)", command):
            return True
        possessive = re.fullmatch(r"\w+'s\s+(.+)", normalized_name)
        if possessive and re.search(rf"(?<!\w){re.escape(possessive.group(1))}(?!\w)", command):
            return True
    return False


def _sitting_candidate(world, package, item_id: str, player_input: str, reachable_area_ids: Collection[str] | None):
    protagonist = package.protagonist_id
    protagonist_area = world.area(protagonist)
    item_area = world.area(item_id)
    if not world.is_visible(item_id):
        return None
    if reachable_area_ids is None:
        if protagonist_area is None or item_area != protagonist_area:
            return None
    elif item_area != protagonist_area and item_area not in reachable_area_ids:
        return None
    if not _command_names_thing(player_input, world.names(item_id)):
        return None
    return world.seat_to_sit_at(item_id, protagonist)


def seat_before_use(world, package, player_input: str, uses_thing: Callable[[str, str], bool | None]) -> SeatingResult:
    protagonist = package.protagonist_id
    items = {item.id: item for item in package.world.items}
    current_seat = world.current_seat(protagonist)

    protagonist_area = world.area(protagonist)
    seats = sorted(
        item.id
        for item in package.world.items
        if item.seat_for
        and world.is_visible(item.id)
        and protagonist_area is not None
        and world.area(item.id) is not None
        and protagonist_area == world.area(item.id)
    )
    if not seats and not current_seat:
        return SeatingResult(player_input, (), False, ())
    candidates = sorted(
        item.id
        for item in package.world.items
        if item.use_seated
        and world.is_visible(item.id)
        and (world.together(protagonist, item.id) or world.holder(item.id) == protagonist)
    )
    if not candidates:
        return SeatingResult(player_input, (), False, ())

    asked = False
    issues: list[str] = []
    for item_id in candidates:
        if not _command_names_thing(player_input, world.names(item_id)):
            continue
        answer = uses_thing(player_input, world.name(item_id))
        asked = True
        if answer is None:
            issues.append(f"seating question unanswered for '{world.name(item_id)}'")
        if answer is True:
            steps: list[str] = []
            if current_seat:
                seat = current_seat
            else:
                item_place = world.parent(item_id)
                protagonist_place = world.parent(protagonist)
                preferred_places = set()
                for place in (item_place, protagonist_place):
                    if place:
                        preferred_places.update((place, *world.chain(place)))
                preferred = [candidate for candidate in seats if items[candidate].seat_for in preferred_places]
                seat = (preferred or seats)[0]
                enter_pole = world.declared_enter_pole(seat)
                if enter_pole and enter_pole not in world.axis_values(seat).values():
                    world.set_axis(seat, enter_pole)
                    steps.append(items[seat].right_text)
                if world.parent(protagonist) != seat:
                    result = world.move(protagonist, seat)
                    if not result.ok:
                        issues.append(f"could not move protagonist into '{world.name(seat)}': {result.reason}")
                    else:
                        steps.append(items[seat].enter_text)
            item = items[item_id]
            parent = world.parent(item_id)
            used_in_place = parent and parent == items[seat].seat_for and world.is_a(parent, "supporter")
            if item.take_text and world.holder(item_id) != protagonist and not used_in_place:
                result = world.move(item_id, protagonist)
                if not result.ok:
                    issues.append(f"could not move '{world.name(item_id)}' to protagonist: {result.reason}")
                else:
                    steps.append(item.take_text)
            return SeatingResult(" ".join((*steps, player_input)), tuple(steps), asked, tuple(issues))
    return SeatingResult(player_input, (), asked, tuple(issues))


def sit_at_thing(
    world,
    package,
    player_input: str,
    sits_at: Callable[[str, str], bool | None],
    reachable_area_ids: Collection[str] | None = None,
) -> SeatingResult:
    protagonist = package.protagonist_id
    if world.current_seat(protagonist) is not None:
        return SeatingResult(player_input, (), False, ())

    items = {item.id: item for item in package.world.items}
    candidates = []
    for item_id in sorted(items):
        seat = _sitting_candidate(world, package, item_id, player_input, reachable_area_ids)
        if seat is not None:
            candidates.append((item_id, seat))

    asked = False
    issues: list[str] = []
    for item_id, seat in candidates:
        answer = sits_at(player_input, world.name(item_id))
        asked = True
        if answer is None:
            issues.append(f"sitting question unanswered for '{world.name(item_id)}'")
            continue
        if answer is False:
            continue

        steps: list[str] = []
        enter_pole = world.declared_enter_pole(seat)
        if enter_pole and enter_pole not in world.axis_values(seat).values():
            world.set_axis(seat, enter_pole)
            steps.append(items[seat].right_text)
        result = world.move(protagonist, seat)
        if not result.ok:
            issues.append(f"could not move protagonist into '{world.name(seat)}': {result.reason}")
            return SeatingResult(player_input, (), asked, tuple(issues))
        steps.append(items[seat].enter_text)
        return SeatingResult(" ".join((*steps, player_input)), tuple(steps), asked, tuple(issues))
    return SeatingResult(player_input, (), asked, tuple(issues))


def board_vehicle(
    world,
    package,
    player_input: str,
    boards_vehicle: Callable[[str, str], bool | None],
    only_boards_vehicle: Callable[[str, str], bool | None] | None = None,
    *,
    already_aboard_only: bool = False,
) -> SeatingResult:
    protagonist = package.protagonist_id
    items = {item.id: item for item in package.world.items}
    parent = world.parent(protagonist)
    aboard_vehicle = world.vehicle_aboard(protagonist)
    seated_vehicle = (
        aboard_vehicle
        if aboard_vehicle is not None
        and (not world.vehicle_seats(aboard_vehicle) or world.current_seat(protagonist) is not None)
        else None
    )
    visible_vehicles = [
        (item.id, world.vehicle_seats(item.id))
        for item in package.world.items
        if world.is_a(item.id, "vehicle") and world.is_visible(item.id)
    ]
    candidates = []
    for item_id, seats in visible_vehicles:
        if not seats:
            continue
        if seated_vehicle == item_id:
            continue
        candidates.append((item_id, seats))

    asked = False
    issues: list[str] = []
    names_vehicle = any(
        _command_names_thing(player_input, world.names(vehicle_id)) for vehicle_id, _ in visible_vehicles
    )
    if already_aboard_only and not (
        seated_vehicle and any(vehicle_id == seated_vehicle for vehicle_id, _ in visible_vehicles)
    ):
        return SeatingResult(player_input, (), False, ())
    if seated_vehicle and any(vehicle_id == seated_vehicle for vehicle_id, _ in visible_vehicles):
        names_seated_vehicle = _command_names_thing(player_input, world.names(seated_vehicle))
        if names_seated_vehicle or not names_vehicle:
            answer = boards_vehicle(player_input, world.name(seated_vehicle))
            asked = True
            if answer is None:
                issues.append(f"boarding question unanswered for '{world.name(seated_vehicle)}'")
            elif answer is True:
                command_consumed = (
                    only_boards_vehicle(player_input, world.name(seated_vehicle)) is True
                    if only_boards_vehicle is not None
                    else False
                )
                if command_consumed:
                    step = f"{_protagonist_name(package)} is already in the {world.name(parent)}."
                    return SeatingResult(
                        step,
                        (step,),
                        asked,
                        tuple(issues),
                        True,
                        vehicle_id=seated_vehicle,
                        already_aboard=True,
                    )
            return SeatingResult(player_input, (), asked, tuple(issues))

    if already_aboard_only:
        return SeatingResult(player_input, (), asked, tuple(issues))

    named_candidates = [
        candidate for candidate in sorted(candidates) if _command_names_thing(player_input, world.names(candidate[0]))
    ]
    if names_vehicle:
        candidates_to_ask = named_candidates
    else:
        protagonist_area = world.area(protagonist)
        contextual_candidates = [
            candidate
            for candidate in sorted(candidates)
            if protagonist_area is not None and world.area(candidate[0]) == protagonist_area
        ]
        candidates_to_ask = contextual_candidates if len(contextual_candidates) == 1 else []

    for vehicle_id, seats in candidates_to_ask:
        answer = boards_vehicle(player_input, world.name(vehicle_id))
        asked = True
        if answer is None:
            issues.append(f"boarding question unanswered for '{world.name(vehicle_id)}'")
            continue
        if answer is False:
            continue
        command_consumed = (
            only_boards_vehicle(player_input, world.name(vehicle_id)) is True
            if only_boards_vehicle is not None
            else False
        )
        taken_seat = seats[0]
        seat = world.seat_destination(protagonist, taken_seat)
        if seat is None or world.vehicle_aboard(seat) != vehicle_id:
            issues.append(f"could not board '{world.name(vehicle_id)}': no seat is available")
            return SeatingResult(player_input, (), asked, tuple(issues))
        result = world.move(protagonist, seat)
        if not result.ok:
            issues.append(f"could not move protagonist into '{world.name(seat)}': {result.reason}")
            return SeatingResult(player_input, (), asked, tuple(issues))
        steps = []
        if items[seat].enter_text:
            steps.append(items[seat].enter_text)
        notice_steps = []
        for item_id in sorted(items):
            item = items[item_id]
            if (
                item_id != protagonist
                and world.is_visible(item_id)
                and world.holder(item_id) != protagonist
                and item.notice_text
                and vehicle_id in world.chain(item_id)
            ):
                steps.append(item.notice_text)
                notice_steps.append(item.notice_text)
        command = " ".join(steps) if command_consumed else " ".join((*steps, player_input))
        return SeatingResult(
            command,
            tuple(steps),
            asked,
            tuple(issues),
            command_consumed,
            tuple(notice_steps),
            vehicle_id=vehicle_id,
        )
    return SeatingResult(player_input, (), asked, tuple(issues))


def stand_before_leave(
    world, package, player_input: str, needs_to_stand: Callable[[str, str, tuple[str, ...]], bool | None]
) -> SeatingResult:
    protagonist = package.protagonist_id
    seat = world.current_seat(protagonist)
    if not seat:
        return SeatingResult(player_input, (), False, ())
    within_reach = tuple(world.name(entity_id) for entity_id in world.reachable_from_seat(seat, protagonist))
    answer = needs_to_stand(player_input, world.name(seat), within_reach)
    if answer is None:
        return SeatingResult(player_input, (), True, (f"standing question unanswered for '{world.name(seat)}'",))
    if answer is False:
        return SeatingResult(player_input, (), True, ())
    result = world.move(protagonist, world.area(seat))
    if not result.ok:
        return SeatingResult(player_input, (), True, (result.reason,))
    step = next((item.leave_text for item in package.world.items if item.id == seat), "")
    if not step:
        anchor = world.seat_anchor(seat)
        step = next((item.leave_text for item in package.world.items if item.seat_for == anchor), "")
    if not step:
        return SeatingResult(player_input, (), True, ())
    return SeatingResult(f"{step} {player_input}", (step,), True, ())
