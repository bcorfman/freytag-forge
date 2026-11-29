from worldkeeper import MemoryBackend, World, WorldSchema

REASON = "that is out of reach"


def make_world():
    schema = WorldSchema.from_data(
        {
            "entities": [
                {"id": "house", "name": "house", "kind": "area"},
                {"id": "inner", "name": "inner", "kind": "area", "parent": "house"},
                {"id": "other", "name": "other", "kind": "area"},
                {"id": "alice", "name": "Alice", "kind": "character"},
                {"id": "bob", "name": "Bob", "kind": "character"},
                {"id": "vehicle", "name": "vehicle", "kind": "vehicle"},
                {
                    "id": "crate",
                    "name": "crate",
                    "kind": "container",
                    "openable": True,
                    "open": False,
                    "enterable": True,
                },
                {"id": "open_box", "name": "open box", "kind": "container", "openable": True, "open": True},
                {"id": "plain_box", "name": "plain box", "kind": "container"},
                {"id": "shelf", "name": "shelf", "kind": "supporter"},
                {"id": "hidden_box", "name": "hidden box", "kind": "container", "hidden": True},
                {"id": "thing", "name": "thing", "kind": "thing"},
            ]
        }
    )
    world = World(schema, MemoryBackend())
    assert world.seed().ok
    for entity_id in ("alice", "bob", "vehicle", "crate", "open_box", "plain_box", "shelf", "thing"):
        assert world.move(entity_id, "house").ok
    assert world.place("hidden_box", "house").ok
    return world


def place(world, entity_id, parent_id, *, under=False):
    assert world.place(entity_id, parent_id, under=under).ok


def refused(world, actor_id, target_id):
    result = world.can_reach(actor_id, target_id)
    assert not result.ok
    assert result.reason == REASON


def test_w3_may_reach_held():
    world = make_world()
    assert world.move("thing", "alice").ok
    assert world.can_reach("alice", "thing").ok


def test_w3_may_reach_held_while_unplaced():
    world = make_world()
    assert world.set_unplaced("alice", "the road").ok
    assert world.move("thing", "alice").ok
    assert world.can_reach("alice", "thing").ok


def test_w3_may_reach_same_place():
    world = make_world()
    assert world.can_reach("alice", "thing").ok


def test_w3_may_reach_own_area():
    world = make_world()
    assert world.can_reach("alice", "house").ok


def test_w3_may_reach_itself():
    world = make_world()
    assert world.can_reach("alice", "alice").ok


def test_w3_may_reach_what_another_person_here_holds():
    world = make_world()
    assert world.move("thing", "bob").ok
    assert world.can_reach("alice", "thing").ok


def test_w3_may_reach_into_a_vehicle_from_outside():
    world = make_world()
    assert world.move("thing", "vehicle").ok
    assert world.can_reach("alice", "thing").ok


def test_w3_may_reach_out_of_a_vehicle():
    world = make_world()
    assert world.move("alice", "vehicle").ok
    assert world.can_reach("alice", "thing").ok


def test_w3_may_reach_into_an_open_container():
    world = make_world()
    place(world, "thing", "open_box")
    assert world.can_reach("alice", "thing").ok


def test_w3_may_reach_a_closed_container_itself():
    world = make_world()
    assert world.can_reach("alice", "crate").ok


def test_w3_may_reach_the_closed_container_the_actor_is_in():
    world = make_world()
    place(world, "alice", "crate")
    assert world.can_reach("alice", "crate").ok


def test_w3_may_reach_inside_the_same_closed_container():
    world = make_world()
    place(world, "alice", "crate")
    place(world, "thing", "crate")
    assert world.can_reach("alice", "thing").ok


def test_w3_may_reach_under_a_closed_container():
    world = make_world()
    place(world, "thing", "crate", under=True)
    assert world.can_reach("alice", "thing").ok


def test_w3_must_not_reach_an_unknown_id():
    world = make_world()
    refused(world, "alice", "unknown")
    refused(world, "unknown", "thing")


