from copy import deepcopy
from pathlib import Path

from bench.judge_input import judge_turns
from storygame.runtime.item_facts import declared_axes_for_package
from storygame.story_package.loader import load_story_package

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def test_declared_axes_records_carry_axes_and_old_records_fill_them() -> None:
    state_axes = {"Claire's laptop": {"closed": ["shut"], "open": []}}
    axes = declared_axes_for_package(
        PACKAGE,
        ["drawer", "workstation chair", "Claire's laptop", "Josephine's phone"],
        state_axes,
    )
    assert axes["drawer"] == [["open", "closed"]]
    assert axes["workstation chair"] == [["overturned", "upright"]]
    assert axes["Claire's laptop"] == [["closed", "open"]]
    assert "Josephine's phone" not in axes

    turn = {
        "narration": "Claire opens the drawer and checks the phone.",
        "item_facts_before": {
            "drawer": {"place": "kitchen", "condition": ["closed", "unlocked"]},
            "Josephine's phone": {"place": "table", "condition": ["undamaged"]},
        },
        "item_facts_after": {
            "drawer": {"place": "kitchen", "condition": ["open", "unlocked"]},
            "Josephine's phone": {"place": "table", "condition": ["undamaged"]},
        },
    }
    judged = judge_turns([turn], [], PACKAGE, state_axes=state_axes)[0]
    assert judged["item_facts_axes"] == {
        "drawer": [["open", "closed"]],
    }
    assert judged["item_facts_before"]["drawer"]["condition"] == ["closed"]
    assert judged["item_facts_after"]["drawer"]["condition"] == ["open"]
    assert judged["item_facts_before"]["Josephine's phone"]["condition"] == []
    assert turn["item_facts_before"]["drawer"]["condition"] == ["closed", "unlocked"]


def test_declared_axes_strip_undeclared_conditions_from_old_records() -> None:
    turn = {
        "narration": "Open the drawer.",
        "item_facts_before": {"drawer": {"place": "kitchen", "condition": ["closed", "unlocked"]}},
        "item_facts_after": {"drawer": {"place": "kitchen", "condition": ["open", "unlocked"]}},
    }

    judged = judge_turns([turn], [], PACKAGE)[0]

    assert judged["item_facts_axes"] == {"drawer": [["open", "closed"]]}
    assert judged["item_facts_before"]["drawer"]["condition"] == ["closed"]
    assert judged["item_facts_after"]["drawer"]["condition"] == ["open"]
    assert turn["item_facts_after"]["drawer"]["condition"] == ["open", "unlocked"]


def test_judge_turns_projects_location_aliases_for_fact_places() -> None:
    turn = {
        "narration": "Claire follows Josephine into the maintenance tunnel.",
        "item_facts_before": {"Claire": {"place": "MAINTENANCE TUNNEL"}},
        "item_facts_after": {"Claire": {"place": "maintenance network"}, "phone": {"place": "unknown place"}},
    }

    judged = judge_turns([turn], [], PACKAGE)[0]

    assert judged["place_names"] == {
        "MAINTENANCE TUNNEL": [
            "maintenance network",
            "maintenance route",
            "maintenance routes",
            "maintenance tunnel",
            "maintenance tunnels",
        ],
        "maintenance network": [
            "maintenance network",
            "maintenance route",
            "maintenance routes",
            "maintenance tunnel",
            "maintenance tunnels",
        ],
    }


def test_judge_turns_projects_character_place_labels_without_changing_turn() -> None:
    turn = {
        "narration": "Claire checks the phone.",
        "item_facts_before": {
            "phone": {"place": "claire"},
            "note": {"place": "table"},
        },
        "item_facts_after": {
            "phone": {"place": "Josephine"},
            "note": {"place": "TABLE"},
        },
    }
    original = deepcopy(turn)

    judged = judge_turns([turn], [], PACKAGE)[0]

    assert judged["person_places"] == ["Josephine", "claire"]
    assert turn == original


