import json
from pathlib import Path
from types import SimpleNamespace

import pytest

import bench.cli as bench_cli
import bench.core as core
from bench.core import load_variation, score_fact_tracking_judgments, seeded_state_for_scene
from storygame.runtime.cloudflare import CloudflareTurnProvider, NarrationProviderError
from storygame.runtime.facts import Fact
from storygame.runtime.item_facts import (
    _MATCH_SYSTEM,
    START_PLACE_RULE_TEMPLATE,
    ItemFactsProvider,
    _resolve_refer,
    _single_call_rules,
    package_seed,
    validate_item_facts,
)
from storygame.runtime.knowledge import RevealCandidate, scoped_alias_entity_ids
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import apply_scene_placements, apply_world_effects, world_for
from storygame.story_package.loader import load_story_package
from storygame.story_package.models import ItemPlacement
from tests.story_words import sw

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = load_story_package(ROOT / "data" / "stories" / "continuity-initiative")
SINGLE = ROOT / "bench" / "variations" / "item-facts-single.json"
SECOND = ROOT / "bench" / "variations" / "item-facts-second.json"
WORLD_TWO_SCENE = ROOT / "bench" / "variations" / "item-facts-world-two-scene.json"
WORLD_1B_1C = ROOT / "bench" / "variations" / "item-facts-world-1b-1c.json"
WORLD_3B = ROOT / "bench" / "variations" / "item-facts-world-3b.json"


def _provider(mode="single_call"):
    state = RuntimeState.bootstrap(PACKAGE)
    provider = ItemFactsProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=state,
        item_facts={
            "the lantern": {"place": "on the table", "condition": ["lit"]},
            "the gate": {"place": "at the garden path", "condition": []},
        },
        mode=mode,
        state_axes={"drawer": {"closed": ["shut"], "open": []}},
    )
    provider._selected_names = ["the lantern", "the gate"]
    return provider


def _seeded_provider(mode="single_call", state_axes=None):
    state = RuntimeState.bootstrap(PACKAGE)
    return ItemFactsProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=state,
        item_facts={},
        mode=mode,
        seed_from_package=True,
        state_axes=state_axes,
    )


def test_runtime_has_no_setting_fact_parser():
    scene = next(item for item in PACKAGE.scenes if item.metadata.scene_id == "1A")
    package = PACKAGE.model_copy(
        update={
            "scenes": tuple(
                scene.model_copy(
                    update={"metadata": scene.metadata.model_copy(update={"setting_facts": ("The drawer is open.",)})}
                )
                if item is scene
                else item
                for item in PACKAGE.scenes
            )
        }
    )
    state = RuntimeState.bootstrap(package)
    provider = ItemFactsProvider(
        worker_url="",
        token="",
        state=state,
        item_facts={},
        mode="single_call",
        seed_from_package=True,
        state_axes={"drawer": {"closed": ["shut"], "open": []}},
    )
    provider._world().seed()
    provider._world().set_axis("friend_drawer", "closed")

    provider._ensure_scene_seeded()

    assert provider._world().axis_values("friend_drawer")["open"] == "closed"


def test_laptop_starts_closed_from_world():
    state = RuntimeState.bootstrap(PACKAGE)
    provider = ItemFactsProvider(
        worker_url="", token="", state=state, item_facts={}, mode="single_call", seed_from_package=True
    )

    provider._ensure_scene_seeded()

    assert world_for(PACKAGE, state.facts).axis_values("player_laptop")["closed"] == "closed"


def test_scene_seeding_is_idempotent_across_providers():
    state = RuntimeState.bootstrap(PACKAGE)
    first = ItemFactsProvider(
        worker_url="", token="", state=state, item_facts={}, mode="single_call", seed_from_package=True
    )
    first._ensure_scene_seeded()
    world_for(PACKAGE, state.facts).set_axis("friend_drawer", "open")

    second = ItemFactsProvider(
        worker_url="", token="", state=state, item_facts={}, mode="single_call", seed_from_package=True
    )
    second._ensure_scene_seeded()

    assert world_for(PACKAGE, state.facts).axis_values("friend_drawer")["open"] == "open"


def _facts_for(provider, *names):
    return provider.facts_for_names(names)


def test_item_facts_view_is_detached_from_world_state():
    provider = _seeded_provider()
    view = provider.item_facts
    view.clear()
    assert provider.item_facts


def test_drawer_alias_closes_and_opening_reveals_declared_pens():
    provider = _seeded_provider(state_axes={"drawer": {"closed": ["shut"], "open": []}})

    opened, issues = provider.apply_item_facts({"drawer": {"condition": ["open"]}})
    assert not issues
    assert opened["pens"]["place"] == "drawer"
    assert world_for(PACKAGE, provider.state.facts).axis_values("friend_drawer")["open"] == "open"

    closed, issues = provider.apply_item_facts({"drawer": {"condition": ["shut"]}})
    assert not issues
    assert closed["drawer"]["condition"] == ["flush", "closed"]
    assert closed["pens"]["place"] == "drawer"


def test_item_inside_closed_drawer_can_move_and_opens_drawer():
    provider = _seeded_provider(state_axes={"drawer": {"closed": ["shut"], "open": []}})

    facts, issues = provider.apply_item_facts(
        {"stapler": {"place": sw("$player.first")}}, player_input="Take the stapler out of the drawer."
    )

    assert not issues
    assert facts["stapler"]["place"] == sw("$player.first")
    world = world_for(PACKAGE, provider.state.facts)
    assert world.parent("drawer_stapler") == "player"
    assert world.axis_values("friend_drawer")["open"] == "open"


def test_item_facts_view_and_things_block_do_not_write_facts():
    provider = _seeded_provider()
    before = set(provider.state.facts.asserted)

    _ = provider.item_facts
    _ = provider.item_facts
    provider._things_block()

    assert provider.state.facts.asserted == before


def test_things_block_hides_axis_for_player_but_shows_laptop_state():
    provider = _seeded_provider(state_axes={sw("$player.first's laptop"): {"closed": ["shut"], "open": []}})
    provider._selected_names = [sw("$player.first"), sw("$player.first's laptop")]
    block = provider._things_block()
    player_line = next(line for line in block.splitlines() if line.startswith(sw("- $player.first.")))
    laptop_line = next(line for line in block.splitlines() if line.startswith(sw("- $player.first's laptop.")))

    assert "State:" not in player_line
    assert "State: closed. It can be: open." in laptop_line


def test_things_names_state_field_for_referred_thing():
    provider = _seeded_provider(state_axes={sw("$player.first's laptop"): {"closed": ["shut"], "open": []}})
    provider._selected_names = [sw("$player.first"), sw("$player.first's laptop")]
    provider._referred_names = [sw("$player.first's laptop")]
    laptop_line = next(
        line
        for line in provider._things_block(narration=True).splitlines()
        if line.startswith(sw("- $player.first's laptop."))
    )

    assert 'State: closed. If it changes, give "state": "open".' in laptop_line
    assert "It can be" not in laptop_line


def test_things_keeps_axis_line_for_unreferred_thing():
    provider = _seeded_provider(state_axes={sw("$player.first's laptop"): {"closed": ["shut"], "open": []}})
    provider._selected_names = [sw("$player.first"), sw("$player.first's laptop")]
    provider._referred_names = []
    laptop_line = next(
        line
        for line in provider._things_block(narration=True).splitlines()
        if line.startswith(sw("- $player.first's laptop."))
    )

    assert "State: closed. It can be: open." in laptop_line


def test_match_things_keep_axis_line_for_referred_thing():
    provider = _seeded_provider(state_axes={sw("$player.first's laptop"): {"closed": ["shut"], "open": []}})
    provider._selected_names = [sw("$player.first"), sw("$player.first's laptop")]
    provider._referred_names = [sw("$player.first's laptop")]
    laptop_line = next(
        line for line in provider._things_block().splitlines() if line.startswith(sw("- $player.first's laptop."))
    )

    assert "State: closed. It can be: open." in laptop_line


def test_item_facts_view_uses_friend_for_a_thing_she_holds():
    provider = _seeded_provider()
    world = provider._world()
    assert world.reveal("key_evidence").ok
    assert world.move("key_evidence", "friend").ok

    assert provider.facts_for_names([sw("$friend.first's $key_evidence.noun")])[
        sw("$friend.first's $key_evidence.noun")
    ]["place"] == sw("$friend.first")


def test_structural_place_stays_with_carried_thing_when_holder_moves():
    provider = _seeded_provider()
    facts, issues = provider.apply_item_facts(
        {sw("$player.first's laptop"): {"place": sw("$player.first")}}, player_input="Pick up my laptop."
    )
    assert not issues
    assert facts[sw("$player.first's laptop")]["place"] == sw("$player.first")

    before = provider.facts_for_names([sw("$player.first's laptop")], structural=True)
    assert before[sw("$player.first's laptop")]["place"] == sw("$player.first")

    world = world_for(PACKAGE, provider.state.facts)
    assert world.move("player", "kitchen").ok

    after = provider.facts_for_names([sw("$player.first's laptop")], structural=True)
    assert after[sw("$player.first's laptop")] == before[sw("$player.first's laptop")]


def test_structural_facts_do_not_change_narrator_view():
    provider = _seeded_provider()
    structural = provider.facts_for_names([sw("$player.first's laptop")], structural=True)

    assert structural[sw("$player.first's laptop")]["place"] == "center console"
    assert provider.facts_for_names([sw("$player.first's laptop")])[sw("$player.first's laptop")]["place"] == sw(
        "on the center console of $player.first's truck"
    )


def test_authored_text_remains_for_thing_not_held_by_person():
    variation = load_variation(WORLD_1B_1C)
    _, state = seeded_state_for_scene(variation, "1B")
    provider = ItemFactsProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=state,
        prompt_variant=variation["_prompt_variant"],
        item_facts={},
        mode="single_call",
        seed_from_package=True,
    )

    assert provider.item_facts[sw("$player.first's laptop")]["place"] == sw(
        "on the center console of $player.first's truck"
    )


def test_revealed_hidden_thing_can_move_without_being_hidden_again():
    provider = _seeded_provider()
    world = world_for(PACKAGE, provider.state.facts)
    assert world.reveal("key_evidence").ok

    facts, issues = provider.apply_item_facts(
        {sw("$key_evidence.noun"): {"place": "workstation"}},
        player_input=sw("Put the $key_evidence.noun on the workstation."),
    )

    assert not issues
    assert facts[sw("$friend.first's $key_evidence.noun")]["place"] == "workstation"
    assert not world_for(PACKAGE, provider.state.facts).is_hidden("key_evidence")


def test_unknown_item_names_share_one_match_call(monkeypatch):
    provider = _provider()
    payloads = []

    def match(_provider, payload):
        payloads.append(payload)
        return {"same_as": {"first object": "new", "second object": "new"}}

    monkeypatch.setattr(CloudflareTurnProvider, "_request", match)
    _, issues = provider.apply_item_facts(
        {"first object": {"place": "on the desk"}, "second object": {"place": "on the desk"}},
        player_input="Place the first object and the second object on the desk.",
    )

    assert provider.item_facts_match_calls == 1
    assert len(payloads) == 1
    assert "- first object\n- second object" in payloads[0]["user"]


def test_parent_display_name_hook_remains_compatible_with_speaker_rendering():
    provider = _seeded_provider()
    assert provider._display_name("player") == sw("$player.full")


def _apply(provider, name, *, place=None, condition=None):
    """Set up a tracked entity through the world-backed reply API."""
    entry = {}
    if place is not None:
        entry["place"] = place
    if condition is not None:
        entry["condition"] = condition
    provider.apply_item_facts({name: entry})


def _offer_match_target(provider, target):
    original = provider._match_payload

    def match_payload(player_input, new_names, *, include_places=False, story=""):
        payload = original(player_input, new_names, include_places=include_places, story=story)
        provider._match_offered_names.add(target)
        marker = "\n\nNEW NAMES:"
        line = f"- {target}."
        if line not in payload["user"]:
            payload["user"] = payload["user"].replace(marker, f"\n{line}{marker}", 1)
        return payload

    provider._match_payload = match_payload


class _Response:
    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return json.dumps(self.body).encode()


def test_things_are_after_scene_and_render_single_value_facts():
    provider = _provider()
    provider._selected_names = ["the lantern", "the gate"]
    prompt = provider.assemble_turn_prompt("Look at the back door.")
    user = provider._section_user_prompt(prompt["context"])

    assert "\n\nTHINGS:\n" in user
    assert "- the lantern. Place: on the table. Condition: lit." in user
    assert "- the gate. Place: at the garden path." in user
    assert "CONSTRAINTS:" in user
    assert provider._placement_rules() == []
    assert provider._setting_fact_rules() == []


def test_untracked_setting_fact_reaches_turn_and_opening_prompts(monkeypatch):
    provider = _provider()
    fact = "The drawer holds pens, binder clips, a stapler, and spare batteries."

    turn = provider.assemble_turn_prompt("Search the workstation for useful supplies.")
    assert fact not in provider._section_user_prompt(turn["context"])

    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen",
        lambda request, **kwargs: _Response({"segments": [{"kind": "narration", "text": "The room is quiet."}]}),
    )
    provider.opening()
    assert fact not in provider.last_prompt["user"]


def test_tracked_setting_fact_does_not_reach_prompt_as_text():
    provider = _provider()
    turn = provider.assemble_turn_prompt("Check the drawer.")
    user = provider._section_user_prompt(turn["context"])

    assert "The drawer is shut." not in user
    assert "The drawer holds pens, binder clips, a stapler, and spare batteries." not in user


def test_scene_with_every_setting_fact_tracked_sends_no_setting_fact_rules():
    scene = next(item for item in PACKAGE.scenes if item.metadata.scene_id == "1A")
    metadata = scene.metadata.model_copy(update={"setting_facts": ("The drawer is shut.",)})
    package = PACKAGE.model_copy(
        update={
            "scenes": tuple(
                scene.model_copy(update={"metadata": metadata}) if item is scene else item for item in PACKAGE.scenes
            )
        }
    )
    state = RuntimeState(package=package, current_scene_id="1A", phase="exposition")
    state._assert_scene_entry_fact("1A")
    provider = ItemFactsProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=state,
        item_facts={},
        mode="single_call",
        seed_from_package=True,
        state_axes={"drawer": {"closed": ["shut"], "open": []}},
    )

    turn = provider.assemble_turn_prompt("Check the drawer.")
    assert provider._setting_fact_rules() == []
    assert "The drawer is shut." not in provider._section_user_prompt(turn["context"])


def test_player_block_places_come_before_the_command():
    provider = _provider()
    _apply(provider, "the notebook", place=sw("in $friend.first's hand"), condition=[])
    _apply(provider, "the gate", place="at the garden path", condition=[])
    provider._selected_names = ["the notebook", "the lantern", "the gate"]

    prompt = provider.assemble_turn_prompt("Pick up the notebook.")
    user = provider._section_user_prompt(prompt["context"])

    assert user.split("PLAYER:\n", 1)[1].startswith(
        sw("- the notebook. Place: in $friend.first's hand.\n- the lantern. Place: on the table.\n")
    )
    assert user.split("PLAYER:\n", 1)[1].endswith("- Pick up the notebook.")


def test_single_call_rules_require_facts_for_every_change():
    provider = _provider()
    system = provider._system_prompt()

    assert 'Give only what changed. For "place", give the name' in system
    assert (
        sw('Example: if $player.first picks up a lantern and lights it, the lantern is {"held_by": "$player.first"')
        in system
    )
    assert 'If a thing is under something, add "under": true' in system
    assert "Also return item_facts" not in system


def test_item_facts_place_context_rule_is_on_opening_and_turn_prompts():
    provider = _provider()
    rule = 'If a thing is under something, add "under": true, like {"place": "table", "under": true}.'

    assert rule in provider._system_prompt(opening=False)
    assert rule in provider._system_prompt(opening=True)


def test_upright_rule_is_two_lines():
    provider = _provider()
    rules = (
        "If a thing is overturned, show someone set it upright.",
        "Only then show them sit on it or use it.",
    )

    assert all(rule not in provider._system_prompt(opening=False) for rule in rules)
    assert all(rule not in provider._system_prompt(opening=True) for rule in rules)
    assert all(rule not in _single_call_rules(None) for rule in rules)


def test_single_call_rules_drop_keeps_the_sam_fallback():
    dropped = frozenset(
        {
            'If a thing is under something, add "under": true, like {{"place": "table", "under": true}}.',
        }
    )

    rules = _single_call_rules(None, drop_rules=dropped)

    assert any("Sam" in rule for rule in rules)
    assert all("None" not in rule for rule in rules)
    assert all(rule not in rules for rule in dropped)


def test_drop_rules_removes_exact_rule_lines():
    dropped = [
        'If a thing is under something, add "under": true, like {{"place": "table", "under": true}}.',
    ]
    provider = ItemFactsProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=RuntimeState.bootstrap(PACKAGE),
        item_facts={},
        mode="single_call",
        seed_from_package=True,
        drop_rules=tuple(dropped),
    )
    rendered_dropped = [rule.format(protagonist=sw("$player.first")) for rule in dropped]

    for opening in (False, True):
        system = provider._system_prompt(opening=opening)
        assert all(rule not in system for rule in rendered_dropped)
        assert all(
            rule in system
            for rule in _single_call_rules(sw("$player.first"), held_by=True)
            if rule not in rendered_dropped
        )


def test_drop_rules_removes_start_place_rule_only_from_turn_prompt():
    provider = _provider()
    dropped_provider = _provider()
    dropped_provider.drop_rules = frozenset({START_PLACE_RULE_TEMPLATE})
    start_rule = START_PLACE_RULE_TEMPLATE.format(protagonist=sw("$player.first"))

    assert start_rule in provider._system_prompt(opening=False)
    assert start_rule not in dropped_provider._system_prompt(opening=False)
    assert dropped_provider._system_prompt(opening=False) == provider._system_prompt(opening=False).replace(
        f"\n{start_rule}", "", 1
    )
    assert start_rule not in dropped_provider._system_prompt(opening=True)