def test_w3_must_not_reach_a_far_thing():
    world = make_world()
    assert world.move("thing", "other").ok
    refused(world, "alice", "thing")


def test_w3_must_not_reach_a_thing_held_far_away():
    world = make_world()
    assert world.move("bob", "other").ok and world.move("thing", "bob").ok
    refused(world, "alice", "thing")


def test_w3_must_not_reach_into_an_inner_area():
    world = make_world()
    assert world.move("thing", "inner").ok
    refused(world, "alice", "thing")


def test_w3_must_not_reach_into_an_outer_area():
    world = make_world()
    assert world.move("alice", "inner").ok
    refused(world, "alice", "thing")


def test_w3_must_not_reach_another_area():
    world = make_world()
    refused(world, "alice", "other")


def test_w3_must_not_reach_an_unplaced_thing():
    world = make_world()
    assert world.set_unplaced("thing", "somewhere").ok
    refused(world, "alice", "thing")


def test_w3_must_not_reach_a_hidden_thing():
    world = make_world()
    assert world.is_hidden("hidden_box")
    refused(world, "alice", "hidden_box")


def test_w3_must_not_reach_inside_something_hidden():
    world = make_world()
    place(world, "thing", "hidden_box")
    refused(world, "alice", "thing")


def test_w3_must_not_reach_a_missing_thing():
    world = make_world()
    assert world.set_status("thing", "missing").ok
    refused(world, "alice", "thing")


def test_w3_must_not_reach_a_shut_in_thing():
    world = make_world()
    place(world, "thing", "crate")
    refused(world, "alice", "thing")


def test_w3_must_not_reach_a_nested_shut_in_thing():
    world = make_world()
    place(world, "open_box", "crate")
    place(world, "thing", "open_box")
    refused(world, "alice", "thing")


def test_w3_must_not_reach_a_shut_in_thing_it_holds():
    world = make_world()
    assert world.move("crate", "alice").ok
    place(world, "thing", "crate")
    refused(world, "alice", "thing")


def test_w3_must_not_reach_out_of_a_closed_container():
    world = make_world()
    place(world, "alice", "crate")
    refused(world, "alice", "thing")


def test_w3_must_not_reach_the_outer_container_through_a_closed_inner_one():
    world = make_world()
    place(world, "crate", "open_box")
    place(world, "alice", "crate")
    assert world.set_axis("open_box", "closed").ok

    assert world.can_reach("alice", "crate").ok
    refused(world, "alice", "open_box")

    assert world.set_axis("crate", "open").ok
    assert world.can_reach("alice", "open_box").ok


def test_w3_must_not_reach_with_a_non_character():
    world = make_world()
    refused(world, "vehicle", "thing")
    refused(world, "vehicle", "vehicle")


def test_w3_must_not_reach_between_two_unplaced():
    world = make_world()
    assert world.set_unplaced("alice", "the road").ok
    assert world.set_unplaced("thing", "somewhere else").ok
    refused(world, "alice", "thing")


def test_w3_must_not_write():
    world = make_world()
    before = world.export_state()
    world.can_reach("alice", "unknown")
    world.can_reach("alice", "thing")
    assert world.export_state() == before


def test_w3_must_not_tell_the_cause():
    world = make_world()
    hidden = world.can_reach("alice", "hidden_box")
    assert world.move("thing", "other").ok
    far = world.can_reach("alice", "thing")
    assert not hidden.ok and not far.ok
    assert hidden.reason == far.reason == REASON


def group_world():
    world = make_world()
    result = world.create("group", kind="group")
    assert result.ok
    place(world, result.id, "house")
    return world, result.id


def test_w3_may_reach_as_a_group():
    world, group_id = group_world()
    assert world.can_reach(group_id, "thing").ok


def test_w3_may_open_nothing_when_already_reachable():
    world = make_world()
    assert world.containers_to_open("alice", "thing") == ()


def test_w3_may_open_one_closed_container():
    world = make_world()
    place(world, "thing", "crate")
    assert world.containers_to_open("alice", "thing") == ("crate",)


