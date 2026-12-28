"""A beat flagged waits_for_quiet_turn is held on a turn that delivered a find and fires on the next quiet turn.

Live 3A: the reunion embrace was followed by $theorist.first's "Roll call" joke on the same turn, and the vouch by the
"one word" joke. A held beat is never lost (it fires once, later) and never delays an unflagged deadline beat.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from storygame.runtime.draft_turn import run_draft_line
from storygame.story_cli import main
from storygame.story_package.loader import load_story_package
from storygame.story_source.diagnostics import SourceError
from storygame.story_source.yamlio import dumps_document, load_document
from tests.scene_harness import scene_engine
from tests.story_words import sw

SHIPPED = Path("data/stories/continuity-initiative")
FLAGGED = (
    "loop_word_3a",
    "block_still_listening_3a",
)
REVIEW_YES = json.dumps({"discovery_met": "yes", "answers_command": "yes", "changes_match": "yes", "conflicts": []})
REACHED = ("friend_reached", "watch_with_friend")


@pytest.fixture(scope="module")
def flagged_package(tmp_path_factory):
    root = tmp_path_factory.mktemp("flagged") / "continuity-initiative"
    shutil.copytree(SHIPPED, root)
    try:
        path = root / "source/scenes/3A.yaml"
        scene = load_document(path)
        for beat in scene["beats"]:
            if beat["id"] in FLAGGED:
                beat["where"] = "detention_level"
                beat["waits_for_quiet_turn"] = True
        path.write_text(dumps_document(scene), encoding="utf-8")
        return load_story_package(root), root
    except Exception as error:  # noqa: BLE001 - the red run must name the missing feature
        pytest.fail(f"waits_for_quiet_turn is not supported: {error}")


def _model(wanted_claim: str | None = None):
    def model(request):
        if request.kind == "review":
            return REVIEW_YES
        handle = None
        if wanted_claim is not None:
            handle = next((h for h, claim in request.handles.items() if claim == wanted_claim), None)
        return json.dumps(
            {
                "prose": sw("$player.first acts."),
                "attempt": {"about": [], "relocates": []},
                "clarify": [],
                "additions": [],
                "changes": [],
                "commitments": [],
                "discovery": handle,
            }
        )

    return model


def _turn(state, command: str, claim: str | None = None) -> str:
    return run_draft_line(state, command, _model(claim), earlier=[]).published


def test_flag_round_trips_through_the_story_cli(tmp_path, monkeypatch) -> None:
    root = tmp_path / "continuity-initiative"
    shutil.copytree(SHIPPED, root)
    monkeypatch.chdir(root / "source")
    assert main(["set", "beat:loop_word_3a.where", "detention_level"]) == 0
    assert main(["set", "beat:loop_word_3a.waits_for_quiet_turn", "true"]) == 0
    assert main(["fmt"]) == 0
    flags = {event.id: event.waits_for_quiet_turn for event in load_story_package(root).pacing.events}
    assert flags["loop_word_3a"] is True
    assert flags["block_still_listening_3a"] is False
    scene = load_document(root / "source/scenes/3A.yaml")
    beats = {beat["id"]: beat for beat in scene["beats"]}
    assert beats["loop_word_3a"]["waits_for_quiet_turn"] is True
    assert "waits_for_quiet_turn" not in beats["block_still_listening_3a"]


def test_loader_refuses_the_flag_without_a_where_place(tmp_path) -> None:
    root = tmp_path / "continuity-initiative"
    shutil.copytree(SHIPPED, root)
    path = root / "source/scenes/1A.yaml"
    scene = load_document(path)
    beat = next(item for item in scene["beats"] if item["id"] == "patrol_arrives_1a")
    assert "where" not in beat
    beat["waits_for_quiet_turn"] = True
    path.write_text(dumps_document(scene), encoding="utf-8")
    with pytest.raises(SourceError, match="needs a where place"):
        load_story_package(root)


def test_a_find_holds_the_first_quiet_turn_beat(flagged_package) -> None:
    package, _ = flagged_package
    state, engine = scene_engine(
        package,
        "3A",
        true_facts=("friend_reached", "uprising_prepared", "lemon_cake_calendar_read"),
        turn_index=2,
    )
    engine._activate_pacing()
    find = _turn(state, sw("Ask $friend.first about the lemon cake."), "k_sl_3a_h_r1")
    assert find
    assert "loop_word_3a" not in state.fired_event_ids
    later = _turn(state, "Wait.")
    assert "moved on one word" in later
    assert "loop_word_3a" in state.fired_event_ids


def test_each_held_line_prints_at_most_once(flagged_package) -> None:
    package, _ = flagged_package
    state, engine = scene_engine(
        package,
        "3A",
        true_facts=("friend_reached", "uprising_prepared", "lemon_cake_calendar_read"),
        turn_index=2,
    )
    engine._activate_pacing()
    texts = [_turn(state, sw("Ask $friend.first about the lemon cake."), "k_sl_3a_h_r1")]
    for _ in range(12):
        if state.current_scene_id != "3A":
            break
        texts.append(_turn(state, "Wait."))
    joined = " ".join(texts)
    assert joined.count("moved on one word") == 1
    assert joined.count("Right on time") <= 1


def test_the_idle_timeline_is_unchanged_by_the_flag(flagged_package) -> None:
    flagged, _ = flagged_package
    shipped = load_story_package(SHIPPED)

    def timeline(package):
        state, engine = scene_engine(
            package,
            "3A",
            true_facts=REACHED,
            turn_index=0,
        )
        engine._activate_pacing()
        seen = set(state.fired_event_ids)
        rows = []
        for _ in range(20):
            if state.current_scene_id != "3A":
                break
            _turn(state, "Wait.")
            new = sorted(state.fired_event_ids - seen)
            seen |= set(new)
            rows.append((state.turn_index, new))
        return rows

    assert timeline(flagged) == timeline(shipped)