def test_judge_turns_lists_fixed_things() -> None:
    turn = {
        "narration": "Claire opens the logistics computer with the Transit token.",
        "item_facts_before": {
            "LOGISTICS COMPUTER": {"place": "regional facility"},
            "Transit token": {"place": "Claire"},
        },
        "item_facts_after": {
            "logistics computer": {"place": "regional facility"},
            "Transit token": {"place": "Claire"},
        },
    }

    judged = judge_turns([turn], [], PACKAGE)[0]

    assert judged["fixed_things"] == ["logistics computer"]


def test_judge_turns_projects_authored_text_and_reveal_visibility() -> None:
    reveal = PACKAGE.knowledge_indexes.by_id["k_sl_1a_b_r0"]
    turns = [
        {
            "turn_number": 2,
            "scene_id": "1A",
            "authored_handoff_candidate_id": reveal.id,
            "narration": f"Claire searches beneath the drawer. {reveal.delivery_text}",
            "item_facts_before": {"Josephine's memory card": {"place": "with Claire"}, "phone": {}},
            "item_facts_after": {"Josephine's memory card": {"place": "with Claire"}, "phone": {}},
        },
        {
            "turn_number": 3,
            "scene_id": "1A",
            "narration": "Claire waits.",
            "item_facts_before": {"Josephine's memory card": {"place": "with Claire"}},
            "item_facts_after": {},
        },
    ]
    original = deepcopy(turns)

    judged = judge_turns(turns, [], PACKAGE)

    assert judged[0]["story_text"] == [reveal.delivery_text]
    assert judged[0]["narrator_narration"] == "Claire searches beneath the drawer."
    assert judged[0]["command"] == ""
    assert judged[0]["turn_text"] == [
        {"by": "narrator", "text": "Claire searches beneath the drawer."},
        {"by": "story", "text": reveal.delivery_text},
    ]
    assert "Josephine's memory card" not in judged[0]["item_facts_before"]
    assert "Josephine's memory card" in judged[0]["item_facts_after"]
    assert judged[1]["story_text"] == []
    assert judged[1]["narrator_narration"] == "Claire waits."
    assert judged[1]["item_facts_before"] == turns[1]["item_facts_before"]
    assert "Josephine's memory card" in judged[1]["item_facts_before"]
    assert turns == original


def test_judge_turns_projects_scene_bridge_after_turn() -> None:
    bridge = PACKAGE.scenes[0].metadata.bridge_text["t_1a_1b"]
    turn = {"turn_number": 13, "scene_id": "1A", "narration": bridge, "item_facts_before": {}}

    judged = judge_turns(
        [turn],
        [{"from_scene": "1A", "to_scene": "1B", "after_turn": 13, "advanced_offline": False}],
        PACKAGE,
    )

    assert judged[0]["story_text"] == [bridge]
    assert judged[0]["narrator_narration"] == ""
    assert turn == {"turn_number": 13, "scene_id": "1A", "narration": bridge, "item_facts_before": {}}


def test_judge_turns_strips_delivery_then_bridge_in_reverse_order() -> None:
    reveal = PACKAGE.knowledge_indexes.by_id["k_sl_1a_b_r0"]
    bridge = PACKAGE.scenes[0].metadata.bridge_text["t_1a_1b"]
    turn = {
        "turn_number": 13,
        "scene_id": "1A",
        "authored_handoff_candidate_id": reveal.id,
        "narration": f"Claire starts the truck. {reveal.delivery_text} {bridge}",
        "item_facts_before": {},
    }

    judged = judge_turns(
        [turn],
        [{"from_scene": "1A", "to_scene": "1B", "after_turn": 13, "advanced_offline": False}],
        PACKAGE,
    )

    assert judged[0]["story_text"] == [reveal.delivery_text, bridge]
    assert judged[0]["narrator_narration"] == "Claire starts the truck."


