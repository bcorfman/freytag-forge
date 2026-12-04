from pathlib import Path

from storygame.runtime.draft_names import NameBinding, bind_name, known_ids, new_name_available
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from storygame.story_package.models import Audience
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
LIGHTHOUSE = load_story_package(Path("tests/fixtures/stories/lighthouse-keeper"))


def state_for(package=PACKAGE):
    return RuntimeState.bootstrap(package)


def test_unavailable_results_are_equal_and_refs_are_explicit():
    state = state_for()
    assert bind_name(state, "unknown") == bind_name(state, "hidden") == bind_name(state, "")
    assert bind_name(state, "new1") == bind_name(state, "new1", refs=())
    assert bind_name(state, "new1", refs=("new1",)).status == "new_ref"


def test_known_ids_are_not_every_world_entity_and_lighthouse_binds_protagonist():
    state = state_for()
    ids = known_ids(state)
    assert state.package.world.protagonist_id in ids
    assert "regional_facility" not in ids
    lighthouse = state_for(LIGHTHOUSE)
    assert bind_name(lighthouse, "Ada Lovell").status == "bound"


def test_bind_name_does_not_bind_unknown_or_hidden_or_ambiguous_names():
    state = state_for()
    world = world_for(state.package, state.facts)
    assert world.place("park_bench", "kitchen").ok
    assert world.place("picnic_blanket", "kitchen").ok
    state.facts.assert_fact(Fact(predicate="wk_hidden", subject="park_bench", value="true"))
    for entity_id in ("coin_a", "coin_b"):
        state.facts.assert_fact(Fact(predicate="wk_kind", subject=entity_id, value="thing"))
        state.facts.assert_fact(Fact(predicate="wk_name", subject=entity_id, value="coin"))
    assert bind_name(state, "Regional facility").status == "unavailable"
    assert bind_name(state, "park bench").status == "unavailable"
    assert bind_name(state, "coin").status == "ambiguous"
    assert bind_name(state, "coin").candidates == ("coin_a", "coin_b")


def test_known_place_connections_and_created_entities_are_available_without_writing():
    state = state_for()
    before = state.facts.clone()
    assert bind_name(state, "outside the house").status == "bound"
    assert bind_name(state, "Los Angeles park").status == "unavailable"
    state.facts.assert_fact(Fact(predicate="wk_kind", subject="new_thing", value="thing"))
    state.facts.assert_fact(Fact(predicate="wk_name", subject="new_thing", value="free object"))
    assert bind_name(state, "free object").status == "bound"
    assert state.facts != before


def test_new_name_available_is_conservative_and_pure():
    state = state_for()
    before = state.facts.clone()
    assert not new_name_available(state, "")
    assert not new_name_available(state, sw("$friend.first's house"))
    assert new_name_available(state, "a wholly new name")
    assert bind_name(state, "a wholly new name").status == "unavailable"
    assert state.facts == before


def test_hidden_and_unknown_names_are_equally_unavailable_even_when_known_by_fact():
    state = state_for()
    world = world_for(state.package, state.facts)
    assert world.place("park_bench", "kitchen").ok
    state.facts.assert_fact(Fact(predicate="wk_hidden", subject="park_bench", value="true"))
    state.facts.assert_fact(Fact(predicate="wk_kind", subject="hidden_fact_thing", value="thing"))
    state.facts.assert_fact(Fact(predicate="wk_name", subject="hidden_fact_thing", value="hidden fact thing"))
    state.facts.assert_fact(Fact(predicate="wk_hidden", subject="hidden_fact_thing", value="true"))
    assert bind_name(state, "park bench") == bind_name(state, "hidden fact thing") == bind_name(state, "nothing")
    assert "hidden_fact_thing" not in known_ids(state)


def test_hidden_ancestor_does_not_bind_or_enter_known_ids():
    state = state_for()
    world = world_for(state.package, state.facts)
    assert world.place("park_bench", "kitchen").ok
    state.facts.assert_fact(Fact(predicate="wk_kind", subject="hidden_child", value="thing"))
    state.facts.assert_fact(Fact(predicate="wk_name", subject="hidden_child", value="hidden child"))
    world = world_for(state.package, state.facts)
    assert world.place("hidden_child", "park_bench").ok
    state.facts.assert_fact(Fact(predicate="wk_hidden", subject="park_bench", value="true"))
    assert "hidden_child" not in known_ids(state)
    assert bind_name(state, "hidden child").status == "unavailable"


