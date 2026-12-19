import json

import pytest

from storygame.runtime.draft_wire import _row, render_draft, request_data


def payload():
    return {
        "instructions": ["First rule.", "Second rule."],
        "reply_format": {
            "fields": ["prose", "attempt", "clarify", "additions", "changes", "commitments", "discovery"],
            "prose": "Story text.",
            "attempt": {"about": "Names.", "relocates": "Moves.", "makes": "Makes."},
            "clarify": "Always include.",
            "additions": "No additions.",
            "changes": {
                "max": 1,
                "op": "Each change has an op.",
                "place": {"required": ["op", "thing"], "optional": ["under"], "thing": "The thing."},
            },
            "commitments": "No commitments.",
            "discovery": None,
        },
        "command": "Look at the kite.",
        "scene": {
            "protagonist": "Priya",
            "place": "the park",
            "people": [{"name": "Priya", "description": "A person."}],
            "things": [
                {
                    "name": "kite",
                    "place": "the park",
                    "conditions": [{"now": "still", "can_be": ["still", "moving"]}],
                    "notes": ["bright"],
                }
            ],
            "custody": [],
        },
        "outline": {"goal": "Find the trail.", "pressure": "The light is fading."},
        "PLACES": {
            "here": {"name": "the park", "description": "A broad lawn."},
            "reachable": [{"name": "the shed", "people": ["Mara"], "things": ["sled"]}],
            "shut": [{"name": "the road", "note": "the way is shut now"}],
            "WITH": ["Mara"],
        },
        "known": ["The kite is here."],
        "just_shown": "The kite trembles.",
        "earlier_in_line": [{"command": "Find the kite.", "about": ["kite"], "prose": "Priya finds it."}],
        "open_threads": [{"handle": "t1", "kind": "lead", "thing": "kite", "points_to": ["shed"]}],
        "opportunities": [{"handle": "o1", "earn_when": "Look closely."}],
        "remembered": {"thing": "kite", "description": "Its tail is torn."},
        "repair": {"previous_reply": "{}", "problems": [{"field": "prose", "problem": "Be present tense."}]},
    }


def test_render_draft_has_sections_in_order_and_preserves_plain_lines():
    system, user = render_draft(payload())
    assert system.splitlines()[:2] == ["First rule.", "Second rule."]
    assert "Example reply:" in system
    assert '"prose": "Priya drags the kite free of the sled.' in system
    assert system.index("REPLY FORMAT:") < len(system)
    assert user.index("CHARACTERS:") < user.index("SCENE:") < user.index("THINGS:") < user.index("PLACES:")
    assert user.endswith("PLAYER:\n- Priya. Place: the park.\n- Look at the kite.")


def test_render_without_outline():
    value = payload()
    value.pop("outline")

    system, user = render_draft(value)

    assert "Use the scene outline" not in system
    assert "Outline goal" not in user
    assert "Pressure" not in user


def test_render_outline_accepts_goal_only():
    value = payload()
    value["instructions"].append("Use the scene outline to guide the response.")
    value["outline"] = {"goal": "Find the trail."}

    system, user = render_draft(value)

    assert "Use the scene outline" in system
    assert "- Outline goal: Find the trail." in user
    assert "Pressure" not in user


def test_render_outline_rejects_unknown_keys():
    value = payload()
    value["outline"] = {"mystery": "not allowed"}

    with pytest.raises(ValueError, match="mystery"):
        render_draft(value)


def test_render_draft_rejects_unknown_keys():
    value = payload()
    value["scene"]["mystery"] = "no"
    with pytest.raises(ValueError, match="mystery"):
        render_draft(value)


def test_render_draft_never_prints_python_null_or_bool():
    system, user = render_draft(payload())
    assert "None" not in system + user
    assert "True" not in system + user
    assert "{'" not in system + user
    assert "Null." in system


def test_render_draft_omits_null_repair_fact_but_keeps_draft_words():
    value = payload()
    value["repair"]["problems"] = [
        {"field": "prose", "problem": "Keep the fact grounded.", "fact": None, "draft_words": "a bright kite"}
    ]

    _system, user = render_draft(value)

    assert "Fact:" not in user
    assert "Draft words: a bright kite." in user


def test_render_draft_renders_remembered_shapes_strictly():
    thing = payload()
    thing["remembered"] = {"thing": "kite", "description": "Its tail is torn."}
    _system, user = render_draft(thing)
    assert "- Remembered: kite. Its tail is torn." in user

    commitment = payload()
    commitment["remembered"] = {
        "kind": "promise",
        "by": "Mara",
        "text": "will open the shed",
        "about": ["kite", "shed"],
    }
    _system, user = render_draft(commitment)
    assert "- Remembered: Mara. will open the shed Kind: promise. About: kite, shed." in user

    invalid = payload()
    invalid["remembered"] = {"thing": "kite", "description": "Torn.", "about": ["kite"]}
    with pytest.raises(ValueError, match="about"):
        render_draft(invalid)

    invalid = payload()
    invalid["remembered"] = {"kind": "promise", "by": "Mara", "text": "open", "thing": "shed"}
    with pytest.raises(ValueError, match="thing"):
        render_draft(invalid)


def test_request_data_reads_new_and_old_rows():
    value = {"command": "Look."}
    assert request_data({"payload": value, "user": "not json"}) == value
    assert request_data({"user": json.dumps(value)}) == value


def test_row_with_placed_renders_placed_sentence_after_place():
    value = {"name": "kite", "place": "the park", "placed": "on the kitchen floor"}

    assert _row(value) == "- kite. Place: the park. It is on the kitchen floor."


def test_an_opportunity_row_has_no_needs():
    _system, user = render_draft(payload())

    assert "- o1: Look closely.." in user
    assert "Needs:" not in user


def test_render_draft_rejects_removed_opportunity_needs_key():
    value = payload()
    value["opportunities"][0]["needs"] = ["kite"]

    with pytest.raises(ValueError, match="needs"):
        render_draft(value)


def test_row_without_placed_renders_unchanged():
    value = {"name": "kite", "place": "the park"}

    assert _row(value) == "- kite. Place: the park."