def test_w3_may_open_nested_containers_outermost_first():
    world = make_world()
    place(world, "open_box", "crate")
    assert world.set_axis("open_box", "closed").ok
    place(world, "thing", "open_box")
    assert world.containers_to_open("alice", "thing") == ("crate", "open_box")


def test_w3_may_open_a_closed_container_the_actor_holds():
    world = make_world()
    assert world.move("crate", "alice").ok
    place(world, "thing", "crate")
    assert world.containers_to_open("alice", "thing") == ("crate",)


def test_w3_may_open_for_a_group():
    world, group_id = group_world()
    place(world, "thing", "crate")
    assert world.containers_to_open(group_id, "thing") == ("crate",)


def test_w3_must_not_reach_with_a_thing_or_area_as_actor():
    world = make_world()
    refused(world, "thing", "crate")
    refused(world, "crate", "thing")
    refused(world, "house", "thing")


def test_w3_must_not_let_a_group_reach_as_a_holder():
    world, group_id = group_world()
    assert world.move("alice", group_id).ok
    assert world.move("thing", "alice").ok
    assert world.set_unplaced(group_id, "the road").ok
    refused(world, group_id, "thing")


def test_w3_must_not_move_a_thing_to_a_group():
    world, group_id = group_world()
    before = world.export_state()
    result = world.move("thing", group_id)
    assert not result.ok
    assert world.export_state() == before
    result = world.place("thing", group_id)
    assert not result.ok
    assert world.export_state() == before


def test_w3_must_not_create_a_thing_in_a_group():
    world, group_id = group_world()
    before = world.export_state()
    assert not world.create("new thing", group_id).ok
    assert world.export_state() == before
    assert not world.create("another thing", group_id, player_turn=True).ok
    assert world.export_state() == before


def test_w3_must_not_open_for_an_unknown_id():
    world = make_world()
    assert world.containers_to_open("alice", "unknown") is None
    assert world.containers_to_open("unknown", "thing") is None


def test_w3_must_not_open_for_a_non_actor():
    world = make_world()
    place(world, "thing", "crate")
    assert world.containers_to_open("vehicle", "thing") is None


def test_w3_must_not_open_for_a_hidden_thing():
    world = make_world()
    place(world, "hidden_box", "crate")
    assert world.containers_to_open("alice", "hidden_box") is None


def test_w3_must_not_open_for_a_far_thing():
    world = make_world()
    assert world.move("crate", "other").ok
    place(world, "thing", "crate")
    assert world.containers_to_open("alice", "thing") is None


def test_w3_must_not_open_for_a_missing_thing():
    world = make_world()
    place(world, "thing", "crate")
    assert world.set_status("thing", "missing").ok
    assert world.containers_to_open("alice", "thing") is None


def test_w3_must_not_open_for_an_actor_who_is_shut_in():
    world = make_world()
    place(world, "alice", "crate")
    place(world, "thing", "open_box")
    assert world.set_axis("open_box", "closed").ok
    assert world.containers_to_open("alice", "thing") is None


def test_w3_must_not_open_inner_before_outer():
    world = make_world()
    place(world, "open_box", "crate")
    assert world.set_axis("open_box", "closed").ok
    place(world, "thing", "open_box")
    assert world.containers_to_open("alice", "thing") == ("crate", "open_box")


def test_w3_must_not_write_when_asked_what_to_open():
    world = make_world()
    place(world, "thing", "crate")
    before = world.export_state()
    assert world.containers_to_open("alice", "thing") == ("crate",)
    assert world.export_state() == before


def test_w3_must_not_open_a_closed_destination_the_mover_is_inside():
    world = make_world()
    place(world, "alice", "crate")
    assert world.move("thing", "alice").ok

    result = world.move("thing", "crate", by="alice")

    assert result.ok
    assert world.parent("thing") == "crate"
    assert world.axis_values("crate")["open"] == "closed"