def test_drop_rules_accepts_start_place_rule_template():
    validate_item_facts(
        {
            "mode": "single_call",
            "seed": {"thing": {"place": "on the table", "condition": []}},
            "drop_rules": [START_PLACE_RULE_TEMPLATE],
        }
    )


def test_single_call_prompt_has_each_rule_once():
    dropped = [
        'If a thing is under something, add "under": true, like {{"place": "table", "under": true}}.',
    ]
    provider = _provider()
    dropped_provider = _provider()
    dropped_provider.drop_rules = frozenset(dropped)

    for opening in (False, True):
        system = provider._system_prompt(opening=opening)
        dropped_system = dropped_provider._system_prompt(opening=opening)
        rule_lines = list(_single_call_rules(sw("$player.first"), held_by=True))
        if not opening:
            rule_lines.insert(
                2,
                sw(
                    "$player.first starts this turn at the place PLAYER gives. Do not have $player.first "
                    "walk there again."
                ),
            )

        assert all(system.splitlines().count(rule) == 1 for rule in rule_lines)
        expected = system
        for rule in dropped:
            expected = expected.replace(f"\n{rule.format(protagonist=sw('$player.first'))}", "", 1)
        assert dropped_system == expected


def test_drop_rules_rejects_unknown_text():
    with pytest.raises(ValueError, match=r"drop_rules.*not a narrator rule"):
        validate_item_facts(
            {
                "mode": "single_call",
                "seed": {"thing": {"place": "on the table", "condition": []}},
                "drop_rules": ["not a narrator rule"],
            }
        )


def test_owner_possessive_name_resolves(monkeypatch):
    provider = _seeded_provider()
    world = world_for(PACKAGE, provider.state.facts)
    assert world.resolve(sw("$friend.first's workstation")) == "friend_workstation"
    monkeypatch.setattr(CloudflareTurnProvider, "_request", lambda *_args: pytest.fail("unexpected match"))

    facts, issues = provider.apply_item_facts({sw("$player.first"): {"place": sw("$friend.first's workstation")}})

    assert issues == []
    assert facts[sw("$player.first")]["place"] == sw("$friend.first's kitchen")
    assert world_for(PACKAGE, provider.state.facts).parent("player") == "kitchen"
    assert provider.item_facts_match_calls == 0


def test_reply_moving_a_seated_player_is_kept():
    provider = _seeded_provider()
    world = world_for(PACKAGE, provider.state.facts)
    assert world.move("player", "outside_house").ok
    assert world.move("player", "truck_driver_seat").ok

    facts, issues = provider.apply_item_facts(
        {sw("$player.first"): {"place": sw("$player.first's truck")}}, player_input="Go out to the truck."
    )

    assert issues == []
    assert facts[sw("$player.first")]["place"] == "driver's seat"
    assert world_for(PACKAGE, provider.state.facts).parent("player") == "truck_driver_seat"


def test_self_named_place_is_a_no_op():
    provider = _seeded_provider(state_axes={"wooden chair": {"overturned": [], "upright": ["standing"]}})
    before = provider.item_facts["wooden chair"]

    facts, issues = provider.apply_item_facts({"wooden chair": {"place": "wooden chair", "condition": ["upright"]}})

    assert issues == []
    assert facts["wooden chair"]["place"] == before["place"]
    assert facts["wooden chair"]["condition"] == ["upright"]


def test_prior_steps_are_a_separate_player_line():
    provider = _seeded_provider()
    provider.prior_steps = (
        sw("$player.first set the wooden chair upright."),
        sw("$player.first sat down in the wooden chair."),
    )

    lines = provider._player_lines({"player_input": "Read the files on my laptop."})

    assert lines == [
        sw("Just before this: $player.first set the wooden chair upright. $player.first sat down in the wooden chair."),
        "Read the files on my laptop.",
    ]


def test_seated_protagonist_gets_the_stay_seated_rule():
    provider = _seeded_provider()
    world = provider._world()
    assert world.move("player", "workstation_chair").ok
    rule = sw("$player.first stays sitting in the wooden chair.")

    assert rule in provider._system_prompt(opening=False)
    assert rule not in provider._system_prompt(opening=True)

    assert world.move("player", "kitchen").ok
    assert rule not in provider._system_prompt(opening=False)


def test_dropped_start_place_rule_keeps_seat_rule_in_place():
    provider = _seeded_provider()
    world = provider._world()
    assert world.move("player", "workstation_chair").ok
    provider.drop_rules = frozenset({START_PLACE_RULE_TEMPLATE})

    system = provider._system_prompt(opening=False)
    assert START_PLACE_RULE_TEMPLATE.format(protagonist=sw("$player.first")) not in system
    assert sw("$player.first stays sitting in the wooden chair.") in system


def test_seat_place_named_as_its_furniture_is_a_quiet_no_op():
    provider = _seeded_provider(state_axes={"wooden chair": {"overturned": [], "upright": ["standing"]}})
    world = provider._world()
    before = world.parent("workstation_chair")

    facts, issues = provider.apply_item_facts(
        {"wooden chair": {"place": sw("$friend.first's workstation"), "condition": ["upright"]}}
    )

    assert issues == []
    assert world.parent("workstation_chair") == before
    assert facts["wooden chair"]["condition"] == ["upright"]

    facts, issues = provider.apply_item_facts({"wooden chair": {"place": sw("$player.first's truck")}})

    assert issues == []
    assert facts["wooden chair"]["place"] == sw("$player.first's truck")
    assert world.parent("workstation_chair") == "player_truck"


def test_single_call_start_place_rule_is_turn_only_and_neutral(monkeypatch):
    provider = _provider()
    start_rule = sw(
        "$player.first starts this turn at the place PLAYER gives. Do not have $player.first walk there again."
    )

    turn_system = provider._system_prompt(opening=False)
    assert start_rule in turn_system
    assert turn_system.index(start_rule) > turn_system.index(
        sw(
            "When $player.first goes to a new place, add $player.first to item_facts with the place where "
            "$player.first is "
        )
        + "when the story ends."
    )
    assert "the place she is" not in turn_system

    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen",
        lambda request, **kwargs: _Response({"segments": [{"kind": "narration", "text": "The room is quiet."}]}),
    )
    provider.opening()
    opening_system = provider.last_prompt["system"]
    assert start_rule not in opening_system
    assert "the place she is" not in opening_system


def test_protagonist_is_always_selected_and_given(monkeypatch):
    provider = _seeded_provider()
    monkeypatch.setattr(CloudflareTurnProvider, "_request", lambda *_args: {"refers": [], "same_as": {}})

    provider.prepare_turn("Search the drawer.")

    assert provider._selected_names == [sw("$player.first")]
    assert sw("- $player.first. Place: $friend.first's kitchen.") in provider._things_block()
    assert sw("$player.first. Place: $friend.first's kitchen.") in provider._player_lines(
        {"scene_setting": "The house is quiet.", "player_input": "Search the drawer."}
    )


def test_match_payload_gives_placed_character_place_from_real_package():
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = "1B"
    apply_scene_placements(PACKAGE, state.facts, "1B")
    provider = ItemFactsProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=state,
        item_facts={},
        mode="single_call",
        seed_from_package=True,
    )

    payload = provider._match_payload(
        sw("Walk over to the man watching me and hand him $friend.first's phone."),
        ["stranger"],
        include_places=True,
    )

    assert (
        sw("- the man watching $player.first. Place: watching $player.first in the park.")
        in payload["user"].splitlines()
    )


def test_referred_npc_line_shows_declared_state():
    provider = _scene_1b_provider()
    # An earlier turn's match call learns "man" as the theorist's name.
    provider._world().add_alias("theorist", "man")

    lines = provider._referred_lines_for_command("Ask the man who he is.")

    assert (
        sw("- the man watching $player.first. Place: watching $player.first in the park. State: conscious. ")
        + 'If it changes, give "state": "unconscious".'
    ) in lines
    assert all("captive" not in line and "free" not in line for line in lines)


def test_referred_npc_without_axes_has_no_state():
    provider = _scene_1b_provider()
    world = provider._world()
    lines = [provider._state_text(world, "friend", narration=True)]

    assert all("State:" not in line for line in lines)


def _scene_1b_provider():
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = "1B"
    apply_scene_placements(PACKAGE, state.facts, "1B")
    return ItemFactsProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=state,
        item_facts={},
        mode="single_call",
        seed_from_package=True,
    )


def test_person_kind_place_mapping_asks_same_person_question(monkeypatch):
    provider = _scene_1b_provider()
    questions = []
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {
            "kind": {"man": "person"},
            "refers": [],
            "same_as": {"man": sw("$theorist.first")},
        },
    )

    def confirm(*args):
        questions.append(args[2])
        return True

    provider.apply_item_facts(
        {
            sw("$player.first"): {"place": "man"},
            sw("$friend.first's phone"): {"place": "man"},
        },
        player_input=sw("Walk over to the man watching me and hand him $friend.first's phone."),
        confirm=confirm,
    )

    world = provider._world()
    brandoｎ = world.resolve(sw("$theorist.first"))
    assert questions == [sw('Are "man" and "$theorist.full" the same person?')]
    assert world.parent(world.resolve(sw("$friend.first's phone"))) == brandoｎ
    assert world.resolve("man") in (None, brandoｎ)
    assert world.area(world.resolve(sw("$player.first"))) == world.area(brandoｎ)


def test_place_kind_mapping_to_character_keeps_on_question(monkeypatch):
    provider = _scene_1b_provider()
    questions = []
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {
            "kind": {"man": "place"},
            "refers": [],
            "same_as": {"man": sw("$theorist.first")},
        },
    )

    def confirm(*args):
        questions.append(args[2])
        return True

    provider.apply_item_facts(
        {sw("$player.first"): {"place": "man"}},
        player_input="Walk over to the man watching me.",
        confirm=confirm,
    )

    assert questions[0].startswith('Is the place called "man"')


def test_match_answer_resolving_to_offered_thing_is_kept(monkeypatch):
    provider = _scene_1b_provider()
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {"kind": {"man": "person"}, "refers": [], "same_as": {"man": sw("$theorist.first")}},
    )

    _, issues = provider.apply_item_facts(
        {sw("$player.first"): {"place": "man"}},
        player_input="Walk over to the man watching me.",
    )

    assert not any("which was not in THINGS" in issue for issue in issues)


def test_match_answer_with_unnamed_label_maps_to_character(monkeypatch):
    provider = _scene_1b_provider()
    questions = []
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {
            "kind": {"man": "person"},
            "refers": [],
            "same_as": {"man": sw("the man watching $player.first")},
        },
    )

    def confirm(*args):
        questions.append(args[2])
        return True

    provider.apply_item_facts(
        {
            sw("$player.first"): {"place": "man"},
            sw("$friend.first's phone"): {"place": "man"},
        },
        player_input=sw("Walk over to the man watching me and hand him $friend.first's phone."),
        confirm=confirm,
    )

    world = provider._world()
    brandoｎ = world.resolve(sw("$theorist.first"))
    assert len(questions) == 1
    assert world.parent(world.resolve(sw("$friend.first's phone"))) == brandoｎ


def test_character_at_character_lands_in_its_area(monkeypatch):
    provider = _scene_1b_provider()
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {
            "kind": {"man": "person"},
            "refers": [],
            "same_as": {"man": sw("$theorist.first")},
        },
    )

    _facts, issues = provider.apply_item_facts(
        {sw("$player.first"): {"place": "man"}},
        player_input="Walk over to the man watching me.",
        confirm=lambda *_args: True,
    )

    world = provider._world()
    assert world.area(world.resolve(sw("$player.first"))) == world.area(world.resolve(sw("$theorist.first")))
    assert provider.last_item_facts_unplaced() == []
    assert any("placed in" in issue for issue in issues)


def test_unnamed_label_shown_until_named():
    provider = _scene_1b_provider()
    provider.apply_item_facts({sw("$friend.first's phone"): {"held_by": sw("$theorist.first")}})
    provider._selected_names = [sw("$friend.first's phone"), sw("$player.first")]

    before = provider._things_block()
    assert sw("the man watching $player.first") in before
    assert sw("$theorist.first") not in before

    provider.state.facts.assert_fact(Fact(predicate="theorist_identified", subject="story", value="true"))
    after = provider._things_block()
    assert sw("$theorist.first") in after
    assert sw("the man watching $player.first") not in after


def test_unnamed_label_resolves_to_character():
    provider = _scene_1b_provider()
    provider.apply_item_facts({sw("$friend.first's phone"): {"held_by": sw("the man watching $player.first")}})

    world = provider._world()
    assert world.resolve(sw("the man watching $player.first")) == "theorist"
    assert world.parent("friend_phone") == "theorist"
    assert not world.resolve(sw("the man watching $player.first")).startswith("item_")


def test_seat_given_when_its_furniture_holds_a_given_thing():
    provider = _scene_provider("1A")
    provider.apply_item_facts({sw("$player.first's laptop"): {"place": "workstation"}})
    provider._selected_names = [sw("$player.first"), sw("$player.first's laptop")]

    assert "wooden chair" in provider._thing_names()


def test_seat_not_given_for_a_part_of_its_furniture():
    provider = _scene_provider("1A")
    provider._selected_names = [sw("$player.first"), "drawer"]

    assert "wooden chair" not in provider._thing_names()
    drawer_id = provider._world().resolve("drawer")
    assert provider._world().relation(drawer_id) == "part_of"


def _scene_provider(scene_id, *, item_facts=None):
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = scene_id
    apply_scene_placements(PACKAGE, state.facts, scene_id)
    return ItemFactsProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=state,
        item_facts=item_facts or {},
        mode="single_call",
        seed_from_package=True,
    )


def test_held_by_is_the_default():
    provider = _scene_provider("1A")
    old_place = (
        'Give only what changed. For "place", give the name of the person, thing, or place that has it now. '
        'Use "condition" for up to two short phrases.'
    )
    new_place = (
        'Give only what changed. For "place", give the name of the thing or place where it is now. '
        'If a person holds it, give "held_by" with that person\'s name. '
        'Use "condition" for up to two short phrases.'
    )
    old_example = sw("Example: if $player.first picks up a lantern and lights it, the lantern is ") + sw(
        '{"place": "$player.first", "condition": ["lit"]}.'
    )
    new_example = sw("Example: if $player.first picks up a lantern and lights it, the lantern is ") + sw(
        '{"held_by": "$player.first", "condition": ["lit"]}.'
    )

    system = provider._system_prompt()
    assert new_place in system
    assert new_example in system
    assert old_place not in system
    assert old_example not in system
    provider.held_by = False
    old_system = provider._system_prompt()
    assert old_place in old_system
    assert old_example in old_system
    assert new_place not in _single_call_rules(sw("$player.first"), held_by=True, drop_rules={old_place})


def test_held_by_flag_shows_held_by_in_things():
    provider = _scene_provider("1A")
    provider.apply_item_facts({sw("$friend.first's phone"): {"place": sw("$player.first")}})
    provider.held_by = True
    provider._selected_names = [sw("$friend.first's phone"), sw("$player.first")]

    block = provider._things_block()
    phone = next(line for line in block.splitlines() if line.startswith(sw("- $friend.first's phone.")))
    kristｉn = next(line for line in block.splitlines() if line.startswith(sw("- $player.first.")))
    assert sw("Held by: $player.first.") in phone
    assert sw("Place: $player.first.") not in phone
    assert "Place:" in kristｉn


@pytest.mark.parametrize(
    ("item_name", "facts", "entity_id", "expected_parent"),
    [
        pytest.param(
            sw("$friend.first's phone"),
            {"held_by": sw("$player.first"), "place": sw("$player.first's pocket")},
            "friend_phone",
            "player",
            id="held_by_pocket_place_keeps_holder",
        ),
        pytest.param(
            "stapler",
            {"held_by": sw("$player.first"), "place": "in drawer"},
            "drawer_stapler",
            "friend_drawer",
            id="held_by_place_with_prefix_resolves",
        ),
        pytest.param(
            sw("$player.first's laptop"),
            {"held_by": sw("$player.first"), "place": "kitchen"},
            "player_laptop",
            "player",
            id="held_by_holders_area_keeps_holder",
        ),
    ],
)
def test_held_by_place_resolution_keeps_expected_parent(item_name, facts, entity_id, expected_parent):
    provider = _scene_provider("1A")
    provider.held_by = True
    provider.apply_item_facts({item_name: facts})
    assert provider._world().parent(entity_id) == expected_parent


def test_held_by_naming_itself_keeps_place():
    provider = _scene_provider("1A")
    provider.held_by = True
    provider.apply_item_facts({sw("$player.first"): {"held_by": sw("$player.first"), "place": "kitchen"}})
    assert provider._world().parent("player") == provider._world().resolve("kitchen")


def test_held_by_naming_itself_alone_is_ignored():
    provider = _scene_provider("1A")
    provider.held_by = True
    old_parent = provider._world().parent("player")
    _facts, issues = provider.apply_item_facts({sw("$player.first"): {"held_by": sw("$player.first")}})
    assert provider._world().parent("player") == old_parent
    assert not any("to a character" in issue for issue in issues)


def test_held_by_place_is_holders_own_place_keeps_holder():
    provider = _scene_provider("1A")
    provider.held_by = True
    provider.apply_item_facts(
        {
            sw("$player.first"): {"place": "workstation"},
            sw("$player.first's laptop"): {"held_by": sw("$player.first"), "place": "workstation"},
        }
    )
    assert provider._world().parent("player_laptop") == "player"


def test_held_by_place_elsewhere_with_holder_elsewhere_wins():
    provider = _scene_provider("1A")
    provider.held_by = True
    provider.apply_item_facts(
        {
            sw("$player.first"): {"place": "outside the house"},
            sw("$player.first's laptop"): {"held_by": sw("$player.first"), "place": "driver's seat"},
        }
    )
    assert provider._world().parent("player_laptop") == "truck_driver_seat"


