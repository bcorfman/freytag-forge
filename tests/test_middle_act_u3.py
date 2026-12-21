from pathlib import Path

from storygame.story_package.loader import load_story_package

PACKAGE = load_story_package(Path(__file__).parents[1] / "data/stories/continuity-initiative")


def _scene(scene_id: str):
    return next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == scene_id)


def _asserted_facts(storylet) -> set[str]:
    return {
        operation.fact_id
        for realization in storylet.realizations
        for operation in realization.operations
        if operation.op == "assert" and operation.value is True
    }


def test_u3_transfer_stair_door_is_fixed_and_notched():
    """The fixed transfer stair door is in 2C and identifies its notched lock."""
    door = next((item for item in PACKAGE.world.items if item.id == "transfer_stair_door"), None)
    assert door is not None
    assert door.fixed is True

    scene = _scene("2C")
    assert "transfer_stair_door" in scene.metadata.item_ids
    placement = scene.metadata.item_placements.get("transfer_stair_door")
    assert placement is not None
    description = f"{door.description or ''} {placement.text or ''}".casefold()
    assert "notch" in description


def test_u3_route_clue_moves_to_the_stair_scenes():
    """The transit token is absent from 2A and available in both stair scenes."""
    assert "route_clue" not in _scene("2A").metadata.item_ids
    assert "route_clue" in _scene("2C").metadata.item_ids
    assert "route_clue" in _scene("3A").metadata.item_ids


def test_u3_door_storylets_commit_opened_and_forced_facts():
    """2C has separate outcomes for opening the door and forcing it open."""
    storylets = [storylet for storylet in PACKAGE.storylet_routes.storylets if storylet.scene_id == "2C"]
    committed = [_asserted_facts(storylet) for storylet in storylets]
    assert any("transfer_door_opened" in facts for facts in committed)
    assert any("transfer_door_forced" in facts for facts in committed)


def test_u3_stair_bridges_follow_either_door_result():
    """2C reaches the transfer stairs from either the opened or forced door fact."""
    bridges = [bridge for bridge in PACKAGE.storylet_routes.bridge_events if bridge.scene_id == "2C"]
    assert any(
        "transfer_stairs_reached" in {operation.fact_id for operation in bridge.operations}
        and "transfer_door_opened" in bridge.activation.all_facts_true
        for bridge in bridges
    )
    assert any(
        "transfer_stairs_reached" in {operation.fact_id for operation in bridge.operations}
        and "transfer_door_forced" in bridge.activation.all_facts_true
        for bridge in bridges
    )


def test_u3_2c_exit_requires_plan_and_stairs():
    """The 2C-to-3A exit requires both the combined plan and reached stairs."""
    transition = next((item for item in PACKAGE.pacing.transitions if item.id == "t_2c_3a"), None)
    assert transition is not None
    required_facts = {trigger.fact_id for trigger in transition.triggers if trigger.equals is True}
    assert {"combined_broadcast_rescue_plan_known", "transfer_stairs_reached"} <= required_facts


def test_u3_purge_recovery_forces_the_transfer_door():
    """The 2C purge recovery commits the forced-door fallback fact."""
    recovery = next(
        (storylet for storylet in PACKAGE.storylet_routes.storylets if storylet.id.casefold() == "sl_2c_e"),
        None,
    )
    assert recovery is not None
    assert "transfer_door_forced" in _asserted_facts(recovery)


def test_u3_3a_entry_reads_forced_transfer_door():
    """3A has an entry addition conditioned on the forced transfer door fact."""
    entry_variants = _scene("3A").metadata.entry_variants
    assert any("transfer_door_forced" in variant.requires for variant in entry_variants)