def test_w3_must_not_open_a_closed_source_the_mover_is_inside():
    world = make_world()
    place(world, "alice", "crate")
    place(world, "thing", "crate")

    result = world.move("thing", "house", by="alice")

    assert result.ok
    assert world.parent("thing") == "house"
    assert world.axis_values("crate")["open"] == "closed"


def test_w3_must_not_open_an_outer_closed_container_the_mover_is_inside():
    world = make_world()
    place(world, "vehicle", "crate")
    place(world, "alice", "vehicle")
    assert world.move("thing", "alice").ok

    result = world.move("thing", "crate", by="alice")

    assert result.ok
    assert world.parent("thing") == "crate"
    assert world.axis_values("crate")["open"] == "closed"


def test_w3_must_not_move_for_an_unknown_mover():
    world = make_world()
    before = world.parent("thing")

    result = world.move("thing", "crate", by="unknown")

    assert not result.ok
    assert result.reason == "unknown entity"
    assert world.parent("thing") == before


def test_w3_may_open_a_closed_destination_the_mover_is_outside():
    world = make_world()
    assert world.move("thing", "alice").ok

    result = world.move("thing", "crate", by="alice")

    assert result.ok
    assert world.parent("thing") == "crate"
    assert world.axis_values("crate")["open"] == "open"


def test_w3_may_open_another_closed_container_while_inside_one():
    world = make_world()
    place(world, "alice", "crate")
    place(world, "open_box", "house")
    assert world.set_axis("open_box", "closed").ok
    assert world.move("thing", "alice").ok

    result = world.move("thing", "open_box", by="alice")

    assert result.ok
    assert world.parent("thing") == "open_box"
    assert world.axis_values("crate")["open"] == "closed"
    assert world.axis_values("open_box")["open"] == "open"


def test_w3_may_open_when_the_mover_moves_itself():
    world = make_world()
    place(world, "alice", "crate")

    result = world.move("alice", "house", by="alice")

    assert result.ok
    assert world.parent("alice") == "house"
    assert world.axis_values("crate")["open"] == "open"


def test_w3_may_open_without_a_mover():
    world = make_world()
    place(world, "alice", "crate")
    assert world.move("thing", "alice").ok

    result = world.move("thing", "crate")

    assert result.ok
    assert world.parent("thing") == "crate"
    assert world.axis_values("crate")["open"] == "open"


def test_w3_must_not_reach_inside_a_missing_container():
    world = make_world()
    place(world, "thing", "open_box")
    assert world.set_status("open_box", "missing").ok
    assert world.move("open_box", "house").ok
    assert world.can_reach("alice", "thing").ok is False


def test_w3_must_not_reach_inside_a_missing_outer_container():
    world = make_world()
    assert world.set_axis("crate", "open").ok
    place(world, "open_box", "crate")
    place(world, "thing", "open_box")
    assert world.set_status("crate", "missing").ok
    assert world.move("crate", "house").ok
    assert world.can_reach("alice", "thing").ok is False


def test_w3_must_not_reach_what_a_missing_person_holds():
    world = make_world()
    assert world.move("thing", "bob").ok
    assert world.set_status("bob", "missing").ok
    assert world.move("bob", "house").ok
    assert world.can_reach("alice", "thing").ok is False


def test_w3_must_not_open_a_missing_container():
    world = make_world()
    place(world, "thing", "crate")
    assert world.set_status("crate", "missing").ok
    assert world.move("crate", "house").ok
    assert world.containers_to_open("alice", "thing") is None


def test_w3_may_reach_inside_a_destroyed_container():
    world = make_world()
    place(world, "thing", "open_box")
    assert world.set_status("open_box", "destroyed").ok
    assert world.can_reach("alice", "thing").ok


def test_w3_may_reach_held_while_the_actor_is_missing():
    world = make_world()
    assert world.move("thing", "alice").ok
    assert world.set_status("alice", "missing").ok
    assert world.move("alice", "house").ok
    assert world.can_reach("alice", "thing").ok