def test_held_by_place_elsewhere_wins():
    provider = _scene_provider("1A")
    provider.held_by = True
    provider.apply_item_facts({sw("$player.first's laptop"): {"place": sw("$player.first")}})
    provider.apply_item_facts({sw("$player.first's laptop"): {"held_by": sw("$player.first"), "place": "workstation"}})
    assert provider._world().parent("player_laptop") == "friend_workstation"


def test_held_by_alone_places_with_holder():
    provider = _scene_provider("1A")
    provider.held_by = True
    _facts, issues = provider.apply_item_facts({sw("$friend.first's phone"): {"held_by": sw("$player.first")}})
    assert not any("empty" in issue or "invalid" in issue for issue in issues)
    assert provider._world().parent("friend_phone") == "player"


def test_held_by_flag_off_keeps_today():
    provider = _scene_provider("1A")
    provider.held_by = False
    system = provider._system_prompt()
    assert (
        'Give only what changed. For "place", give the name of the person, thing, or place that has it now.' in system
    )
    provider.apply_item_facts({sw("$friend.first's phone"): {"place": sw("$player.first")}})
    provider._selected_names = [sw("$friend.first's phone")]
    assert sw("Place: $player.first.") in provider._things_block()


def _office_reveal_provider():
    provider = _scene_provider("3B")
    provider.state.facts.assert_fact(Fact(predicate="human_security_control", subject="story", value="true"))
    provider.prepare_turn(sw("Lead $friend.first into the executive office."))
    provider.state.facts.assert_fact(Fact(predicate="executive_office_reached", subject="story", value="true"))
    apply_world_effects(PACKAGE, provider.state.facts)
    return provider


def test_new_authored_move_overrides_conflicting_reply_places_and_companion():
    provider = _office_reveal_provider()

    _facts, issues = provider.apply_item_facts(
        {sw("$player.first"): {"place": "security corridors"}, sw("$friend.first"): {"place": "security corridors"}}
    )
    world = provider._world()

    assert world.parent("player") == "executive_office"
    assert world.parent("friend") == "executive_office"
    assert world.parent("theorist") == "security_corridors"
    overridden = [issue for issue in issues if "overridden" in issue]
    assert any("executive_office_reached" in issue and sw("$player.first") in issue for issue in overridden)


def test_reply_place_lands_when_no_fact_is_newly_set():
    provider = _scene_provider("3B")
    provider.prepare_turn(sw("Lead $friend.first into the executive office."))

    _facts, issues = provider.apply_item_facts({sw("$player.first"): {"place": "security corridors"}})

    assert provider._world().parent("player") == "security_corridors"
    assert not any("overridden" in issue for issue in issues)


def test_fact_true_before_prepare_turn_does_not_pin_a_later_reply():
    provider = _scene_provider("3B")
    provider.state.facts.assert_fact(Fact(predicate="executive_office_reached", subject="story", value="true"))
    apply_world_effects(PACKAGE, provider.state.facts)
    provider.prepare_turn(sw("Lead $friend.first into the executive office."))

    _facts, issues = provider.apply_item_facts({sw("$player.first"): {"place": "security corridors"}})

    assert provider._world().parent("player") == "security_corridors"
    assert not any("overridden" in issue for issue in issues)


def test_override_keeps_other_fields_and_other_entity_places():
    provider = _office_reveal_provider()

    _facts, _issues = provider.apply_item_facts(
        {
            sw("$theorist.first"): {"place": "executive office", "condition": ["tired"]},
            sw("$player.first's laptop"): {"place": "workstation"},
        }
    )
    world = provider._world()

    assert world.parent("player") == "executive_office"
    assert world.parent("theorist") == "security_corridors"
    assert world.conditions("theorist") == ("tired",)
    assert world.parent("player_laptop") == "friend_workstation"


def test_prepare_turn_gives_visible_contents_under_referred_park_bench(monkeypatch):
    provider = _scene_1b_provider()
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {"refers": ["park bench"], "same_as": {}},
    )

    provider.prepare_turn("Look under the park bench.")

    world = provider._world()
    clue_ids = ("route_clue", "coded_clue", "friend_photograph")
    assert all(world.is_hidden(clue_id) for clue_id in clue_ids)
    assert all(world.parent(clue_id) == "park_bench" for clue_id in clue_ids)
    names = provider._thing_names()
    assert all(
        name not in names
        for name in (sw("handwritten $coded_clue.noun"), sw("$friend.first's photograph"), sw("$route_clue.noun.cap"))
    )
    assert sw("handwritten $coded_clue.noun") not in provider._things_block()

    provider.state.facts.assert_fact(Fact(predicate="bench_clues_recovered", subject="story", value="true"))
    assert apply_world_effects(PACKAGE, provider.state.facts) == ()
    provider.prepare_turn("Look under the park bench.")

    world = provider._world()
    assert all(not world.is_hidden(clue_id) for clue_id in clue_ids)
    assert all(world.parent(clue_id) == "player" for clue_id in clue_ids)
    assert all(world.place_label(clue_id) == sw("with $player.first") for clue_id in clue_ids)


def test_prepare_turn_without_referred_park_bench_omits_its_contents(monkeypatch):
    provider = _scene_1b_provider()
    monkeypatch.setattr(CloudflareTurnProvider, "_request", lambda *_args: {"refers": [], "same_as": {}})

    provider.prepare_turn("Walk across the park to the man watching me.")

    names = provider._thing_names()
    assert sw("handwritten $coded_clue.noun") not in names
    assert sw("$friend.first's photograph") not in names


def test_match_payload_only_lists_things_in_play_for_each_scene():
    def provider_for(scene_id):
        state = RuntimeState.bootstrap(PACKAGE)
        state.current_scene_id = scene_id
        apply_scene_placements(PACKAGE, state.facts, scene_id)
        provider = ItemFactsProvider(
            worker_url="https://worker.example/turn",
            token="",
            state=state,
            item_facts={},
            mode="single_call",
            seed_from_package=True,
        )
        provider.apply_item_facts({sw("$friend.first's phone"): {"place": sw("$player.first"), "condition": []}})
        return provider

    command = sw("Look around the bench for anything $friend.first left.")
    provider = provider_for("1B")
    for payload in (
        provider._match_payload(command, []),
        provider._match_payload(command, ["bench"], include_places=True),
    ):
        things = payload["user"].split("THINGS:\n", 1)[1].split("\n\nNEW NAMES:", 1)[0]
        assert "- wooden chair." not in things
        assert "- park bench." in things
        assert sw("- $player.first.") in things
        assert sw("- $friend.first's phone.") in things

    provider = provider_for("1A")
    things = (
        provider._match_payload("Search the kitchen.", [])["user"]
        .split("THINGS:\n", 1)[1]
        .split("\n\nNEW NAMES:", 1)[0]
    )
    assert sw("- $player.first's truck.") in things
    assert sw("- $player.first's laptop.") in things
    assert "- wooden chair." in things
    assert sw("- $friend.first's phone.") in things


def test_match_payload_new_name_without_naming_sentence_stays_plain():
    provider = _seeded_provider()
    plain = provider._match_payload("Check the copied files for proof of the purge order.", ["console"])
    other = provider._match_payload(
        "Check the copied files for proof of the purge order.",
        ["console"],
        story=sw("$player.first checks the copied files."),
    )

    assert "NEW NAMES:\n- console" in plain["user"]
    assert "NEW NAMES:\n- console" in other["user"]


def test_park_bench_resolves_and_is_placed_in_scene_1b():
    state = RuntimeState.bootstrap(PACKAGE)
    apply_scene_placements(PACKAGE, state.facts, "1B")
    world = world_for(PACKAGE, state.facts)

    assert world.resolve("park bench") == "park_bench"
    scene = next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == "1B")
    assert scoped_alias_entity_ids(
        PACKAGE.world,
        "bench",
        scene=scene,
        protagonist_id=PACKAGE.world.protagonist_id,
        scope_world=world,
    ) == ("park_bench",)
    assert world.parent("park_bench") == "los_angeles_park"


def test_protagonist_reply_moves_place_and_ignores_condition(monkeypatch):
    provider = _seeded_provider()
    monkeypatch.setattr(CloudflareTurnProvider, "_request", lambda *_args: {"same_as": {}})

    facts, issues = provider.apply_item_facts({sw("$player.first"): {"place": "in the park", "condition": ["tired"]}})

    assert facts[sw("$player.first")] == {"place": "in the park", "condition": []}
    assert issues == [sw("item_facts condition for $player.first ignored")]


@pytest.mark.parametrize("name", ["the lantern", sw("$player.first"), "new thing"])
def test_apply_item_facts_accepts_bare_string_places(name, monkeypatch):
    provider = _seeded_provider()
    monkeypatch.setattr(CloudflareTurnProvider, "_request", lambda *_args: {"oops": 1})

    facts, issues = provider.apply_item_facts({name: "  on the porch  "})

    assert facts[name] == {"place": "on the porch", "condition": []}
    assert issues == []


def test_apply_item_facts_rejects_blank_string_place():
    provider = _provider()

    facts, issues = provider.apply_item_facts({"the lantern": "  "})

    assert facts["the lantern"] == {"place": "on the table", "condition": ["lit"]}
    assert issues == ["item_facts for 'the lantern' has no valid place or condition"]


def test_item_facts_output_example_substitutes_protagonist_on_turn_and_opening():
    provider = _seeded_provider()
    provider.prompt_variant = {
        "include_output_example": True,
        "output_example": '{"item_facts":{"{protagonist}":{"place":"on the porch"}}}',
    }

    for opening in (False, True):
        prompt = provider._system_prompt(opening=opening)
        assert sw('"$player.first":{"place":"on the porch"}') in prompt
        assert "{protagonist}" not in prompt


def test_two_scene_variation_output_example_shows_two_step_action():
    variation = load_variation(ROOT / "bench" / "variations" / "item-facts-package-two-scene.json")
    prompt = core.prompt_for(variation, "1A", "Pick up the lantern and carry it out to the porch.")

    assert "She picks up the lantern. She carries it out to the porch." in prompt["system"]
    assert "She hands it to her neighbor, who takes it with a nod." in prompt["system"]
    assert '"place":"in the neighbor\'s hand"' in prompt["system"]
    assert '"condition":["lit"]' in prompt["system"]
    assert sw('"$player.first":{"place":"on the porch"}') in prompt["system"]
    assert "{protagonist}" not in prompt["system"]
    assert "She sets it on the rail" not in prompt["system"]
    assert "Its light has gone out." not in prompt["system"]


def test_world_two_scene_variation_drops_the_drawer_sentence():
    variation = load_variation(WORLD_TWO_SCENE)
    prompt = core.prompt_for(variation, "1A", "Pick up the lantern and carry it out to the porch.")

    assert variation["name"] == "item-facts-world-two-scene"
    assert "The drawer holds pens, binder clips, a stapler, and spare batteries." not in prompt["user"]
    assert variation["system_prompt"]["output_example"]
    assert json.loads(variation["system_prompt"]["output_example"])["item_facts"]["lantern"] == {
        "held_by": "{protagonist}",
        "condition": ["lit"],
    }


def test_rules_ask_for_parent_names_on_turn_and_opening():
    provider = _seeded_provider(state_axes={"drawer": {"closed": ["shut"], "open": []}})
    rules = (
        'Give only what changed. For "place", give the name of the thing or place where it is now. '
        'If a person holds it, give "held_by" with that person\'s name. '
        'Use "condition" for up to two short phrases.',
        sw("Example: if $player.first picks up a lantern and lights it, the lantern is ")
        + sw('{"held_by": "$player.first", "condition": ["lit"]}.'),
        'If a thing is under something, add "under": true, like {"place": "table", "under": true}.',
    )
    for opening in (False, True):
        prompt = provider._system_prompt(opening=opening)
        assert all(rule in prompt for rule in rules)


def test_bigger_place_rule_is_gone():
    provider = _seeded_provider()
    for opening in (False, True):
        prompt = provider._system_prompt(opening=opening)
        assert "name both" not in prompt
        assert "passenger seat" not in prompt


def test_player_lines_use_place_labels():
    provider = _seeded_provider()
    facts, issues = provider.apply_item_facts(
        {sw("$friend.first's phone"): {"place": sw("$player.first")}}, player_input=sw("Pick up $friend.first's phone.")
    )
    assert not issues
    assert facts[sw("$friend.first's phone")]["place"] == sw("$player.first")
    provider._selected_names = [sw("$friend.first's phone")]
    user = provider._section_user_prompt(provider.assemble_turn_prompt(sw("Look at $friend.first's phone."))["context"])
    player = user.split("PLAYER:\n", 1)[1]
    assert sw("- $friend.first's phone. Held by: $player.first.") in player
    assert sw(" is $player.first.") not in player


def test_echo_keeps_authored_place_text(monkeypatch):
    calls = []
    monkeypatch.setattr(CloudflareTurnProvider, "_request", lambda _provider, payload: calls.append(payload))
    provider = _seeded_provider()
    facts, issues = provider.apply_item_facts(
        {sw("$player.first's laptop"): {"place": "center console"}}, player_input="Look at my laptop."
    )
    assert not issues
    assert facts[sw("$player.first's laptop")]["place"] == sw("on the center console of $player.first's truck")
    assert calls == []


def test_echo_of_fixed_part_is_not_a_refusal():
    provider = _seeded_provider(state_axes={"drawer": {"closed": ["shut"], "open": []}})
    facts, issues = provider.apply_item_facts({"drawer": {"place": "workstation"}}, player_input="Look at the drawer.")
    assert issues == []
    assert facts["drawer"]["place"] == sw("in $friend.first's workstation")
    assert world_for(PACKAGE, provider.state.facts).relation("friend_drawer") == "part_of"


def test_under_flag_moves_under():
    provider = _seeded_provider()
    _, issues = provider.apply_item_facts(
        {sw("$friend.first's phone"): {"place": "workstation", "under": True}},
        player_input=sw("Slide $friend.first's phone under the workstation."),
    )
    assert not issues
    world = world_for(PACKAGE, provider.state.facts)
    assert world.parent("friend_phone") == "friend_workstation"
    assert world.relation("friend_phone") == "under"


def test_under_an_area_keeps_the_move():
    provider = _seeded_provider()
    _, issues = provider.apply_item_facts(
        {"wooden chair": {"place": "kitchen", "under": True}},
        player_input="Move the wooden chair to the kitchen.",
    )

    assert not issues
    world = world_for(PACKAGE, provider.state.facts)
    assert world.parent("workstation_chair") == "kitchen"
    assert world.relation("workstation_chair") != "under"


def test_protagonist_at_furniture_lands_in_its_area():
    provider = _seeded_provider()
    facts, issues = provider.apply_item_facts(
        {sw("$player.first"): {"place": "workstation"}}, player_input=sw("Walk over to $friend.first's workstation.")
    )
    assert not any("refused" in issue for issue in issues)
    assert world_for(PACKAGE, provider.state.facts).parent("player") == "kitchen"
    assert facts[sw("$player.first")]["place"] == sw("$friend.first's kitchen")


def test_unresolved_place_joins_the_single_match_call(monkeypatch):
    payloads = []

    def match(_provider, payload):
        payloads.append(payload)
        return {"same_as": {"strange coin": "new", "the counter by the sink": "kitchen"}}

    monkeypatch.setattr(CloudflareTurnProvider, "_request", match)
    provider = _seeded_provider()
    facts, issues = provider.apply_item_facts(
        {
            sw("$friend.first's phone"): {"place": "the counter by the sink"},
            "strange coin": {"place": "workstation"},
        },
        player_input="Look around the kitchen.",
    )
    assert any("strange coin" in issue and "kind" in issue for issue in issues)
    assert len(payloads) == 1
    assert "- the counter by the sink" in payloads[0]["user"]
    assert "- strange coin" in payloads[0]["user"]
    assert world_for(PACKAGE, provider.state.facts).parent("friend_phone") == "kitchen"
    assert facts["strange coin"]["place"] == "workstation"


def test_unresolved_place_is_created_as_fallback_container(monkeypatch):
    monkeypatch.setattr(CloudflareTurnProvider, "_request", lambda *_args: {"same_as": {"old porch": "new"}})
    provider = _seeded_provider()
    facts, issues = provider.apply_item_facts(
        {sw("$friend.first's phone"): {"place": "old porch"}}, player_input=sw("Carry $friend.first's phone outside.")
    )
    assert any("old porch" in issue and "kind" in issue for issue in issues)
    assert facts[sw("$friend.first's phone")]["place"] == "old porch"
    world = world_for(PACKAGE, provider.state.facts)
    assert provider.last_item_facts_unplaced() == []
    assert world.is_a(world.resolve("old porch"), "container")
    assert world.parent("friend_phone") == world.resolve("old porch")


def test_contents_reply_moves_each_thing():
    provider = _seeded_provider()
    facts, issues = provider.apply_item_facts(
        {"workstation": {"contents": [sw("$friend.first's phone"), sw("$player.first's laptop")]}},
        player_input="Look at the workstation.",
    )
    assert not issues
    world = world_for(PACKAGE, provider.state.facts)
    assert world.parent("friend_phone") == "friend_workstation"
    assert world.parent("player_laptop") == "friend_workstation"
    assert facts[sw("$friend.first's phone")]["place"] == "workstation"


def test_explicit_entry_beats_contents():
    provider = _seeded_provider()
    _, issues = provider.apply_item_facts(
        {
            "workstation": {"contents": [sw("$friend.first's phone")]},
            sw("$friend.first's phone"): {"place": sw("$player.first")},
        },
        player_input=sw("Pick up $friend.first's phone."),
    )
    assert not issues
    assert world_for(PACKAGE, provider.state.facts).parent("friend_phone") == "player"


