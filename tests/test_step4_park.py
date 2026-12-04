from pathlib import Path

from storygame.runtime.draft_names import bind_name
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.state import RuntimeState
from storygame.runtime.step4_live import recognised_names
from storygame.runtime.step4_scoring import score_gate_line
from storygame.story_package.loader import load_story_package

ROOT = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(ROOT)


def _state(scene_id: str) -> RuntimeState:
    if scene_id == "1A":
        return RuntimeState.bootstrap(PACKAGE)
    return state_from_snapshot(PACKAGE, load_entry_snapshot(ROOT, scene_id), ROOT)


def test_park_scoped_place_alias_binds_only_in_park_scene():
    assert bind_name(_state("1B"), "park").entity_id == "los_angeles_park"
    assert bind_name(_state("1A"), "park").status == "unavailable"


def test_park_scoped_place_word_stays_accepted_in_first_scene_narration():
    RuntimeEngine(
        _state("1A"),
        lambda _input: {"segments": [{"kind": "narration", "text": "The park is quiet."}]},
    ).turn("Search the room for evidence.")


def test_park_recognised_name_scores_as_scene_name():
    state = _state("1B")
    assert recognised_names(state, ["park", "", 3, "not here"]) == frozenset({"park"})
    record = type(
        "Record",
        (),
        {
            "parsed_reply": {"attempt": {"about": ["park"]}},
            "raw_replies": ["raw"],
            "model_calls": [],
            "stop": None,
            "outcome": "committed",
            "refusals": (),
            "changes": (),
        },
    )()
    score = score_gate_line(
        {"kind": "look", "about": [], "relocates": []},
        [record],
        {"scene": {"things": [], "people": [], "place": "Los Angeles park"}, "PLACES": {}},
        recognised={"park"},
    )
    assert score["names_thing_in_view"] is True
