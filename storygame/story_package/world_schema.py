"""Conversion of authored world data to the worldkeeper schema."""

from storygame.story_package.models import WorldSource


def _axis_data(axes):
    return [
        {
            "poles": list(axis),
            "aliases": {alias: pole for pole, aliases in axis.items() for alias in aliases},
            "initial": next(iter(axis)),
        }
        for axis in axes
    ]


def world_source_schema_data(world: WorldSource) -> dict:
    entities = []
    kinds = [
        {
            "id": kind.id,
            "is": list(kind.is_),
            "enterable": kind.enterable,
            **({"fixed": kind.fixed} if kind.fixed is not None else {}),
        }
        for kind in world.kinds
    ]
    for entity in world.locations:
        entities.append(
            {
                "id": entity.id,
                "name": entity.name,
                "aliases": list(entity.aliases),
                "kind": "area",
                "parent": entity.parent,
                "owner": entity.owner,
                "room_kind": entity.room_kind,
                "background_remove": list(entity.background_remove),
            }
        )
    for entity in world.npcs:
        npc_data = {"id": entity.id, "name": entity.name, "aliases": list(entity.aliases), "kind": "character"}
        if entity.axes:
            npc_data["axes"] = _axis_data(entity.axes)
        entities.append(npc_data)
    for entity in world.groups:
        entities.append({"id": entity.id, "name": entity.name, "aliases": list(entity.aliases), "kind": "group"})
    for item in world.items:
        item_data = {
            "id": item.id,
            "name": item.name,
            "aliases": list(item.aliases),
            "kind": item.kind,
            "openable": item.openable,
            "open": item.open,
            "hidden": item.hidden,
            "contents": list(item.contents),
            "owner": item.owner,
            **({"description": item.description} if item.description is not None else {}),
        }
        if item.enterable is not None:
            item_data["enterable"] = item.enterable
        if item.enter_pole is not None:
            item_data["enter_pole"] = item.enter_pole
        if item.seat_for is not None:
            item_data["seat_for"] = item.seat_for
        if item.opens:
            item_data["opens"] = list(item.opens)
        if item.positions:
            item_data["positions"] = list(item.positions)
        if item.view:
            item_data["view"] = [
                {
                    "from": view.from_,
                    **(
                        {
                            "blocked_by": {
                                "axis": view.blocked_by.axis,
                                "pole": view.blocked_by.pole,
                            }
                        }
                        if view.blocked_by is not None
                        else {}
                    ),
                }
                for view in item.view
            ]
        if item.contents_complete:
            item_data["contents_complete"] = True
        if item.axes:
            item_data["axes"] = _axis_data(item.axes)
        if item.fixed is not None:
            item_data["fixed"] = item.fixed
        entities.append(item_data)
    return {"kinds": kinds, "entities": entities}