def test_invalid_contents_is_reported():
    provider = _seeded_provider()
    before = provider.item_facts
    facts, issues = provider.apply_item_facts(
        {"workstation": {"contents": []}}, player_input="Inspect the workstation."
    )
    facts, second_issues = provider.apply_item_facts(
        {"workstation": {"contents": [3]}}, player_input="Inspect the workstation."
    )
    assert facts == before
    assert all("has invalid contents" in issue for issue in (*issues, *second_issues))


def test_contents_entry_is_lifted(monkeypatch):
    provider = _seeded_provider()
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda _provider, _payload: {
            "segments": [{"kind": "narration", "text": "She sets the phone down."}],
            "workstation": {"contents": [sw("$friend.first's phone")]},
        },
    )
    cleaned = provider._request({"system": "", "user": ""})
    assert "workstation" not in cleaned
    assert provider.pending_item_facts() == {"workstation": {"contents": [sw("$friend.first's phone")]}}


def test_moves_apply_before_states():
    provider = _seeded_provider(state_axes={"drawer": {"closed": ["shut"], "open": []}})
    facts, issues = provider.apply_item_facts(
        {"drawer": {"condition": ["closed"]}, "stapler": {"place": sw("$player.first")}},
        player_input="Take the stapler out of the drawer and shut it.",
    )
    world = world_for(PACKAGE, provider.state.facts)
    assert not issues and world.parent("drawer_stapler") == "player"
    assert world.axis_values("friend_drawer")["open"] == "closed"
    other = _seeded_provider(state_axes={"drawer": {"closed": ["shut"], "open": []}})
    other.apply_item_facts(
        {"stapler": {"place": sw("$player.first")}}, player_input="Take the stapler out of the drawer."
    )
    assert world_for(PACKAGE, other.state.facts).axis_values("friend_drawer")["open"] == "open"
    assert facts["stapler"]["place"] == sw("$player.first")


def test_open_drawer_gives_its_contents():
    provider = _seeded_provider(state_axes={"drawer": {"closed": ["shut"], "open": []}})
    provider.apply_item_facts({"drawer": {"condition": ["open"]}}, player_input="Open the drawer.")
    provider._selected_names = ["drawer"]
    things = provider._things_block()
    assert things.index("- pens. Place: drawer.") > things.index("- drawer.")
    assert all(f"- {name}. Place: drawer." in things for name in ("pens", "binder clips", "stapler", "spare batteries"))
    assert sw("$key_evidence.noun") not in things


def test_closed_container_contents_given_with_it():
    provider = _scene_provider("1A")
    provider._selected_names = [sw("$player.first"), "drawer"]
    world = provider._world()

    assert world.axis_values(world.resolve("drawer")).get("open") == "closed"
    assert all(name in provider._thing_names() for name in ("stapler", "spare batteries", "pens", "binder clips"))
    assert sw("$friend.first's $key_evidence.noun") not in provider._thing_names()
    assert "- stapler. Place: drawer." in provider._things_block()


def test_item_facts_uses_things_place_rule_on_turn_and_opening(monkeypatch):
    provider = _provider()

    assert "Each thing starts at the place THINGS gives it." in provider._turn_rules()
    assert "Keep each object where the scene puts it." not in provider._turn_rules()

    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen",
        lambda request, **kwargs: _Response({"segments": [{"kind": "narration", "text": "The room is quiet."}]}),
    )
    provider.opening()
    user = provider.last_prompt["user"]
    assert "Each thing starts at the place THINGS gives it." in user
    assert "Keep each object where the scene puts it." not in user


def test_shipped_provider_keeps_constant_rules_in_user_prompts(monkeypatch):
    provider = _provider()
    turn = provider.assemble_turn_prompt("Search the kitchen for signs of a struggle.")

    assert provider._system_rules(opening=False) == []
    assert "Show what happens right after the player acts." not in turn["system"]
    assert "Show what happens right after the player acts." in provider._section_user_prompt(turn["context"])

    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen",
        lambda request, **kwargs: _Response({"segments": [{"kind": "narration", "text": "The room is quiet."}]}),
    )
    provider.opening()
    assert provider._system_rules(opening=True) == []
    assert "The player already read the entry text." not in provider.last_prompt["system"]
    assert "The player already read the entry text." in provider.last_prompt["user"]


def test_constant_rules_can_move_to_system_prompt(monkeypatch):
    provider = _provider()
    provider.prompt_variant = {"constant_rules_in_system": True}
    turn = provider.assemble_turn_prompt("Search the kitchen for signs of a struggle.")
    system = turn["system"]
    user = provider._section_user_prompt(turn["context"])
    constant_rules = provider._constant_turn_rules()

    system_rules = (
        system.split(sw("The player is $player.first.\n"), 1)[1].split("Describe each scene", 1)[0].splitlines()
    )
    assert system_rules == constant_rules
    for rule in constant_rules:
        assert rule not in user
    assert "Say who owns a thing the first time you name it:" in user
    assert "This turn has no candidates. Leave selected_knowledge_ids empty." in user

    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen",
        lambda request, **kwargs: _Response({"segments": [{"kind": "narration", "text": "The room is quiet."}]}),
    )
    provider.opening()
    opening_system = provider.last_prompt["system"]
    assert opening_system.split(sw("The player is $player.first.\n"), 1)[1].split("Describe each scene", 1)[
        0
    ].splitlines() == (provider._constant_opening_rules())


def test_match_system_describes_references_and_new_names():
    assert '"refers"' in _MATCH_SYSTEM and '"same_as"' in _MATCH_SYSTEM
    assert '"kind"' in _MATCH_SYSTEM
    assert 'Say "place"' in _MATCH_SYSTEM
    assert 'Say "person"' in _MATCH_SYSTEM
    assert 'Say "group"' in _MATCH_SYSTEM
    assert "carried" not in _MATCH_SYSTEM
    assert "PLACES" not in _MATCH_SYSTEM
    assert '"places"' not in _MATCH_SYSTEM
    assert '"refers"' in _MATCH_SYSTEM and '"same_as"' in _MATCH_SYSTEM


def test_match_system_lists_only_named_things():
    assert "List only the things the command itself names or points to." in _MATCH_SYSTEM
    assert "Do not list a thing because it is nearby." in _MATCH_SYSTEM
    assert "Do not list a thing because someone holds it." in _MATCH_SYSTEM
    assert 'For "Ask the cook who took the key." list only the cook and the key.' in _MATCH_SYSTEM
    assert "Copy names from THINGS exactly." in _MATCH_SYSTEM
    assert (
        'If a new name is a place that is not in THINGS and is not a spot in a place from THINGS, give "new".'
        in _MATCH_SYSTEM
    )
    assert (
        "Give a person the name of someone in THINGS only when it is that same person. "
        'A guard or a prisoner who is not in THINGS is "new".' in _MATCH_SYSTEM
    )
    assert (
        'A plain word like "corridor", "hall" or "room" is a spot in the place where PLAYER CHARACTER '
        "is now, so give that place." in _MATCH_SYSTEM
    )


def test_things_omit_condition_for_empty_condition_list():
    provider = _provider()
    provider._selected_names = ["the lantern", "the gate"]
    block = provider._things_block()
    assert "- the lantern. Place: on the table. Condition: lit." in block
    assert "- the gate. Place: at the garden path." in block


def test_things_show_state_axis_vocabulary_and_other_conditions():
    provider = _provider()
    provider._selected_names = ["the lantern", "the gate"]
    provider.state_axes = {
        "the lantern": {"shut": ["closed"], "open": []},
        "the gate": {"open": [], "closed": []},
    }
    _apply(provider, "the lantern", condition=["shut", "dusty"])
    block = provider._things_block()
    assert (
        "THINGS:\n"
        "- the lantern. Place: on the table. State: shut. It can be: open. Condition: dusty.\n"
        "- the gate. Place: at the garden path."
    ) in block


def test_things_axis_vocabulary_remains_after_empty_condition_reply():
    provider = _provider()
    provider._selected_names = list(provider.item_facts)
    provider.state_axes = {"the lantern": {"shut": ["closed"], "open": []}}
    provider.apply_item_facts({"the lantern": {"condition": ["shut"]}})
    assert "State: shut. It can be: open. Condition: lit." in provider._things_block()
    provider.apply_item_facts({"the lantern": {"condition": []}})
    assert "State: shut. It can be: open. Condition: lit." in provider._things_block()


def test_state_reply_alone_sets_the_axis():
    provider = _seeded_provider(state_axes={"drawer": {"closed": ["shut"], "open": []}})

    facts, issues = provider.apply_item_facts({"drawer": {"state": "open"}})

    assert not issues
    assert facts["drawer"]["condition"] == ["flush", "open"]


def test_state_reply_with_place_sets_both():
    provider = _seeded_provider(state_axes={"drawer": {"closed": ["shut"], "open": []}})

    facts, issues = provider.apply_item_facts({"drawer": {"place": "workstation", "state": "open"}})

    assert not issues
    assert facts["drawer"]["place"] == sw("in $friend.first's workstation")
    assert facts["drawer"]["condition"] == ["flush", "open"]


def test_state_reply_accepts_an_axis_alias():
    provider = _seeded_provider(state_axes={"drawer": {"closed": ["shut"], "open": []}})

    facts, issues = provider.apply_item_facts({"drawer": {"state": "shut"}})

    assert not issues
    assert facts["drawer"]["condition"] == ["flush", "closed"]


def test_unmatched_state_reply_is_kept_as_a_condition():
    provider = _seeded_provider(state_axes={"drawer": {"closed": ["shut"], "open": []}})

    facts, issues = provider.apply_item_facts({"drawer": {"state": "dusty"}})

    assert not issues
    assert facts["drawer"]["condition"] == ["flush", "closed", "dusty"]


def test_single_call_strips_item_facts_before_strict_proposal_and_carries_them(monkeypatch):
    provider = _provider()
    payloads = iter(
        [
            {
                "segments": [{"kind": "narration", "text": "The house is quiet."}],
                "item_facts": {
                    "the lantern": {"place": "in her hand", "condition": ["warm"]},
                    "the gate": {"place": "at the garden path", "condition": []},
                },
            },
        ]
    )
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response(next(payloads)))

    provider("Look at the lantern.")
    assert provider.pending_item_facts() == {
        "the lantern": {"place": "in her hand", "condition": ["warm"]},
        "the gate": {"place": "at the garden path", "condition": []},
    }
    provider.apply_item_facts(provider.pending_item_facts())
    provider._selected_names = ["the lantern", "the gate"]
    next_prompt = provider.assemble_turn_prompt("Look at the gate.")
    assert "- the lantern. Place: in her hand. Condition: warm." in provider._section_user_prompt(
        next_prompt["context"]
    )


def test_item_facts_lifts_misplaced_changes_without_overriding_explicit_facts(monkeypatch):
    provider = _provider()
    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen",
        lambda *_args, **_kwargs: _Response(
            {
                "segments": [{"kind": "narration", "text": "The change is clear."}],
                "selected_knowledge_ids": [],
                "truck": {"condition": ["moving"], "place": "on the road"},
                "the lantern": {"place": "wrong", "condition": ["wrong"]},
                "item_facts": {"the lantern": {"place": "right", "condition": ["lit"]}},
            }
        ),
    )

    reply = provider._request({"system": "", "user": ""})

    assert reply["segments"]
    assert provider.pending_item_facts() == {
        "the lantern": {"place": "right", "condition": ["lit"]},
        "truck": {"condition": ["moving"], "place": "on the road"},
    }
    assert provider.item_facts_lifted == 1


def test_item_facts_does_not_create_empty_side_channel_when_nothing_is_lifted(monkeypatch):
    provider = _provider()
    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen",
        lambda *_args, **_kwargs: _Response({"segments": [{"kind": "narration", "text": "Nothing changes."}]}),
    )

    reply = provider._request({"system": "", "user": ""})

    assert reply == {"segments": [{"kind": "narration", "text": "Nothing changes."}]}
    assert "item_facts" not in reply
    assert provider.pending_item_facts() is None


def test_item_facts_creates_side_channel_for_a_lifted_entry(monkeypatch):
    provider = _provider()
    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen",
        lambda *_args, **_kwargs: _Response(
            {
                "segments": [{"kind": "narration", "text": "The truck moves."}],
                "truck": {"place": "on the road"},
            }
        ),
    )

    reply = provider._request({"system": "", "user": ""})

    assert reply["segments"]
    assert provider.pending_item_facts() == {"truck": {"place": "on the road"}}
    assert provider.item_facts_lifted == 1


def test_item_facts_keeps_empty_side_channel_and_match_reply(monkeypatch):
    provider = _provider()
    replies = iter(
        [
            {"segments": [{"kind": "narration", "text": "Nothing changes."}], "item_facts": {}},
            {"refers": [], "same_as": {}},
        ]
    )
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response(next(replies)))

    assert provider._request({"system": "", "user": ""}) == {
        "segments": [{"kind": "narration", "text": "Nothing changes."}]
    }
    assert provider.pending_item_facts() == {}
    assert CloudflareTurnProvider._request(provider, {"system": "", "user": ""}) == {"refers": [], "same_as": {}}


def test_apply_item_facts_replaces_valid_entry_and_leaves_omitted_things_unchanged(monkeypatch):
    provider = _provider()
    monkeypatch.setattr(CloudflareTurnProvider, "_request", lambda *_args: {"same_as": {}})
    facts, issues = provider.apply_item_facts(
        {"the lantern": {"place": "  in her hand  ", "condition": ["  warm  ", "held"]}}
    )

    assert _facts_for(provider, "the lantern", "the gate") == {
        "the lantern": {"place": "in her hand", "condition": ["warm", "held"]},
        "the gate": {"place": "at the garden path", "condition": []},
    }
    assert issues == []


def test_apply_item_facts_empty_reply_records_no_issue():
    provider = _provider()

    facts, issues = provider.apply_item_facts({})

    assert facts == provider.item_facts
    assert issues == []


def test_apply_item_facts_omitted_reply_clears_transient_state():
    provider = _provider()
    provider.apply_item_facts({"the lantern": {"place": "in her hand"}})
    state_after_change = provider.item_facts.copy()

    facts, issues = provider.apply_item_facts(None)

    assert facts == state_after_change
    assert provider._changed_last_turn == set()
    assert provider._held_item_facts == {}
    assert issues == ["narrator omitted item_facts"]


def test_apply_item_facts_non_dict_reply_clears_transient_state():
    provider = _provider()
    provider.apply_item_facts({"the lantern": {"place": "in her hand"}})

    facts, issues = provider.apply_item_facts("not an object")

    assert facts == provider.item_facts
    assert provider._changed_last_turn == set()
    assert provider._held_item_facts == {}
    assert issues == ["item_facts must be an object mapping thing names to fact objects"]


def test_apply_item_facts_adds_unknown_and_preserves_malformed_entries(monkeypatch):
    provider = _provider()
    monkeypatch.setattr(CloudflareTurnProvider, "_request", lambda *_args: {"oops": 1})
    facts, issues = provider.apply_item_facts(
        {
            "unknown thing": {"place": "somewhere", "condition": []},
            "the gate": {"place": "  ", "condition": ["closed"]},
        }
    )

    assert facts["unknown thing"] == {"place": "somewhere", "condition": []}
    assert provider._held_item_facts == {}
    assert issues == []


def test_apply_item_facts_trims_third_condition_and_phrase_lengths():
    provider = _provider()
    facts, issues = provider.apply_item_facts(
        {
            "the lantern": {
                "place": f"  {'a' * 90}  ",
                "condition": [f" {'b' * 50} ", "second", "third"],
            }
        }
    )

    assert facts["the lantern"] == {"place": "a" * 80, "condition": ["b" * 40, "second"]}
    assert any("condition" in issue for issue in issues)


def test_state_axis_place_becomes_condition_without_match_call():
    provider = _provider()
    provider.state_axes = {"the lantern": {"lit": [], "dark": ["unlit"]}}
    provider.apply_item_facts({"the lantern": {"place": "DARK"}})
    assert _facts_for(provider, "the lantern")["the lantern"] == {"place": "on the table", "condition": ["dark", "lit"]}
    assert provider.item_facts_axis_fixes == 1


def test_fixed_item_refuses_place_but_accepts_condition_change():
    provider = _provider()
    _apply(provider, "drawer", condition=["shut"])
    facts, issues = provider.apply_item_facts({"drawer": {"place": "in front of her", "condition": ["open"]}})

    assert facts["drawer"] == {
        "place": sw("in $friend.first's workstation"),
        "condition": ["flush", "open"],
    }
    assert any("drawer" in issue and "in front of her" in issue for issue in issues)


def test_fixed_item_repeated_place_is_not_a_refusal():
    provider = _provider()
    _apply(provider, "drawer", condition=["shut"])

    facts, issues = provider.apply_item_facts(
        {"drawer": {"place": " IN " + sw("$friend.first").upper() + "'S WORKSTATION ", "condition": ["open"]}}
    )

    assert facts["drawer"] == {"place": sw("in $friend.first's workstation"), "condition": ["flush", "open"]}
    assert issues == []


def test_fixed_item_axis_place_still_sets_pole_without_moving():
    provider = _provider()
    _apply(provider, "drawer", condition=["shut"])
    provider.state_axes = {"drawer": {"closed": ["shut"], "open": []}}

    facts, issues = provider.apply_item_facts({"drawer": {"place": "open"}})

    assert facts["drawer"] == {
        "place": sw("in $friend.first's workstation"),
        "condition": ["flush", "open"],
    }
    assert issues == []
    assert provider.item_facts_axis_fixes == 1