def test_axis_for_value_may_match_a_pole_or_alias_in_any_case():
    world = make_world()
    world.schema.entities["thing"].axes = ({"name": "mood", "poles": ("Calm", "Alert"), "aliases": {"ready": "Alert"}},)
    assert world.axis_for_value("thing", "cAlM") == ("mood", "Calm")
    assert world.axis_for_value("thing", "READY") == ("mood", "Alert")


def test_axis_for_value_may_ignore_surrounding_space():
    world = make_world()
    world.schema.entities["thing"].axes = ({"name": "mood", "poles": ("calm", "alert"), "aliases": {}},)
    assert world.axis_for_value("thing", "  alert  ") == ("mood", "alert")


def test_axis_for_value_must_not_match_an_undeclared_value():
    world = make_world()
    world.schema.entities["crate"].axes = ({"name": "open", "poles": ("open", "closed"), "aliases": {"ajar": "open"}},)
    assert world.axis_for_value("crate", "shut") is None


def test_axis_for_value_must_not_match_an_unknown_entity_or_non_text():
    world = make_world()
    assert world.axis_for_value("unknown", "open") is None
    assert world.axis_for_value("crate", 42) is None


def test_move_openings_may_be_empty_when_nothing_is_closed():
    world = make_world()
    assert world.containers_to_open_for_move("alice", "thing", "house") == ()


def test_move_openings_may_add_a_closed_destination_last():
    world = make_world()
    assert world.move("thing", "alice").ok
    assert world.containers_to_open_for_move("alice", "thing", "crate") == ("crate",)


def test_move_openings_may_list_outer_first_across_both_ends():
    world = make_world()
    place(world, "open_box", "crate")
    assert world.set_axis("open_box", "closed").ok
    place(world, "thing", "crate")
    assert world.containers_to_open_for_move("alice", "thing", "open_box") == ("crate", "open_box")


def test_move_openings_must_not_include_a_destination_for_a_thing_going_under_it():
    world = make_world()
    assert world.move("thing", "alice").ok
    assert world.containers_to_open_for_move("alice", "thing", "crate", under=True) == ()


def test_move_openings_must_not_include_a_closed_destination_the_actor_is_inside():
    world = make_world()
    place(world, "alice", "crate")
    assert world.move("thing", "alice").ok
    assert world.containers_to_open_for_move("alice", "thing", "crate") == ()


def test_move_openings_must_not_include_an_open_or_unopenable_destination():
    world = make_world()
    assert world.move("thing", "alice").ok
    assert world.containers_to_open_for_move("alice", "thing", "open_box") == ()
    assert world.containers_to_open_for_move("alice", "thing", "plain_box") == ()


def test_move_openings_must_not_answer_when_the_thing_is_blocked():
    world = make_world()
    place(world, "alice", "crate")
    assert world.set_axis("open_box", "closed").ok
    place(world, "thing", "open_box")
    assert world.containers_to_open_for_move("alice", "thing", "crate") is None


def test_move_openings_must_not_answer_when_the_destination_is_blocked():
    world = make_world()
    place(world, "thing", "alice")
    assert world.containers_to_open("alice", "thing") is not None
    assert world.containers_to_open("alice", "other") is None
    assert world.containers_to_open_for_move("alice", "thing", "other") is None


def test_move_openings_must_not_list_a_container_twice():
    world = make_world()
    place(world, "thing", "crate")
    assert world.containers_to_open_for_move("alice", "thing", "crate") == ("crate",)


def test_move_openings_must_not_change_the_world():
    world = make_world()
    assert world.move("thing", "alice").ok
    before = world.export_state()
    assert world.containers_to_open_for_move("alice", "thing", "crate") == ("crate",)
    assert world.export_state() == before
    assert world.axis_values("crate")["open"] == "closed"


def test_move_openings_may_include_a_closed_destination_the_actor_is_only_under():
    world = make_world()
    place(world, "alice", "crate", under=True)
    assert world.move("thing", "alice").ok
    assert world.containers_to_open_for_move("alice", "thing", "crate") == ("crate",)