def test_judge_turns_keeps_narration_when_authored_text_is_not_a_suffix() -> None:
    reveal = PACKAGE.knowledge_indexes.by_id["k_sl_1a_b_r0"]
    narration = f"{reveal.delivery_text} Claire searches beneath the drawer."
    judged = judge_turns(
        [{"authored_handoff_candidate_id": reveal.id, "narration": narration}],
        [],
        PACKAGE,
    )

    assert judged[0]["narrator_narration"] == narration


def test_judge_turns_projects_typed_command_and_engine_prefix() -> None:
    turns = [
        {
            "player_input": "The engine walks to the kitchen. Search the workstation.",
            "typed_input": "Search the workstation.",
            "narration": "Claire searches the workstation.",
        },
        {"player_input": "Search the workstation.", "narration": "Claire searches it."},
    ]

    judged = judge_turns(turns, [], PACKAGE)

    assert judged[0]["command_typed"] == "Search the workstation."
    assert judged[0]["command"] == "Search the workstation."
    assert judged[0]["just_before"] == "The engine walks to the kitchen."
    assert judged[0]["turn_text"] == [
        {"by": "game", "text": "The engine walks to the kitchen."},
        {"by": "narrator", "text": "Claire searches the workstation."},
    ]
    assert judged[1]["command_typed"] == "Search the workstation."
    assert judged[1]["command"] == "Search the workstation."
    assert judged[1]["just_before"] == ""
    assert judged[1]["turn_text"] == [{"by": "narrator", "text": "Claire searches it."}]
    assert "command_typed" not in turns[0]


def test_judge_turns_projects_nested_place_contents_and_recorded_override() -> None:
    turn = {
        "scene_id": "1A",
        "narration": "Claire records the workstation.",
        "item_facts_after": {"workstation": {"place": "outside the house"}},
    }

    contents = judge_turns([turn], [], PACKAGE)[0]["place_contents"]

    assert "workstation" not in contents["kitchen"]
    assert "back door" in contents["kitchen"]
    assert "drawer" not in contents["kitchen"]
    assert "workstation" in contents["outside the house"]
    assert "drawer" in contents["outside the house"]
    assert "Josephine's memory card" not in contents["kitchen"]
    assert turn["item_facts_after"]["workstation"]["place"] == "outside the house"


def test_place_contents_resolves_tracked_names_and_nested_recorded_places() -> None:
    turn = {
        "scene_id": "1A",
        "narration": "Claire checks the phone and moves the truck.",
        "item_facts_names": {"Claire": ["Claire Donovan", "Claire's pocket"]},
        "item_facts_after": {
            "Josephine's phone": {"place": "Claire"},
            "Claire": {"place": "kitchen"},
            "note": {"place": "drawer"},
            "Claire's truck": {"place": "Los Angeles park"},
        },
    }

    contents = judge_turns([turn], [], PACKAGE)[0]["place_contents"]

    assert "Josephine's phone" in contents["Claire"]
    assert "Josephine's phone" in contents["kitchen"]
    assert "Josephine's phone" in contents["Josephine's house"]
    assert "Claire" in contents["kitchen"]
    assert "Claire" in contents["Josephine's house"]
    assert "Claire Donovan" not in contents["kitchen"]
    assert "note" in contents["kitchen"]
    assert "Claire's laptop" in contents["Los Angeles park"]


def test_place_contents_tracked_character_place_overrides_authored_item_place() -> None:
    turn = {
        "scene_id": "1A",
        "narration": "Claire checks Josephine's phone.",
        "item_facts_after": {
            "Claire": {"place": "Claire's truck"},
            "Josephine's phone": {"place": "Claire"},
        },
    }

    contents = judge_turns([turn], [], PACKAGE)[0]["place_contents"]

    assert "Josephine's phone" in contents["Claire's truck"]
    assert "Josephine's phone" not in contents["kitchen"]