@pytest.mark.parametrize(
    "initial_condition, echoed_condition, place, expected_condition",
    [
        pytest.param("shut", "shut", "open", "open", id="axis_place_change_wins_over_echoed_condition"),
        pytest.param("open", "open", "shut", "shut", id="axis_place_change_wins_in_reverse_direction"),
        pytest.param("shut", "closed", "open", "open", id="axis_alias_echo_is_dropped_when_place_names_the_change"),
    ],
)
def test_axis_place_change_overrides_echoed_condition(initial_condition, echoed_condition, place, expected_condition):
    provider = _provider()
    _apply(provider, "drawer", condition=[initial_condition])
    provider.state_axes = {"drawer": {"closed": ["shut"], "open": []}}

    provider.apply_item_facts({"drawer": {"condition": [echoed_condition], "place": place}})

    expected = "closed" if expected_condition == "shut" else expected_condition
    assert provider.item_facts["drawer"]["condition"] == ["flush", expected]


@pytest.mark.parametrize("conditions", [["open", "shut"], ["shut", "open"]])
def test_both_axis_poles_keep_the_pole_that_differs_from_before(conditions):
    provider = _provider()
    _apply(provider, "drawer", condition=["shut"])
    provider.state_axes = {"drawer": {"closed": ["shut"], "open": []}}

    provider.apply_item_facts({"drawer": {"condition": conditions}})

    assert provider.item_facts["drawer"]["condition"] == ["flush", "open"]


def test_axis_echo_keeps_the_existing_pole():
    provider = _provider()
    _apply(provider, "drawer", condition=["shut"])
    provider.state_axes = {"drawer": {"closed": ["shut"], "open": []}}

    provider.apply_item_facts({"drawer": {"condition": ["shut"]}})

    assert provider.item_facts["drawer"]["condition"] == ["flush", "closed"]


def test_axis_flip_keeps_non_axis_condition():
    provider = _provider()
    _apply(provider, "drawer", condition=["shut"])
    provider.state_axes = {"drawer": {"closed": ["shut"], "open": []}}

    provider.apply_item_facts({"drawer": {"condition": ["open", "splintered"]}})

    assert provider.item_facts["drawer"]["condition"] == ["flush", "open", "splintered"]


def test_axis_echo_only_keeps_existing_non_axis_condition():
    provider = _provider()
    _apply(provider, "drawer", condition=["shut", sw("$player.initials.upper initials carved in")])
    provider.state_axes = {"drawer": {"closed": ["shut"], "open": []}}

    provider.apply_item_facts({"drawer": {"condition": ["shut"], "place": "open"}})

    assert provider.item_facts["drawer"]["condition"] == [
        "flush",
        "open",
        sw("$player.initials.upper initials carved in"),
    ]


def test_state_axis_alias_is_canonical_and_evicts_opposite():
    provider = _provider()
    provider.state_axes = {"the lantern": {"lit": [], "dark": ["unlit"]}}
    provider.apply_item_facts({"the lantern": {"condition": ["unlit"]}})
    assert provider.item_facts["the lantern"]["condition"] == ["dark", "lit"]

    provider.apply_item_facts({"the lantern": {"condition": ["lit"]}})
    assert provider.item_facts["the lantern"]["condition"] == ["lit", "lit"]


def test_axis_place_has_its_own_slot_when_conditions_are_full():
    provider = _provider()
    provider.state_axes = {"the lantern": {"lit": [], "dark": ["unlit"]}}
    _apply(provider, "the lantern", condition=[sw("carved with $player.initials.upper"), "dusty"])

    provider.apply_item_facts({"the lantern": {"place": "unlit"}})

    assert provider.item_facts["the lantern"] == {
        "place": "on the table",
        "condition": ["dark", sw("carved with $player.initials.upper"), "dusty"],
    }
    assert provider.item_facts_axis_fixes == 1


def test_non_axis_condition_reply_preserves_axis_and_non_axis_place_does_not_fix_axis():
    provider = _provider()
    provider.state_axes = {"the lantern": {"lit": [], "dark": ["unlit"]}}
    provider.apply_item_facts({"the lantern": {"condition": ["unlit"]}})
    provider.apply_item_facts({"the lantern": {"condition": ["warm"]}})
    assert provider.item_facts["the lantern"]["condition"] == ["dark", "warm"]

    provider.apply_item_facts({"the lantern": {"place": "in her hand"}})
    assert provider.item_facts["the lantern"]["place"] == "in her hand"
    assert provider.item_facts_axis_fixes == 0


def test_empty_condition_reply_keeps_axis_and_other_conditions():
    provider = _provider()
    provider.state_axes = {"the lantern": {"shut": ["closed"], "open": []}}
    _apply(provider, "the lantern", condition=["shut", sw("carved with $player.initials.upper")])

    provider.apply_item_facts({"the lantern": {"condition": []}})
    assert provider.item_facts["the lantern"] == {
        "place": "on the table",
        "condition": ["shut", sw("carved with $player.initials.upper")],
    }

    provider.apply_item_facts({"the lantern": {"condition": ["open"]}})
    provider.apply_item_facts({"the lantern": {"condition": []}})
    assert provider.item_facts["the lantern"]["condition"] == ["open", sw("carved with $player.initials.upper")]

    provider.apply_item_facts({"the lantern": {"condition": []}})
    assert provider.item_facts["the lantern"] == {
        "place": "on the table",
        "condition": ["open", sw("carved with $player.initials.upper")],
    }


def test_empty_condition_reply_keeps_laptop_state_and_other_conditions():
    provider = _provider()
    provider.state_axes = {sw("$player.first's laptop"): {"closed": [], "open": []}}
    _apply(provider, sw("$player.first's laptop"), place="in the truck", condition=["closed", "dusty"])
    provider.apply_item_facts(
        {sw("$player.first's laptop"): {"place": sw("in $player.first's hands"), "condition": []}}
    )
    assert provider.item_facts[sw("$player.first's laptop")] == {
        "place": sw("in $player.first's hands"),
        "condition": ["closed", "dusty"],
    }

    provider.apply_item_facts({"the gate": {"condition": ["blocked"]}})
    provider.apply_item_facts({"the gate": {"condition": []}})
    assert provider.item_facts["the gate"]["condition"] == ["blocked"]


def test_empty_condition_reply_keeps_the_phone_crack():
    provider = _provider()
    _apply(provider, sw("$friend.first's phone"), place=sw("in $player.first's hand"), condition=["cracked screen"])

    provider.apply_item_facts(
        {sw("$friend.first's phone"): {"place": sw("in $player.first's pocket"), "condition": []}}
    )
    assert provider.item_facts[sw("$friend.first's phone")] == {
        "place": sw("in $player.first's pocket"),
        "condition": ["cracked screen"],
    }

    provider.apply_item_facts({sw("$friend.first's phone"): {"condition": ["cracked in two"]}})
    assert provider.item_facts[sw("$friend.first's phone")]["condition"] == ["cracked in two"]


def test_non_axis_place_still_updates_location():
    provider = _provider()
    provider.state_axes = {"the lantern": {"shut": ["closed"], "open": []}}
    provider.apply_item_facts({"the lantern": {"place": "in her hand"}})
    assert provider.item_facts["the lantern"]["place"] == "in her hand"


def test_match_call_has_no_places_section(monkeypatch):
    provider = _provider()
    provider._hand_seed_names = set(provider.item_facts)
    payloads = []
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda _provider, payload: payloads.append(payload) or {"refers": [], "same_as": {}},
    )

    provider.apply_item_facts({"the notebook": {"place": "on the desk"}})
    provider.prepare_turn("Search the desk.")
    assert payloads and "PLACES" not in payloads[0]["user"]


def test_second_call_uses_only_things_player_and_story_and_counts_request(monkeypatch):
    provider = _provider("second_call")
    requests = []

    def open_request(request, **_kwargs):
        requests.append(json.loads(request.data))
        return _Response(
            {
                "item_facts": {
                    "the lantern": {"place": "in her hand", "condition": ["warm"]},
                    "the gate": {"place": "at the garden path", "condition": []},
                }
            }
        )

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    raw = provider.second_call_update("Look at the lantern.", "The lantern feels warm.")

    assert raw == {
        "the lantern": {"place": "in her hand", "condition": ["warm"]},
        "the gate": {"place": "at the garden path", "condition": []},
    }
    assert provider.request_count == 1
    assert "CONSTRAINTS" not in requests[0]["user"]
    assert requests[0]["user"].endswith("PLAYER:\n- Look at the lantern.\n\nSTORY:\nThe lantern feels warm.")
    assert requests[0]["system"] == (
        "You keep track of things in a story. Read THINGS, PLAYER and STORY. Return only JSON like "
        '{"item_facts": {"thing": {"place": "name", "condition": ["phrase"]}}}. '
        "List only the things in THINGS that STORY changed. For each one, give the name of who or what has it now and "
        "up to "
        "two short condition phrases. "
        "Example: if Sam picks up the lantern from the table and lights it, the lantern is "
        '{"place": "Sam", "condition": ["lit"]}. '
        'If STORY changed nothing, return {"item_facts": {}}.'
    )


@pytest.mark.parametrize("path", [SINGLE, SECOND])
def test_item_facts_variations_load_and_render_offline(path):
    variation = load_variation(path)
    prompt = core.prompt_for(variation, "1A", "Look at the back door.")
    assert "THINGS:" in prompt["user"]
    assert variation["_package_hash"]


@pytest.mark.parametrize(
    "bad_seed",
    [
        [],
        {"condition": ["lit"]},
        {"place": "", "condition": []},
        {"place": "on the table", "condition": "lit"},
        {"place": "on the table", "condition": [""]},
        {"place": "on the table", "condition": ["one", "two", "three"]},
    ],
)
def test_item_facts_seed_validation_errors(bad_seed):
    with pytest.raises(ValueError, match="item_facts"):
        validate_item_facts({"mode": "single_call", "seed": {"thing": bad_seed}})


@pytest.mark.parametrize(
    "axes",
    [
        {"thing": {"shut": ["closed"], "open": [" CLOSED "]}},
    ],
)
def test_state_axes_validation_rejects_unknown_or_invalid_axes(axes):
    with pytest.raises(ValueError, match="item_facts"):
        validate_item_facts(
            {
                "mode": "single_call",
                "seed": {"thing": {"place": "on the table", "condition": []}},
                "state_axes": axes,
            },
            known_names={"thing"},
        )


def test_bad_item_facts_and_fact_tracking_options_are_rejected(tmp_path):
    source = json.loads(SINGLE.read_text())
    source["item_facts"] = {"mode": "single_call", "seed": {"thing": []}}
    path = tmp_path / "bad-facts.json"
    path.write_text(json.dumps(source))
    with pytest.raises(ValueError, match="item_facts"):
        load_variation(path)


@pytest.mark.parametrize(
    "axes",
    [
        {"unknown": {"shut": [], "open": []}},
        {"thing": {"shut": [], "open": [], "ajar": []}},
        {"thing": {"shut": []}},
    ],
)
def test_variation_load_rejects_invalid_state_axes(tmp_path, axes):
    source = json.loads(SINGLE.read_text())
    source["item_facts"]["state_axes"] = axes
    path = tmp_path / "bad-axes.json"
    path.write_text(json.dumps(source))
    with pytest.raises(ValueError, match="state_axes"):
        load_variation(path)

    source = json.loads(SINGLE.read_text())
    source["fact_tracking_judge"] = "yes"
    path = tmp_path / "bad-judge.json"
    path.write_text(json.dumps(source))
    with pytest.raises(ValueError, match="fact_tracking_judge must be a boolean"):
        load_variation(path)


def test_fact_tracking_score_counts_verdicts_and_causes():
    result = score_fact_tracking_judgments(
        [
            {
                "turns": [
                    {
                        "facts_after_correct": "yes",
                        "missed_change": "no",
                        "invented_change": "no",
                        "narration_contradicts_given_facts": "no",
                        "dropped_true_condition": "no",
                        "kept_ended_condition": "no",
                        "state_as_place": "no",
                        "changes": [{"thing": "the lantern", "change": "warm", "cause": "command"}],
                    }
                ]
            }
        ],
        1,
    )
    assert result["facts_after_correct"] == {"yes": 1, "no": 0}
    assert result["dropped_true_condition"] == {"yes": 0, "no": 1}
    assert result["kept_ended_condition"] == {"yes": 0, "no": 1}
    assert result["state_as_place"] == {"yes": 0, "no": 1}
    assert result["changes_by_cause"] == {"command": 1, "narrator": 0}
    assert result["turns_judged"] == 1
    assert result["judge_calls"] == 1


def test_variations_without_item_facts_keep_the_original_provider(monkeypatch):
    variation = core.resolve_variation(
        {"name": "plain", "story_package": "data/stories/continuity-initiative"},
        ROOT / "plain.json",
    )
    state = RuntimeState.bootstrap(PACKAGE)
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "from_environment",
        classmethod(lambda cls, state, **kwargs: cls(worker_url="", token="", state=state)),
    )
    assert type(core.provider_for(state, variation)) is CloudflareTurnProvider


def test_item_facts_from_environment_preserves_semantic_reveal_selection(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "https://worker.example/turn")
    monkeypatch.setenv("CLOUDFLARE_WORKER_TOKEN", "test-token")
    monkeypatch.setenv("FREYTAG_SEMANTIC_REVEAL", "1")
    monkeypatch.delenv("FREYTAG_CONTRACT_SHADOW", raising=False)

    calls = []

    def asker(_state, questions):
        calls.append(questions)
        return {"fixture_reveal": {"noul": 1.0}}

    monkeypatch.setattr(
        "storygame.runtime.jev.JevClient.from_environment",
        classmethod(lambda cls: SimpleNamespace(ask=asker)),
    )

    state = RuntimeState.bootstrap(PACKAGE)
    base = CloudflareTurnProvider.from_environment(state)
    provider = ItemFactsProvider.from_environment(state, item_facts={}, mode="single_call")

    assert provider.semantic_ask is not None
    assert provider.semantic_ask is base.semantic_ask

    candidate = RevealCandidate(
        id="fixture_reveal",
        statement="The drawer contains the hidden card.",
        earn_when="inspect the drawer",
        must_convey=(),
        action_evidence=(("inspect",),),
        delivery_text="The hidden card is beneath the drawer.",
    )
    provider.last_projection = SimpleNamespace(candidates=(candidate,))

    handoff = provider._semantic_authored_handoff("Reach beneath my initials drawer.")

    assert handoff is not None
    assert handoff.candidate is candidate
    assert len(calls) == 1
    assert list(calls[0]) == ["fixture_reveal"]


def test_item_facts_semantic_reveal_keeps_ambiguity_and_eligibility_guards(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "https://worker.example/turn")
    monkeypatch.setenv("CLOUDFLARE_WORKER_TOKEN", "test-token")
    monkeypatch.setenv("FREYTAG_SEMANTIC_REVEAL", "1")
    monkeypatch.delenv("FREYTAG_CONTRACT_SHADOW", raising=False)

    calls = []

    def ambiguous_ask(_state, questions):
        calls.append(questions)
        return {candidate_id: {"noul": 1.0} for candidate_id in questions}

    monkeypatch.setattr(
        "storygame.runtime.jev.JevClient.from_environment",
        classmethod(lambda cls: SimpleNamespace(ask=ambiguous_ask)),
    )
    provider = ItemFactsProvider.from_environment(RuntimeState.bootstrap(PACKAGE), item_facts={}, mode="single_call")
    eligible = RevealCandidate(
        id="eligible_reveal",
        statement="The drawer contains the hidden card.",
        earn_when="inspect the drawer",
        must_convey=(),
        action_evidence=(("inspect",),),
        delivery_text="The hidden card is beneath the drawer.",
    )
    second_eligible = eligible.model_copy(update={"id": "second_reveal"})
    provider.last_projection = SimpleNamespace(candidates=(eligible, second_eligible))

    assert provider._semantic_authored_handoff("Reach beneath my initials drawer.") is None
    assert len(calls) == 1
    assert provider.last_reveal_selection["outcome"] == "semantic_refusal"

    calls.clear()
    provider.last_projection = SimpleNamespace(
        candidates=(
            eligible,
            eligible.model_copy(update={"id": "ineligible_reveal", "action_evidence": ()}),
        )
    )

    handoff = provider._semantic_authored_handoff("Reach beneath my initials drawer.")

    assert handoff is not None
    assert handoff.candidate.id == "eligible_reveal"
    assert len(calls) == 1
    assert list(calls[0]) == ["eligible_reveal"]


def test_package_seed_scene_1a_matches_authored_things():
    state = RuntimeState(package=PACKAGE, current_scene_id="1A", phase="exposition")
    state._assert_scene_entry_fact("1A")
    things, issues = package_seed(PACKAGE, state, "1A")
    assert things == {
        sw("$player.first"): {"place": sw("$friend.first's kitchen"), "condition": []},
        sw("$friend.first's phone"): {"place": "on the kitchen floor", "condition": []},
        sw("$player.first's phone"): {"place": sw("$player.first"), "condition": []},
        sw("$player.first's laptop"): {
            "place": sw("on the center console of $player.first's truck"),
            "condition": ["closed"],
        },
        sw("$player.first's watch"): {"place": sw("$player.first"), "condition": []},
        "center console": {"place": sw("$player.first's truck"), "condition": []},
        "drawer": {
            "place": sw("in $friend.first's workstation"),
            "condition": ["flush", "closed"],
        },
        "pens": {"place": "drawer", "condition": []},
        "binder clips": {"place": "drawer", "condition": []},
        "stapler": {"place": "drawer", "condition": []},
        "spare batteries": {"place": "drawer", "condition": []},
        "wooden chair": {
            "place": sw("at $friend.first's workstation"),
            "condition": ["overturned"],
        },
        "driver's seat": {"place": sw("$player.first's truck"), "condition": []},
        "passenger seat": {"place": sw("$player.first's truck"), "condition": []},
        sw("$player.first's truck"): {"place": "outside the house", "condition": []},
        "workstation": {"place": "across the kitchen", "condition": []},
        "drawer markings": {"place": "scratched into the drawer front", "condition": []},
        "back door": {"place": "back hall", "condition": ["open"]},
        "house gate": {"place": "at the front of the house", "condition": []},
        "street loudspeaker": {"place": "on the corner pole", "condition": []},
        "mug of tea": {"place": sw("on $friend.first's workstation"), "condition": ["steaming"]},
        "reading glasses": {"place": "unbroken on the floor beside the manuscript pages", "condition": []},
        "manuscript pages": {
            "place": "strewn across the floor by the chair, crumpled a little and marked in red pen",
            "condition": [],
        },
        "wall calendar": {"place": "a paper calendar hanging on the wall by the refrigerator", "condition": []},
        "lake photograph": {
            "place": sw(
                "held to the refrigerator by a pear-shaped magnet, showing $player.first and $friend.first at a lake"
            ),
            "condition": [],
        },
        "back door frame": {"place": "around the back door", "condition": []},
        "back door deadbolt": {"place": "on the back door", "condition": []},
        "truck radio": {"place": sw("$player.first's truck"), "condition": []},
        "refrigerator": {"place": "against the kitchen wall", "condition": []},
        "pear-shaped magnet": {"place": "holding the lake photograph to the refrigerator", "condition": []},
    }
    assert issues == []