def test_shared_known_names_are_ambiguous_but_unknown_and_hidden_matches_are_excluded():
    state = state_for()
    world = world_for(state.package, state.facts)
    for entity_id in ("known_a", "known_b", "hidden_d"):
        state.facts.assert_fact(Fact(predicate="wk_kind", subject=entity_id, value="thing"))
        state.facts.assert_fact(Fact(predicate="wk_name", subject=entity_id, value="same name"))
    state.facts.assert_fact(Fact(predicate="wk_alias", subject="regional_facility", value="same name"))
    assert world.place("known_a", "kitchen").ok and world.place("known_b", "kitchen").ok
    assert world.place("hidden_d", "kitchen").ok
    state.facts.assert_fact(Fact(predicate="wk_hidden", subject="hidden_d", value="true"))
    result = bind_name(state, "same name")
    assert result.status == "ambiguous"
    assert result.candidates == ("known_a", "known_b")


def test_display_label_controls_unnamed_character_binding():
    state = state_for()
    world = world_for(state.package, state.facts)
    assert world.place("theorist", "kitchen").ok
    assert bind_name(state, sw("$theorist.full")).status == "unavailable"
    assert bind_name(state, sw("a man watching $player.first")).entity_id == "theorist"
    state.facts.assert_fact(Fact(predicate="theorist_identified", subject="story", value="true"))
    assert bind_name(state, sw("a man watching $player.first")).status == "unavailable"
    assert bind_name(state, sw("$theorist.full")).entity_id == "theorist"


def test_player_knowledge_requires_establishment_visibility_and_narration():
    state = state_for()
    target = "regional_facility"
    for fact_id in ("manifold_fault_found",):
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    assert target not in known_ids(state)
    state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject="k_sl_2a_b_r1", value="true"))
    assert target in known_ids(state)


def test_player_knowledge_excludes_world_only_items():
    state = state_for()
    for fact_id in ("inspection_recovery_ready",):
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    assert "regional_facility" not in known_ids(state)


def test_connections_are_one_way_and_only_containing_destination_is_known():
    state = state_for()
    assert bind_name(state, "outside the house").status == "bound"
    assert bind_name(state, "Los Angeles park").status == "unavailable"


def test_created_entity_is_known_even_in_an_unconnected_place():
    state = state_for()
    state.facts.assert_fact(Fact(predicate="wk_kind", subject="created_far", value="thing"))
    state.facts.assert_fact(Fact(predicate="wk_name", subject="created_far", value="created far"))
    assert bind_name(state, "created far").entity_id == "created_far"


def test_refs_are_the_only_new_reference_names():
    state = state_for()
    assert bind_name(state, "new1").status == "unavailable"
    assert bind_name(state, "new1", refs=("new1",)) == NameBinding("new_ref", ref="new1")


def test_unavailable_bindings_have_no_leaking_fields():
    state = state_for()
    expected = NameBinding("unavailable")
    for name in ("", "missing", "Regional facility", "hidden", "new1"):
        assert bind_name(state, name) == expected


def test_non_string_bind_names_are_unavailable():
    state = state_for()
    assert bind_name(state, None) == NameBinding("unavailable")


def test_new_name_availability_rejects_existing_hidden_unknown_and_labels():
    state = state_for()
    world = world_for(state.package, state.facts)
    assert world.place("park_bench", "kitchen").ok
    state.facts.assert_fact(Fact(predicate="wk_hidden", subject="park_bench", value="true"))
    assert not new_name_available(state, "park bench")
    assert not new_name_available(state, "Regional facility")
    assert not new_name_available(state, sw("the man watching $player.first"))
    assert not new_name_available(state, "")
    assert new_name_available(state, "a completely unused name")


def test_name_queries_are_pure():
    state = state_for()
    before = state.facts.clone()
    bind_name(state, "anything")
    new_name_available(state, "anything")
    known_ids(state)
    assert state.facts == before


def test_lighthouse_story_uses_the_same_binder():
    state = state_for(LIGHTHOUSE)
    assert bind_name(state, "Ada Lovell").status == "bound"


def test_authored_thing_is_not_treated_as_created():
    state = state_for()
    assert "friend_drawer_stapler" not in known_ids(state)
    assert bind_name(state, "stapler") == NameBinding("unavailable")


def test_storylet_knowledge_requires_narration_before_naming_entity():
    item = next(item for item in PACKAGE.knowledge.knowledge if item.id == "k_sl_2a_b_r1")
    knowledge = PACKAGE.knowledge.model_copy(update={"knowledge": (item,)})
    package = PACKAGE.model_copy(update={"knowledge": knowledge})
    state = state_for(package)
    state.facts.assert_fact(Fact(predicate="manifold_fault_found", subject="story", value="true"))
    assert "regional_facility" not in known_ids(state)
    state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject=item.id, value="true"))
    assert "regional_facility" in known_ids(state)


