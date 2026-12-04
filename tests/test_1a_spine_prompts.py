def test_research_fragments_then_files_can_both_be_earned() -> None:
    from pathlib import Path

    from storygame.runtime.facts import Fact
    from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE, explain_reveal
    from storygame.runtime.state import RuntimeState
    from storygame.runtime.world_model import world_for
    from storygame.story_package.loader import load_story_package

    package = load_story_package(Path("data/stories/continuity-initiative"))
    for item_id in ("k_sl_1a_d_r1", "k_sl_1a_b_r1"):
        state = RuntimeState.bootstrap(package)
        state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
        state.facts.assert_fact(Fact(predicate="friend_warning_known", subject="story", value="true"))
        state.active_event_ids.update({"SL-1A-D", "SL-1A-B"})
        world = world_for(package, state.facts)
        assert world.move("player_laptop", "truck_passenger_seat").ok
        assert world.move("player", "truck_driver_seat").ok
        item = package.knowledge_indexes.by_id[item_id]
        eligibility = explain_reveal(state, PLAYER_AUDIENCE, item)
        assert eligibility.eligible, eligibility
        state.fired_event_ids.add(item.source.storylet_id)
        for effect in item.establishes:
            assert effect.op == "assert"
            state.facts.assert_fact(Fact(predicate=effect.fact_id, subject="story", value="true"))