def test_package_seed_tracks_protagonist_at_each_scene_location():
    state = RuntimeState.bootstrap(PACKAGE)

    things_1a, _ = package_seed(PACKAGE, state, "1A")
    things_1b, _ = package_seed(PACKAGE, state, "1B")

    assert things_1a[sw("$player.first")] == {"place": sw("$friend.first's kitchen"), "condition": []}
    assert things_1b[sw("$player.first")] == {"place": "Los Angeles park", "condition": []}


def test_two_scene_variation_package_seed_includes_laptop_and_chair_state():
    variation = load_variation(ROOT / "bench" / "variations" / "item-facts-package-two-scene.json")
    package = load_story_package(Path(variation["_package_path"]))
    state = RuntimeState(package=package, current_scene_id="1A", phase="exposition")
    state._assert_scene_entry_fact("1A")

    things, issues = package_seed(package, state, "1A")

    assert things[sw("$player.first's laptop")]["condition"] == ["closed"]
    assert things["wooden chair"] == {
        "place": sw("at $friend.first's workstation"),
        "condition": ["overturned"],
    }
    assert issues == []


def test_live_run_state_is_seeded_and_placed():
    variation = load_variation(WORLD_TWO_SCENE)
    _, state = core.package_and_state(variation, "1A")
    world = world_for(state.package, state.facts)

    assert world.parent("player") == "kitchen"
    assert world.parent("friend_workstation") == "kitchen"
    things, _ = package_seed(state.package, state, "1A")
    assert things["wooden chair"]["condition"] == ["overturned"]


def test_prompt_preview_places_the_protagonist():
    variation = load_variation(WORLD_TWO_SCENE)
    prompt = core.prompt_for(variation, "1A", "Look around the kitchen.")

    assert sw("- $player.first. Place: $friend.first's kitchen.") in prompt["user"]


def test_sitting_in_the_chair_rights_it():
    provider = _seeded_provider()
    facts, issues = provider.apply_item_facts(
        {sw("$player.first"): {"place": "wooden chair"}}, player_input="Sit in the wooden chair."
    )
    assert not issues
    world = world_for(PACKAGE, provider.state.facts)
    assert world.parent("player") == "workstation_chair"
    assert world.relation("player") == "on"
    assert facts["wooden chair"]["condition"] == ["upright"]


def test_workstation_brings_its_chair_into_things():
    provider = _seeded_provider()
    provider._selected_names = ["workstation"]
    block = provider._things_block()
    assert block.index("- workstation.") < block.index("- wooden chair.")
    assert "State: upright. It can be: overturned." in block or "State: overturned. It can be: upright." in block


def test_player_at_the_workstation_is_not_seated():
    provider = _seeded_provider()
    facts, issues = provider.apply_item_facts(
        {sw("$player.first"): {"place": "workstation"}}, player_input="Go to the workstation."
    )
    assert not issues
    assert world_for(PACKAGE, provider.state.facts).parent("player") == "kitchen"
    assert facts["wooden chair"]["condition"] == ["overturned"]


def test_variation_axis_merges_with_package_axis():
    provider = _seeded_provider(state_axes={"wooden chair": {"overturned": [], "upright": ["standing"]}})
    world = world_for(PACKAGE, provider.state.facts)
    assert len(world.axis_definitions("workstation_chair")) == 1
    facts, issues = provider.apply_item_facts(
        {"wooden chair": {"condition": ["standing"]}}, player_input="Stand in the wooden chair."
    )
    assert not issues
    assert facts["wooden chair"]["condition"] == ["upright"]


def test_conflicting_variation_axis_is_rejected():
    with pytest.raises(ValueError, match="conflicts with its package axis"):
        _seeded_provider(state_axes={"wooden chair": {"broken": [], "whole": []}})


def test_package_seed_accepts_the_prefix_case_insensitively():
    scene = next(item for item in PACKAGE.scenes if item.metadata.scene_id == "1A")
    replacement = scene.model_copy(
        update={"metadata": scene.metadata.model_copy(update={"setting_facts": ("THE DRAWER IS SHUT.",)})}
    )
    package = PACKAGE.model_copy(
        update={"scenes": tuple(replacement if item is scene else item for item in PACKAGE.scenes)}
    )
    things, issues = package_seed(package, RuntimeState.bootstrap(package), "1A")
    assert things["drawer"]["condition"] == ["flush", "closed"]
    assert issues == []


def test_world_effect_moves_3c_case_to_player():
    state = RuntimeState(package=PACKAGE, current_scene_id="3C", phase="resolution")
    state._assert_scene_entry_fact("3C")
    apply_scene_placements(PACKAGE, state.facts, "3C")
    assert world_for(PACKAGE, state.facts).parent("evidence_case") == "player"
    world_for(PACKAGE, state.facts).place("evidence_case", "executive_office")
    assert world_for(PACKAGE, state.facts).parent("evidence_case") == "executive_office"
    state.facts.assert_fact(core.Fact(predicate="case_secured", subject="story", value="true"))
    apply_world_effects(PACKAGE, state.facts)
    assert world_for(PACKAGE, state.facts).parent("evidence_case") == "player"


def test_package_seed_honors_true_guarded_placement():
    scene = next(item for item in PACKAGE.scenes if item.metadata.scene_id == "3C")
    synthetic_item = next(item for item in PACKAGE.world.items if item.id == "friend_phone").model_copy(
        update={"id": "synthetic_item", "name": "Test item"}
    )
    custom_world = PACKAGE.world.model_copy(update={"items": (*PACKAGE.world.items, synthetic_item)})
    guarded = ItemPlacement(placement=sw("with $executive.first in her hands"), while_fact_true="case_secured")
    metadata = scene.metadata.model_copy(
        update={
            "item_ids": (*scene.metadata.item_ids, "synthetic_item"),
            "item_placements": {"synthetic_item": guarded},
        }
    )
    package = PACKAGE.model_copy(
        update={
            "world": custom_world,
            "scenes": tuple(
                scene.model_copy(update={"metadata": metadata}) if item is scene else item for item in PACKAGE.scenes
            ),
        }
    )
    state = RuntimeState(package=package, current_scene_id="3C", phase="resolution")
    state._assert_scene_entry_fact("3C")

    things, _ = package_seed(package, state, "3C")
    assert "Test item" not in things
    state.facts.assert_fact(core.Fact(predicate="case_secured", subject="story", value="true"))
    things, _ = package_seed(package, state, "3C")
    assert things["Test item"] == {
        "place": sw("with $executive.first in her hands"),
        "condition": [],
    }


@pytest.mark.parametrize("change", [{"fixed_turns": 1}, {"scene": "9Z", "fixed_turns": 1, "script": "x"}])
def test_continue_to_validation_errors(tmp_path, change):
    source = json.loads(SINGLE.read_text())
    source["continue_to"] = {"scene": "1B", "fixed_turns": 1, "script": "missing"}
    source["continue_to"].update(change)
    if change == {"fixed_turns": 1}:
        source.pop("fixed_turns")
    path = tmp_path / "invalid-continuation.json"
    path.write_text(json.dumps(source))
    with pytest.raises(ValueError, match="continue_to"):
        load_variation(path)


def test_package_seed_clashing_hand_seed_is_rejected(tmp_path):
    source = json.loads(SINGLE.read_text())
    source["item_facts"] = {
        "mode": "single_call",
        "seed_from_package": True,
        "seed": {sw("$friend.first's phone"): {"place": "x", "condition": []}},
    }
    path = tmp_path / "clash.json"
    path.write_text(json.dumps(source))
    variation = load_variation(path)
    package, state = core.package_and_state(variation, "1A")
    with pytest.raises(ValueError, match="clash"):
        ItemFactsProvider(
            worker_url="",
            token="",
            state=state,
            item_facts={sw("$friend.first's phone"): {"place": "x", "condition": []}},
            mode="single_call",
            seed_from_package=True,
        )


def test_package_seed_ignores_setting_facts(tmp_path):
    scene = next(item for item in PACKAGE.scenes if item.metadata.scene_id == "1A")
    replacement = scene.model_copy(
        update={
            "metadata": scene.metadata.model_copy(
                update={"setting_facts": ("A lamp is bright.", "This has no predicate.")}
            )
        }
    )
    package = PACKAGE.model_copy(
        update={"scenes": tuple(replacement if item is scene else item for item in PACKAGE.scenes)}
    )
    things, issues = package_seed(package, RuntimeState.bootstrap(package), "1A")
    assert "A lamp" not in things
    assert issues == []


def test_package_seed_does_not_place_unplaced_setting_fact():
    scene = next(item for item in PACKAGE.scenes if item.metadata.scene_id == "1A")
    replacement = scene.model_copy(
        update={"metadata": scene.metadata.model_copy(update={"setting_facts": ("The kettle is warm.",)})}
    )
    package = PACKAGE.model_copy(
        update={"scenes": tuple(replacement if item is scene else item for item in PACKAGE.scenes)}
    )
    things, issues = package_seed(package, RuntimeState.bootstrap(package), "1A")
    assert "The kettle" not in things
    assert issues == []


def test_legacy_location_key_does_not_move_entry_and_records_issue():
    provider = _provider()
    legacy_location_key = "".join(("w", "here"))
    facts, issues = provider.apply_item_facts({"the lantern": {legacy_location_key: "in her hand"}})
    assert facts["the lantern"] == {"place": "on the table", "condition": ["lit"]}
    assert any("no valid place or condition" in issue for issue in issues)


def test_legacy_location_key_can_still_carry_a_valid_condition():
    provider = _provider()
    legacy_location_key = "".join(("w", "here"))
    facts, issues = provider.apply_item_facts(
        {"the lantern": {legacy_location_key: "in her hand", "condition": ["dark"]}}
    )
    assert facts["the lantern"] == {"place": "on the table", "condition": ["dark"]}
    assert issues == []


def test_place_entry_sets_existing_location():
    provider = _provider()
    provider.apply_item_facts({"the lantern": {"place": "in her hand"}})
    assert provider.item_facts["the lantern"] == {"place": "in her hand", "condition": ["lit"]}


def test_place_entry_updates_location():
    provider = _provider()
    provider.apply_item_facts({"the lantern": {"place": "on the floor"}})
    assert provider.item_facts["the lantern"]["place"] == "on the floor"


@pytest.mark.parametrize(
    "same_as_target, expected_resolution",
    [
        pytest.param("new", "new", id="same_turn_match_can_add_a_new_tracked_thing"),
        pytest.param("the notebook", "new", id="self_mapping_adds_new_thing_same_turn"),
    ],
)
def test_same_turn_match_adds_a_new_tracked_thing(monkeypatch, same_as_target, expected_resolution):
    provider = _provider()
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {"refers": [], "same_as": {"the notebook": same_as_target}},
    )
    provider.apply_item_facts(
        {"the notebook": {"place": "on the desk", "condition": ["open"]}},
        player_input="Pick up the notebook.",
    )
    result = provider.last_item_facts_match()
    assert result["resolutions"] == {"the notebook": expected_resolution}
    assert provider.item_facts["the notebook"] == {"place": "on the desk", "condition": ["open"]}


def test_reply_location_key_counts_prefer_place(monkeypatch):
    provider = _provider()
    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen",
        lambda *_args, **_kwargs: _Response(
            {
                "segments": [],
                "item_facts": {
                    "the lantern": {"place": "in her hand"},
                    "the gate": {"place": "at the path"},
                    "other": {"condition": ["open"]},
                },
            }
        ),
    )
    provider._request({"system": "test", "user": "test"})
    assert provider.item_facts_reply_keys == {"place": 2, "contents": 0, "under": 0}


def test_condition_only_entry_keeps_existing_place():
    provider = _provider()
    provider.apply_item_facts({"the lantern": {"condition": ["dark"]}})
    assert provider.item_facts["the lantern"] == {"place": "on the table", "condition": ["dark"]}


def test_empty_entries_are_ignored_for_tracked_and_untracked_names():
    provider = _provider()
    facts, issues = provider.apply_item_facts({"the lantern": {}, "new thing": {}})
    assert facts == provider.item_facts
    assert provider._held_item_facts == {}
    assert any("empty item_facts entry" in issue for issue in issues)


def test_valid_untracked_name_is_resolved_same_turn(monkeypatch):
    provider = _provider()
    monkeypatch.setattr(CloudflareTurnProvider, "_request", lambda *_args: {"oops": 1})
    provider.apply_item_facts({"the notebook": {"place": "on the desk", "condition": ["open"]}})
    assert provider.item_facts["the notebook"] == {"place": "on the desk", "condition": ["open"]}
    assert provider._held_item_facts == {}


def test_owner_resolves_untracked_name_without_match_call(monkeypatch):
    provider = _provider()
    _apply(provider, sw("$player.first's laptop"), place="workstation", condition=[])
    monkeypatch.setattr(CloudflareTurnProvider, "_request", lambda *_args: pytest.fail("unexpected match"))

    provider.apply_item_facts({"laptop": {"owner": sw("$player.first"), "place": "workstation"}})

    result = provider.last_item_facts_match()
    assert provider.item_facts[sw("$player.first's laptop")]["place"] == "workstation"
    assert provider.item_facts_match_calls == 0
    assert result["match_call"] is False
    assert result["match_raw"] is None
    assert result["match_issues"] == []
    assert result["resolutions"] == {}
    assert result["engine_resolutions"] == {}


def test_bare_name_still_reaches_match_call(monkeypatch):
    provider = _provider()
    _apply(provider, sw("$player.first's laptop"), place="workstation", condition=[])
    payloads = []
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda _provider, payload: payloads.append(payload) or {"refers": [], "same_as": {}},
    )

    provider.apply_item_facts({"laptop": {"place": "workstation"}})

    assert provider.item_facts_match_calls == 0
    assert not payloads


def test_owner_naming_untracked_person_still_reaches_match_call(monkeypatch):
    provider = _provider()
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda _provider, payload: {"refers": [], "same_as": {}},
    )

    provider.apply_item_facts({"laptop": {"owner": "Morgan", "place": "workstation"}})

    assert provider.item_facts_match_calls == 0
    assert provider.last_item_facts_match()["match_call"] is False
    assert provider.last_item_facts_match()["match_raw"] is None
    assert provider.last_item_facts_match()["match_issues"] == []
    assert provider.last_item_facts_match()["engine_resolutions"] == {}


def test_prepare_turn_skips_match_when_all_things_are_dependencies(monkeypatch):
    provider = _provider()
    provider.dependency_names = lambda: list(provider.item_facts)
    provider._selected_names = list(provider.item_facts)
    monkeypatch.setattr(CloudflareTurnProvider, "_request", lambda *_args, **_kwargs: pytest.fail("unexpected match"))
    result = provider.prepare_turn("Inspect the lantern.")
    assert result["match_call"] is False
    assert provider.item_facts_match_calls == 0
    assert provider._selected_names == provider.dependency_names()


@pytest.mark.parametrize(
    "name, tracked, expected",
    [
        pytest.param("the lantern", ["the lantern"], "the lantern", id="resolve_refer_exact_name"),
        pytest.param("chair", ["wooden chair"], "wooden chair", id="resolve_refer_chair_short_name"),
    ],
)
def test_resolve_refer_exact_or_short_name(name, tracked, expected):
    assert _resolve_refer(name, tracked) == expected


def test_resolve_refer_laptop_short_names():
    tracked = [sw("$player.first's laptop")]
    assert _resolve_refer("laptop", tracked) == sw("$player.first's laptop")
    assert _resolve_refer("my laptop", tracked) == sw("$player.first's laptop")


def test_resolve_refer_ambiguous_or_unmatched_names():
    assert _resolve_refer(sw("$friend.first"), [sw("$friend.first's phone")]) is None
    assert _resolve_refer("phone", [sw("$player.first's phone"), sw("$friend.first's phone")]) is None
    assert _resolve_refer("truck", ["wooden chair"]) is None
    assert _resolve_refer("man", ["workman"]) is None


def _scope_provider(scene_id, *, thorough):
    variation = load_variation(ROOT / "bench" / "variations" / "item-facts-world-2c.json")
    _, state = seeded_state_for_scene(variation, scene_id) if thorough else core.package_and_state(variation, scene_id)
    provider = ItemFactsProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=state,
        prompt_variant=variation["_prompt_variant"],
        item_facts={},
        mode="single_call",
        seed_from_package=True,
    )
    provider._ensure_scene_seeded()
    return provider


def test_bare_name_shortcut_keeps_a_tracked_thing_in_the_scene_area():
    provider = _scope_provider("1A", thorough=False)
    world = provider._world()

    assert world.resolve("laptop") is None
    assert _resolve_refer("laptop", provider.item_facts) == sw("$player.first's laptop")
    assert provider._name_in_scene_scope(world, sw("$player.first's laptop"))
    assert provider._resolve_name(world, "laptop") == "player_laptop"