def test_established_storylet_knowledge_requires_player_visibility():
    item = next(item for item in PACKAGE.knowledge.knowledge if item.id == "k_inspection_recovery_ready")
    knowledge = PACKAGE.knowledge.model_copy(update={"knowledge": (item,)})
    package = PACKAGE.model_copy(update={"knowledge": knowledge})
    state = state_for(package)
    state.facts.assert_fact(Fact(predicate="inspection_recovery_ready", subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject=item.id, value="true"))
    assert "regional_facility" not in known_ids(state)
    visible_item = item.model_copy(update={"audience": Audience(kind="public", player_visible=True)})
    state.package = package.model_copy(
        update={"knowledge": knowledge.model_copy(update={"knowledge": (visible_item,)})}
    )
    assert "regional_facility" in known_ids(state)


def test_told_far_entity_binds_by_name():
    state = state_for()
    assert bind_name(state, "Regional facility") == NameBinding("unavailable")
    state.facts.assert_fact(Fact(predicate="manifold_fault_found", subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject="k_sl_2a_b_r1", value="true"))
    assert bind_name(state, "Regional facility") == NameBinding("bound", entity_id="regional_facility")


def test_new_name_available_rejects_shared_created_alias():
    state = state_for()
    for entity_id, name in (("created_one", "first thing"), ("created_two", "second thing")):
        state.facts.assert_fact(Fact(predicate="wk_kind", subject=entity_id, value="thing"))
        state.facts.assert_fact(Fact(predicate="wk_name", subject=entity_id, value=name))
        state.facts.assert_fact(Fact(predicate="wk_alias", subject=entity_id, value="shared thing"))
    world = world_for(state.package, state.facts)
    assert set(world.matching_ids("shared thing")) == {"created_one", "created_two"}
    assert new_name_available(state, "shared thing") is False


def test_unnarrated_storylet_knowledge_does_not_bind_its_entity():
    item = next(item for item in PACKAGE.knowledge.knowledge if item.id == "k_sl_2a_b_r1")
    item = item.model_copy(update={"entity_ids": ("regional_facility",)})
    package = PACKAGE.model_copy(update={"knowledge": PACKAGE.knowledge.model_copy(update={"knowledge": (item,)})})
    state = state_for(package)
    state.facts.assert_fact(Fact(predicate="manifold_fault_found", subject="story", value="true"))

    assert bind_name(state, "Regional facility") == NameBinding("unavailable")
    state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject=item.id, value="true"))

    assert bind_name(state, "Regional facility") == NameBinding("bound", entity_id="regional_facility")


def test_narrated_world_only_knowledge_does_not_bind_until_player_visible():
    item = next(item for item in PACKAGE.knowledge.knowledge if item.id == "k_inspection_recovery_ready")
    item = item.model_copy(update={"entity_ids": ("regional_facility",)})
    package = PACKAGE.model_copy(update={"knowledge": PACKAGE.knowledge.model_copy(update={"knowledge": (item,)})})
    state = state_for(package)
    state.facts.assert_fact(Fact(predicate="inspection_recovery_ready", subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject=item.id, value="true"))

    assert bind_name(state, "Regional facility") == NameBinding("unavailable")
    visible_item = item.model_copy(update={"audience": Audience(kind="public", player_visible=True)})
    state.package = package.model_copy(
        update={"knowledge": package.knowledge.model_copy(update={"knowledge": (visible_item,)})}
    )

    assert bind_name(state, "Regional facility") == NameBinding("bound", entity_id="regional_facility")


def test_narrated_player_invisible_knowledge_does_not_bind_until_visible():
    item = next(item for item in PACKAGE.knowledge.knowledge if item.id == "k_sl_2a_b_r1")
    item = item.model_copy(
        update={"entity_ids": ("regional_facility",), "audience": Audience(kind="public", player_visible=False)}
    )
    package = PACKAGE.model_copy(update={"knowledge": PACKAGE.knowledge.model_copy(update={"knowledge": (item,)})})
    state = state_for(package)
    state.facts.assert_fact(Fact(predicate="manifold_fault_found", subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject=item.id, value="true"))

    assert bind_name(state, "Regional facility") == NameBinding("unavailable")
    visible_item = item.model_copy(update={"audience": Audience(kind="public", player_visible=True)})
    state.package = package.model_copy(
        update={"knowledge": package.knowledge.model_copy(update={"knowledge": (visible_item,)})}
    )

    assert bind_name(state, "Regional facility") == NameBinding("bound", entity_id="regional_facility")