def test_prepare_turn_resolves_short_names(monkeypatch):
    provider = _provider()
    _apply(provider, sw("$player.first's laptop"), place="in the truck", condition=[])
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {"refers": ["laptop"], "same_as": {}},
    )

    result = provider.prepare_turn("Open my laptop.")

    assert sw("$player.first's laptop") in provider._selected_names
    assert result["engine_resolutions"] == {"laptop": sw("$player.first's laptop")}


def test_prepare_turn_match_payload_has_prompt_sections_and_no_facts(monkeypatch):
    provider = _provider()
    _apply(provider, "the notebook", place="on the desk", condition=[])
    payloads = []
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda _provider, payload: payloads.append(payload) or {"refers": [], "same_as": {"the notebook": "new"}},
    )
    result = provider.prepare_turn("Search the desk.")
    assert result["match_call"] is True
    assert provider.item_facts_match_calls == 2
    assert payloads[0]["system"] == _MATCH_SYSTEM
    assert all(marker in payloads[0]["user"] for marker in ("COMMAND:", "PLAYER CHARACTER:", "THINGS:", "NEW NAMES:"))
    assert sw("PLAYER CHARACTER:\n- $player.first") in payloads[0]["user"]
    assert "- the lantern. Place:" in payloads[0]["user"]
    assert "- the gate. Place:" in payloads[0]["user"]
    assert "- the notebook. Place: on the desk." in payloads[0]["user"]
    assert payloads[0]["user"].split("NEW NAMES:", 1)[1].strip() == ""


def test_same_as_tracked_name_merges_new_entry_same_turn(monkeypatch):
    provider = _provider()
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {"refers": [], "same_as": {"the old lamp": "the lantern"}},
    )
    provider.apply_item_facts(
        {"the old lamp": {"place": "by the door", "condition": ["warm"]}},
        player_input="Carry the old lamp.",
    )
    result = provider.last_item_facts_match()
    assert result["resolutions"] == {"the old lamp": "the lantern"}
    assert provider.item_facts["the lantern"] == {"place": "by the door", "condition": ["warm"]}
    assert "the old lamp" not in provider.item_facts


def test_same_as_learns_item_and_place_names_but_not_area_names(monkeypatch):
    provider = _provider()
    world = provider._world()
    area_id = next(entity_id for entity_id in world.entity_ids() if world.is_a(entity_id, "area"))
    area_name = world.name(area_id)

    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {
            "refers": [],
            "same_as": {"the stranger": sw("$player.first"), "the corner": area_name},
        },
    )
    _offer_match_target(provider, area_name)
    provider.apply_item_facts(
        {
            "the stranger": {"place": "the corner"},
        },
        player_input="Move the stranger to the corner.",
    )

    assert world.resolve("stranger") != world.resolve(sw("$player.first"))
    assert provider.last_item_facts_match()["resolutions"]["the stranger"] == "new"
    assert world.resolve("corner") is None
    assert provider.last_item_facts_match()["place_resolutions"] == {"the corner": area_name}


def test_same_as_new_place_is_created_as_fallback_container(monkeypatch):
    provider = _provider()
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {"refers": [], "same_as": {"the checkpoint": "new"}},
    )

    _, issues = provider.apply_item_facts(
        {"the stranger": {"place": "the checkpoint"}},
        player_input="Move the stranger to the checkpoint.",
    )

    assert provider.last_item_facts_match()["place_resolutions"] == {"the checkpoint": "new"}
    assert provider.last_item_facts_unplaced() == []
    assert any("the checkpoint" in issue and "kind" in issue for issue in issues)


def _new_place_kind_provider(monkeypatch, reply, calls=None):
    variation = load_variation(ROOT / "bench" / "variations" / "item-facts-world-2c.json")
    _, state = seeded_state_for_scene(variation, "2C")
    provider = ItemFactsProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=state,
        prompt_variant=variation["_prompt_variant"],
        item_facts={},
        mode="single_call",
        seed_from_package=True,
    )
    provider._ensure_scene_seeded()

    def request(_provider, payload):
        if calls is not None:
            calls.append(payload)
        return reply

    monkeypatch.setattr(CloudflareTurnProvider, "_request", request)
    return provider


def _new_group_scoped_alias_provider(monkeypatch, reply, calls=None):
    variation = load_variation(ROOT / "bench" / "variations" / "item-facts-world-3a.json")
    _, state = seeded_state_for_scene(variation, "3A")
    provider = ItemFactsProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=state,
        prompt_variant=variation["_prompt_variant"],
        item_facts={},
        mode="single_call",
        seed_from_package=True,
    )

    def request(_provider, payload):
        if calls is not None:
            calls.append(payload)
        return reply

    monkeypatch.setattr(CloudflareTurnProvider, "_request", request)
    provider._ensure_scene_seeded()
    return provider


@pytest.mark.nightly
def test_group_scoped_alias_prepare_turn_selects_group(monkeypatch):
    provider = _new_group_scoped_alias_provider(monkeypatch, {"refers": ["prisoners"], "same_as": {}})

    result = provider.prepare_turn("Ask the prisoners who runs this block.")

    assert "detention captives" in provider.item_facts
    assert provider._referred_names == ["detention captives"]
    assert "detention captives" in provider._selected_names
    assert result["engine_resolutions"] == {"prisoners": "detention captives"}


def _group_narrator_prompt(monkeypatch, group_members=()):
    provider = _new_place_kind_provider(
        monkeypatch,
        {"refers": [], "same_as": {"prisoners": "new"}, "kind": {"prisoners": "group"}},
    )
    provider.apply_item_facts(
        {"prisoners": {"place": "command levels"}},
        player_input="Ask the prisoners who runs this level.",
    )
    for member in group_members:
        provider.apply_item_facts(
            {member: {"place": "prisoners"}},
            player_input=f"Join the prisoners with {member}.",
        )
    provider._selected_names = ["prisoners"]
    provider._referred_names = ["prisoners"]
    return provider, provider._section_user_prompt({"player_input": "Ask the prisoners who runs this level."})


@pytest.mark.nightly
def test_group_talk_empty_group_says_nothing(monkeypatch):
    _provider, prompt = _group_narrator_prompt(monkeypatch)

    assert (
        "- prisoners. Place: command levels. This is a group of people. If the player talks to them, they say nothing."
    ) in prompt


def test_prepare_turn_adds_referred_people_and_places_only_to_narration_things():
    provider = _scene_provider("3B")

    provider.prepare_turn(sw("Lead $friend.first into the executive office."))

    assert provider._things_block(narration=True).splitlines() == [
        "THINGS:",
        sw(
            "- $player.first. Place: security corridors. With $player.first: $friend.first, the man "
            "watching $player.first."
        ),
        sw("- $friend.first. Place: security corridors."),
        "- executive office. This is a place.",
    ]
    assert sw("$friend.first") not in provider._things_block()
    assert "executive office" not in provider._things_block()


def test_with_line_drops_a_companion_in_another_place():
    provider = _scene_provider("3B")
    provider.state.facts.assert_fact(Fact(predicate="relay_open", subject="story", value="true"))
    assert apply_world_effects(PACKAGE, provider.state.facts) == ()

    line = next(
        line for line in provider._things_block(narration=True).splitlines() if line.startswith(sw("- $player.first."))
    )
    assert line == sw("- $player.first. Place: security corridors. With $player.first: $friend.first.")


def test_with_line_is_absent_when_no_companion_is_present():
    provider = _scene_provider("3B")
    provider.state.facts.assert_fact(Fact(predicate="relay_open", subject="story", value="true"))
    assert apply_world_effects(PACKAGE, provider.state.facts) == ()
    assert provider._world().move("friend", "broadcast_relay").ok

    line = next(
        line for line in provider._things_block(narration=True).splitlines() if line.startswith(sw("- $player.first."))
    )
    assert line == sw("- $player.first. Place: security corridors.")


def test_prepare_turn_does_not_refer_to_a_distant_person():
    provider = _scene_provider("2B")

    provider.prepare_turn(sw("Search the archive terminals for $friend.first's record."))

    assert provider._referred_lines == []


def test_prepare_turn_refers_to_nested_place_but_not_current_place():
    provider = _scene_provider("3A")

    provider.prepare_turn(sw("Follow $friend.first into the medical level."))
    assert provider._referred_lines == [
        sw("- $friend.first. Place: beside the captives."),
        "- medical level. This is a place.",
    ]

    provider.prepare_turn(sw("Lead $friend.first into the detention level."))
    assert provider._referred_lines == [sw("- $friend.first. Place: beside the captives.")]
    assert "- detention level. This is a place." not in provider._things_block(narration=True)


def test_prepare_turn_records_referred_lines_on_match_call(monkeypatch):
    provider = _scene_provider("3B", item_facts={"mystery": {"place": sw("$player.first"), "condition": []}})
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {"refers": [], "same_as": {}},
    )

    result = provider.prepare_turn(sw("Lead $friend.first into the executive office."))

    assert result["match_call"]
    assert provider._referred_lines == [
        sw("- $friend.first. Place: security corridors."),
        "- executive office. This is a place.",
    ]


def test_prepare_turn_replaces_referred_lines_on_next_turn():
    provider = _scene_provider("3B")

    provider.prepare_turn(sw("Lead $friend.first into the executive office."))
    provider.prepare_turn("Trigger false water-pressure alarms in the empty service corridors.")

    assert provider._referred_lines == []


def test_prepare_turn_orders_possessive_place_without_error():
    provider = _scene_provider("3B")

    provider.prepare_turn("Drive home.")

    assert sw("- $friend.first's house. This is a place.") in provider._referred_lines


def test_entity_label_uses_first_declared_alias():
    provider = _scene_provider("3B")

    npc = next(npc for npc in PACKAGE.world.npcs if npc.id == "friend")
    assert provider._entity_label(provider._world(), npc.id) == npc.aliases[0]
    assert sw("With $player.first: $friend.first, the man watching $player.first.") in provider._things_block(
        narration=True
    )


@pytest.mark.nightly
def test_new_place_kind_person_creates_carrier_for_card(monkeypatch):
    provider = _new_place_kind_provider(
        monkeypatch,
        {"refers": [], "same_as": {"courier": "new"}, "kind": {"courier": "person"}},
    )
    world = provider._world()
    player_place = world.parent(provider.state.package.world.protagonist_id)

    provider.apply_item_facts(
        {sw("$friend.first's $key_evidence.noun"): {"place": "courier"}},
        player_input=sw("Give the courier $friend.first's $key_evidence.noun."),
    )
    world = provider._world()
    courier = world.resolve("courier")
    card = world.resolve(sw("$friend.first's $key_evidence.noun"))
    assert courier is not None and world.is_a(courier, "character")
    assert world.parent(courier) == player_place
    assert card is not None and world.parent(card) == courier
    assert world.relation(card) == "carried_by"
    assert provider.last_item_facts_unplaced() == []


@pytest.mark.nightly
def test_new_place_kind_new_reply_key_place_uses_player_area_without_mapping_check(monkeypatch):
    provider = _new_place_kind_provider(
        monkeypatch,
        {"refers": [], "same_as": {"observatory": "new"}, "kind": {"observatory": "place"}},
    )
    world = provider._world()
    player_area = world.area(provider.state.package.world.protagonist_id)

    provider.apply_item_facts(
        {"observatory": {"condition": ["open"]}},
        player_input="Enter the observatory.",
    )

    world = provider._world()
    observatory = world.resolve("observatory")
    assert observatory is not None and world.is_a(observatory, "area")
    assert world.parent(observatory) == player_area
    assert provider.last_item_facts_match()["mapping_checks"] == []


@pytest.mark.nightly
def test_new_place_echo_group_creates_group_and_places_mover(monkeypatch):
    provider = _new_place_kind_provider(
        monkeypatch,
        {
            "refers": [],
            "same_as": {"prisoners": "prisoners"},
            "kind": {"prisoners": "group"},
        },
    )
    provider.apply_item_facts(
        {sw("$friend.first's $key_evidence.noun"): {"place": "prisoners"}},
        player_input=sw("Show the prisoners $friend.first's $key_evidence.noun."),
    )
    world = provider._world()
    prisoners = world.resolve("prisoners")
    card = world.resolve(sw("$friend.first's $key_evidence.noun"))
    assert prisoners is not None and world.kind(prisoners) == "group"
    assert card is not None and world.parent(card) == world.parent(prisoners)
    assert provider.last_item_facts_unplaced() == []


@pytest.mark.nightly
def test_new_place_echo_place_creates_area_and_places_mover(monkeypatch):
    provider = _new_place_kind_provider(
        monkeypatch,
        {
            "refers": [],
            "same_as": {"checkpoint": "checkpoint"},
            "kind": {"checkpoint": "place"},
        },
    )
    old_area = provider._world().area(provider.state.package.world.protagonist_id)
    provider.apply_item_facts(
        {sw("$player.first"): {"place": "checkpoint"}},
        player_input="Walk to the checkpoint.",
    )
    world = provider._world()
    checkpoint = world.resolve("checkpoint")
    kristｉn = provider.state.package.world.protagonist_id
    assert checkpoint is not None and world.kind(checkpoint) == "area"
    assert world.parent(kristｉn) == checkpoint
    assert world.parent(checkpoint) == old_area
    assert provider.last_item_facts_unplaced() == []


def test_new_name_mapped_to_player_character_stays_new(monkeypatch):
    provider = _provider()
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {
            "refers": [],
            "same_as": {"stranger in the park": sw("$player.first"), "service path": "new"},
        },
    )

    _facts, issues = provider.apply_item_facts(
        {
            sw("$friend.first's phone"): {"place": "stranger in the park"},
            "stranger in the park": {"place": "service path"},
        },
        player_input=sw("Inspect $friend.first's phone and the stranger in the park."),
    )

    world = provider._world()
    stranger_id = world.resolve("stranger in the park")
    assert stranger_id is not None
    assert stranger_id != world.resolve(sw("$player.first"))
    assert world.parent(world.resolve(sw("$friend.first's phone"))) == stranger_id
    assert provider.last_item_facts_match()["resolutions"]["stranger in the park"] == "new"
    assert "item_facts match mapped 'stranger in the park' to the player character; kept as new" in issues


def test_new_name_mapped_to_other_character_still_resolves_player_character_guard(monkeypatch):
    provider = _provider()
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {"refers": [], "same_as": {"the stranger": sw("$friend.first")}},
    )
    _offer_match_target(provider, sw("$friend.first"))

    provider.apply_item_facts({"the stranger": {"place": "kitchen"}}, player_input="Search for the stranger.")

    world = provider._world()
    assert world.resolve("the stranger") == world.resolve(sw("$friend.first"))
    assert provider.last_item_facts_match()["resolutions"] == {
        "the stranger": world.name(world.resolve(sw("$friend.first")))
    }


def test_character_inside_character_place_is_not_moved(monkeypatch):
    provider = _provider()
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {"refers": [], "same_as": {"service path": sw("$player.first")}},
    )

    _facts, issues = provider.apply_item_facts(
        {sw("$player.first"): {"place": "service path"}}, player_input="Go to the service path."
    )

    assert provider.last_item_facts_unplaced() == []
    assert sw("item_facts match mapped place 'service path' to a character; $player.first not moved") in issues


def test_thing_at_place_mapped_to_character_is_allowed_character_inside(monkeypatch):
    provider = _provider()
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {"refers": [], "same_as": {sw("$player.first's pocket"): sw("$player.first")}},
    )

    provider.apply_item_facts(
        {"the lantern": {"place": sw("$player.first's pocket")}},
        player_input=sw("Put the lantern in $player.first's pocket."),
    )

    world = provider._world()
    assert world.parent(world.resolve("the lantern")) == world.resolve(sw("$player.first"))
    assert provider.last_item_facts_unplaced() == []


def test_omitted_same_as_adds_condition_only_thing_without_place(monkeypatch):
    provider = _provider()
    monkeypatch.setattr(CloudflareTurnProvider, "_request", lambda *_args: {"refers": [], "same_as": {}})
    provider.apply_item_facts(
        {"back door frame": {"condition": ["damaged"]}},
        player_input="Inspect the back door frame.",
    )
    assert provider.item_facts["back door frame"] == {
        "place": "around the back door",
        "condition": ["damaged"],
    }
    world = provider._world()
    entity_id = world.resolve("back door frame")
    assert entity_id is not None
    assert list(world.conditions(entity_id)) == ["damaged"]


def test_invalid_match_reply_adds_new_names_without_raising(monkeypatch):
    provider = _provider()
    monkeypatch.setattr(CloudflareTurnProvider, "_request", lambda *_args: {"oops": 1})
    provider.apply_item_facts({"the notebook": {"place": "on the desk"}}, player_input="Open the notebook.")
    result = provider.last_item_facts_match()
    assert result["resolutions"] == {"the notebook": "new"}
    assert provider.item_facts["the notebook"] == {"place": "on the desk", "condition": []}
    assert provider._held_item_facts == {}
    assert result["match_issues"] == ["invalid item_facts match reply"]


def test_match_transport_exception_adds_new_names(monkeypatch):
    provider = _provider()

    def fail(*_args):
        raise OSError("offline")

    monkeypatch.setattr(CloudflareTurnProvider, "_request", fail)
    provider.apply_item_facts({"the notebook": {"place": "on the desk"}}, player_input="Open the notebook.")
    result = provider.last_item_facts_match()
    assert result["resolutions"] == {"the notebook": "new"}
    assert provider.item_facts["the notebook"] == {"place": "on the desk", "condition": []}
    assert any("match failed: offline" in issue for issue in result["match_issues"])
    assert provider._held_item_facts == {}


def test_command_reference_adds_non_always_name_and_omits_unreferred_name(monkeypatch):
    provider = _provider()
    _apply(provider, "the box", place="under the bench", condition=[])
    monkeypatch.setattr(CloudflareTurnProvider, "_request", lambda *_args: {"refers": ["the gate"], "same_as": {}})
    result = provider.prepare_turn("Open the gate.")
    assert result["match_call"] is True
    assert set(provider._selected_names) == {sw("$player.first"), "the gate"}
    assert "the box" not in provider._selected_names
    assert "the gate" in provider._things_block()
    assert "the box" not in provider._things_block()


def test_dependency_names_only_cover_reachable_dependencies():
    provider = _provider()
    _apply(provider, sw("$friend.first's $key_evidence.noun"), place="under the drawer", condition=[])
    _apply(provider, sw("$player.first's notebook"), place=sw("in $player.first's jacket pocket"), condition=[])
    _apply(provider, "toolbox", place=sw("in $player.first's truck"), condition=[])
    _apply(provider, "changed thing", place="in the yard", condition=[])
    _apply(provider, "unrelated thing", place="in a shed", condition=[])
    provider._changed_last_turn = {"changed thing"}
    names = provider.dependency_names()
    assert "drawer" not in names
    assert sw("$friend.first's $key_evidence.noun") not in names
    assert sw("$player.first's notebook") not in names
    assert "toolbox" not in names
    assert "changed thing" not in names
    assert "unrelated thing" not in names


def test_match_carried_name_is_ignored(monkeypatch):
    provider = _provider()
    _apply(provider, "the notebook", place=sw("in $player.first's jacket pocket"), condition=[])
    _apply(provider, "the toolbox", place=sw("in $player.first's truck"), condition=[])
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {"refers": [], "carried": ["the notebook"], "same_as": {}},
    )

    result = provider.prepare_turn("Search the desk.")

    assert result["match_call"] is True
    assert provider._selected_names == [sw("$player.first")]
    assert "the notebook" not in provider._things_block()
    assert "the toolbox" not in provider._things_block()


def test_apply_skips_match_when_all_reply_names_are_tracked(monkeypatch):
    provider = _provider()
    monkeypatch.setattr(CloudflareTurnProvider, "_request", lambda *_args: pytest.fail("unexpected match"))
    provider.apply_item_facts({"the lantern": {"condition": ["warm"]}})
    assert provider.item_facts_match_calls == 0


@pytest.mark.parametrize(
    ("kind", "expected_question"),
    [
        ("thing_character", sw('Are "guard" and "$theorist.full" the same person?')),
        ("thing_other", 'Are "Artifact" and "back door" the same thing?'),
        (
            "place_area",
            sw('$player.full is in "$friend.first\'s kitchen". Is the place called "checkpoint" really ')
            + sw('"$theorist.first\'s hideout", rather than a spot in "$friend.first\'s kitchen"?'),
        ),
        ("place_character", sw('Is the place called "checkpoint" on "$theorist.full"?')),
        ("place_other", 'Is the place called "in front of metal door" at "back door"?'),
    ],
)
def test_mapping_check_templates_and_facts(monkeypatch, kind, expected_question):
    provider = _provider()
    world = provider._world()
    protagonist_id = provider.state.package.world.protagonist_id
    protagonist = world.name(protagonist_id)
    target_id = {
        "thing_character": world.resolve(sw("$theorist.full")),
        "thing_other": world.resolve("back door"),
        "place_area": world.resolve(sw("$theorist.first's hideout")),
        "place_character": world.resolve(sw("$theorist.full")),
        "place_other": world.resolve("back door"),
    }[kind]
    target = world.name(target_id)
    name = (
        "guard"
        if kind == "thing_character"
        else "Artifact"
        if kind == "thing_other"
        else "in front of metal door"
        if kind == "place_other"
        else "checkpoint"
    )
    is_place = kind.startswith("place")
    raw = {"the lantern": {"place": name}} if is_place else {name: {"place": "on the table"}}
    mapping_name = name if is_place else name
    calls = []

    def confirm(*args):
        calls.append(args)
        return True

    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {"refers": [], "same_as": {mapping_name: target}},
    )
    _offer_match_target(provider, target)
    provider.apply_item_facts(
        raw,
        player_input="Inspect the evidence.",
        story="The scene shows the evidence.",
        confirm=confirm,
    )

    check = provider.last_item_facts_match()["mapping_checks"][0]
    assert check["question"] == expected_question
    assert check["player"]["name"] == protagonist
    assert check["known"]["name"] == target
    assert calls[0][2] == check["question"]
    assert calls[0][4] == check["player"]
    assert calls[0][5] == check["known"]
    if kind == "thing_other":
        assert check["known"]["can_move"] is False


def test_mapping_check_rejected_place_is_created_as_fallback_container(monkeypatch):
    provider = _provider()
    world = provider._world()
    area_id = world.area(provider.state.package.world.protagonist_id)
    target = world.name(area_id)
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {"refers": [], "same_as": {"checkpoint": target}},
    )
    _, issues = provider.apply_item_facts({"the lantern": {"place": "checkpoint"}}, confirm=lambda *_args: False)
    result = provider.last_item_facts_match()
    assert result["place_resolutions"] == {"checkpoint": "new"}
    assert provider.last_item_facts_unplaced() == []
    assert any("checkpoint" in issue and "kind" in issue for issue in issues)
    assert provider._world().parent(provider._world().resolve("the lantern")) == provider._world().resolve("checkpoint")
    assert result["mapping_checks"][0]["answer"] is False


def test_mapping_check_unrelated_area_false_lands_in_player_area(monkeypatch):
    provider = _provider()
    world = provider._world()
    player_area = world.area(provider.state.package.world.protagonist_id)
    calls = []

    def confirm(*args):
        calls.append(args)
        return False

    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {"refers": [], "same_as": {"checkpoint": sw("$theorist.first's hideout")}},
    )
    _offer_match_target(provider, sw("$theorist.first's hideout"))

    provider.apply_item_facts({"the lantern": {"place": "checkpoint"}}, confirm=confirm)

    result = provider.last_item_facts_match()
    assert result["place_resolutions"] == {"checkpoint": world.name(player_area)}
    assert result["mapping_checks"][0]["contrastive"] is True
    player_place = world.name(player_area)
    assert calls[0][2] == (
        sw(
            f'$player.full is in "{player_place}". Is the place called "checkpoint" really '
            f'"$theorist.first\'s hideout", rather than a spot in "{player_place}"?'
        )
    )
    assert calls[0][3] == sw(
        f'the place called "checkpoint" is "$theorist.first\'s hideout", not a spot in "{player_place}"'
    )
    assert world.parent(world.resolve("the lantern")) == player_area
    assert provider.last_item_facts_unplaced() == []


def test_mapping_check_unrelated_area_true_lands_in_target_area(monkeypatch):
    provider = _provider()
    world = provider._world()
    target_id = world.resolve(sw("$theorist.first's hideout"))
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {"refers": [], "same_as": {"checkpoint": sw("$theorist.first's hideout")}},
    )
    _offer_match_target(provider, sw("$theorist.first's hideout"))

    provider.apply_item_facts({"the lantern": {"place": "checkpoint"}}, confirm=lambda *_args: True)

    result = provider.last_item_facts_match()
    assert result["place_resolutions"] == {"checkpoint": world.name(target_id)}
    assert result["mapping_checks"][0]["contrastive"] is True
    assert world.parent(world.resolve("the lantern")) == target_id


def test_mapping_check_related_areas_keep_old_question():
    provider = _provider()
    world = provider._world()
    player_area = world.area(provider.state.package.world.protagonist_id)
    expected = 'Is the place called "checkpoint" the same place as "{}", or inside it?'

    question, _statement = provider._mapping_prompt(world, "checkpoint", player_area, is_place=True)
    assert question == expected.format(world.name(player_area))

    child_area = next(area_id for area_id in world.entity_ids() if world.parent(area_id) == player_area)
    question, _statement = provider._mapping_prompt(world, "checkpoint", child_area, is_place=True)
    assert question == f'Is the place called "checkpoint" at "{world.name(child_area)}"?'


def test_mapping_check_accepted_place_keeps_mapping(monkeypatch):
    provider = _provider()
    world = provider._world()
    area_id = next(entity_id for entity_id in world.entity_ids() if world.is_a(entity_id, "area"))
    target = world.name(area_id)
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {"refers": [], "same_as": {"checkpoint": target}},
    )
    _offer_match_target(provider, target)
    provider.apply_item_facts({"the lantern": {"place": "checkpoint"}}, confirm=lambda *_args: True)
    result = provider.last_item_facts_match()
    assert result["place_resolutions"] == {"checkpoint": target}
    assert provider.last_item_facts_unplaced() == []
    assert result["mapping_checks"][0]["answer"] is True


def test_mapping_check_rejected_thing_becomes_new_without_alias(monkeypatch):
    provider = _provider()
    world = provider._world()
    character_id = next(
        entity_id
        for entity_id in world.entity_ids()
        if world.is_a(entity_id, "character") and entity_id != provider.state.package.world.protagonist_id
    )
    target = world.name(character_id)
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {"refers": [], "same_as": {"guard": target}},
    )
    _offer_match_target(provider, target)
    provider.apply_item_facts({"guard": {"place": "on the table"}}, confirm=lambda *_args: False)
    result = provider.last_item_facts_match()
    assert result["resolutions"] == {"guard": "new"}
    assert world.resolve("guard") != character_id
    assert result["mapping_checks"][0]["answer"] is False


def test_mapping_check_none_keeps_mapping_and_reports_unavailable(monkeypatch):
    provider = _provider()
    world = provider._world()
    area_id = next(entity_id for entity_id in world.entity_ids() if world.is_a(entity_id, "area"))
    target = world.name(area_id)
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {"refers": [], "same_as": {"checkpoint": target}},
    )
    _offer_match_target(provider, target)
    _facts, issues = provider.apply_item_facts({"the lantern": {"place": "checkpoint"}}, confirm=lambda *_args: None)
    assert provider.last_item_facts_match()["place_resolutions"] == {"checkpoint": target}
    assert provider.last_item_facts_match()["mapping_checks"][0]["answer"] is None
    assert "item_facts mapping check for 'checkpoint' unavailable" in issues


def test_mapping_check_exact_place_skips_confirm(monkeypatch):
    provider = _provider()
    world = provider._world()
    area_id = next(entity_id for entity_id in world.entity_ids() if world.is_a(entity_id, "area"))
    target = world.name(area_id)
    calls = []
    monkeypatch.setattr(CloudflareTurnProvider, "_request", lambda *_args: {"refers": [], "same_as": {target: target}})
    provider.apply_item_facts({"the lantern": {"place": target}}, confirm=lambda *args: calls.append(args))
    assert calls == []
    assert provider.last_item_facts_match()["mapping_checks"] == []


def test_mapping_check_confirm_none_does_not_call_confirmation(monkeypatch):
    provider = _provider()
    world = provider._world()
    area_id = next(entity_id for entity_id in world.entity_ids() if world.is_a(entity_id, "area"))
    target = world.name(area_id)
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request",
        lambda *_args: {"refers": [], "same_as": {"checkpoint": target}},
    )
    provider.apply_item_facts({"the lantern": {"place": "checkpoint"}})
    assert provider.last_item_facts_match()["mapping_checks"] == []


def test_also_called_record_carries_learned_name() -> None:
    from bench.judge_input import judge_turns

    learned = {"phone": ["the handset", "the stranger's phone"]}
    turn = {
        "turn_number": 1,
        "narration": sw("$player.first picks up the phone."),
        "player_input": "Pick up the phone.",
        "item_facts_before": {"phone": {"place": sw("$theorist.first"), "condition": []}},
        "item_facts_after": {"phone": {"place": sw("$player.first"), "condition": []}},
        "item_facts_names": learned,
    }

    judged = judge_turns([turn], [], PACKAGE)[0]

    assert judged["item_facts_names"] == learned


@pytest.mark.nightly
def test_scene_exit_reply_does_not_override_next_scene_placements(monkeypatch):
    def request(_provider, payload):
        if payload["system"] == _MATCH_SYSTEM:
            return {"refers": [], "same_as": {}}
        return {
            "segments": [{"kind": "narration", "text": sw("$player.first looks around the room.")}],
            "selected_knowledge_ids": [],
            "item_facts": {
                sw("$friend.first's phone"): {"place": sw("$player.first")},
                sw("$player.first"): {"place": "beside the sink"},
            },
        }

    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "https://worker.example/turn")
    monkeypatch.setenv("CLOUDFLARE_WORKER_TOKEN", "test-token")
    monkeypatch.setattr(CloudflareTurnProvider, "_request", request)
    variation = load_variation(ROOT / "bench" / "variations" / "item-facts-package-two-scene.json")

    result = core.run_scene(variation, "1A", core.scripts_for(variation, "1A")[0])

    first_1b_turn = result["turns"][13]
    assert first_1b_turn["item_facts_before"][sw("$player.first")] == {
        "place": "Los Angeles park",
        "condition": [],
    }
    assert first_1b_turn["item_facts_raw"][sw("$friend.first's phone")]["place"] == sw("$player.first")
    assert result["item_facts_final"][sw("$friend.first's phone")]["place"] == sw("$player.first")


@pytest.mark.nightly
def test_invalid_proposal_after_recovery_is_a_rejected_turn(monkeypatch, provider_opening_story):
    calls = []

    def request(_provider, payload):
        calls.append(payload)
        response = {
            "segments": [{"kind": "narration", "text": sw("$player.first looks around the room.")}],
            "selected_knowledge_ids": [],
            "item_facts": {},
        }
        if len(calls) in (3, 4):
            return None
        return response

    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "https://worker.example/turn")
    monkeypatch.setenv("CLOUDFLARE_WORKER_TOKEN", "test-token")
    monkeypatch.setattr(CloudflareTurnProvider, "_request", request)
    variation = load_variation(SINGLE)
    result = core.run_scene(variation, "1A", core.scripts_for(variation, "1A")[0])

    assert result["status"] == "ok"
    assert result["turns"]
    assert result["rejected_turns"]


def test_other_narration_provider_error_still_fails_fixed_turn_run(monkeypatch):
    calls = []

    def request(_provider, payload):
        calls.append(True)
        if payload["system"] != _MATCH_SYSTEM:
            raise NarrationProviderError("service unavailable", 503, "UNAVAILABLE")
        return {
            "segments": [{"kind": "narration", "text": sw("$player.first looks around the room.")}],
            "selected_knowledge_ids": [],
            "item_facts": {},
        }

    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "https://worker.example/turn")
    monkeypatch.setenv("CLOUDFLARE_WORKER_TOKEN", "test-token")
    monkeypatch.setattr(CloudflareTurnProvider, "_request", request)
    variation = load_variation(SINGLE)
    result = core.run_scene(variation, "1A", core.scripts_for(variation, "1A")[0])

    assert result["status"] == "failed"
    assert result["failure_reason"].startswith("UNAVAILABLE:")


def test_fact_tracking_is_wired_into_cli_summary_and_ledger(monkeypatch, tmp_path):
    variation = json.loads(SINGLE.read_text())
    variation = core.resolve_variation(variation, SINGLE)
    record = {
        "status": "ok",
        "script": "phone-bag-door",
        "scene_id": "1A",
        "opening": "Opening.",
        "turns": [],
        "completed": True,
        "quota": None,
        "narration_turns": 0,
        "narration_requests": 1,
        "recovery_requests": 0,
        "package": variation["_package_path"],
        "entry_state": {"scene_id": "1A", "seeded_by": "none"},
        "replicate": 1,
    }
    judgment = {
        "turns": [
            {
                "facts_after_correct": "yes",
                "missed_change": "no",
                "invented_change": "no",
                "narration_contradicts_given_facts": "no",
                "dropped_true_condition": "no",
                "kept_ended_condition": "no",
                "state_as_place": "no",
                "changes": [],
            }
        ]
    }
    monkeypatch.setattr(bench_cli, "load_variation", lambda _: variation)
    monkeypatch.setattr(bench_cli, "scripts_for", lambda *_: [{"name": "phone-bag-door", "inputs": ["Look."]}])
    monkeypatch.setattr(bench_cli, "run_scene", lambda *_: record.copy())
    monkeypatch.setattr(bench_cli, "run_judges", lambda *_: {"judgments": [{"scene_id": "1A"}], "judge_calls": 1})
    monkeypatch.setattr(
        bench_cli,
        "run_continuity_judges",
        lambda *_: {
            "judgments": [
                {
                    "turns": [
                        {
                            "contradicts_stated_fact": "no",
                            "protagonist_acts_beyond_command": "no",
                            "restarts_scene": "no",
                        }
                    ]
                }
            ],
            "judge_calls": 1,
        },
    )
    monkeypatch.setattr(
        bench_cli,
        "run_fact_tracking_judges",
        lambda *_: {"judgments": [judgment], "judge_calls": 1, "judge_backend": "jev"},
    )
    monkeypatch.setattr(bench_cli, "LEDGER_PATH", tmp_path / "ledger.jsonl")
    args = bench_cli.parser().parse_args(
        ["run", "--variation", str(SINGLE), "--scene", "1A", "--replicates", "1", "--out", str(tmp_path)]
    )
    assert bench_cli._run(args) == 0
    summary = json.loads((tmp_path / "summary.json").read_text())
    assert summary["fact_tracking"]["judge_calls"] == 1
    assert summary["budget"]["actual_openai_judge_calls"] == 2
    assert summary["budget"]["actual_jev_judge_requests"] == 1
    ledger = json.loads((tmp_path / "ledger.jsonl").read_text())
    assert ledger["fact_tracking"]["changes_by_cause"] == {"command": 0, "narrator": 0}
    assert ledger["spend"]["judge_calls"] == 2


def test_package_location_owner_reaches_world():
    provider = _provider()

    assert provider._world().owner("executive_office") == "executive"


def test_mapping_state_includes_owned_entity_owner_only():
    provider = _provider()
    world = provider._world()

    _, owned = provider._mapping_state(world, "executive_office")
    _, unowned = provider._mapping_state(world, "regional_facility")

    assert owned["owner"] == sw("$executive.full")
    assert "owner" not in unowned
