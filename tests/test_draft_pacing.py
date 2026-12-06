from __future__ import annotations

from dataclasses import replace

import pytest
from pydantic import ValidationError

from storygame.runtime.draft_pacing import (
    SceneBaseline,
    is_charged,
    npc_move_actor,
    pressure_seen,
    progress_kind,
    quiet_count,
    stall_count,
)
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.outcome_contract import classify_run

BASELINE = SceneBaseline(frozenset({"hero", "npc", "group", "place", "old"}), frozenset({"hero", "npc"}), "hero")


def rec(**changes) -> PieceRecord:
    warning_choice = changes.pop("choice", None)
    value = {
        "line_index": 1,
        "piece_index": 1,
        "command": "ignored",
        "scene": "s",
        "freytag_phase": "exposition",
        "objective_id": "objective",
        "turn_before": 0,
        "turn_after": 1,
        "outcome": "committed",
    }
    value.update(changes)
    if value.get("stop") is not None:
        value["turn_after"] = value["turn_before"]
    if value.get("stop") in {"clarification", "fixed", "infrastructure", "composed_rejected", "warning"}:
        value["outcome"] = "noncommitted"
    if value.get("stop") == "piece_failure":
        value.update(outcome="rejected", rejected=True)
    if value.get("stop") == "warning":
        value.update(
            game_break={},
            warning={"sources": ["dependency"], "threatened_ids": [], "choice": warning_choice},
        )
    return PieceRecord(**value)


def baseline(**kwargs) -> SceneBaseline:
    return replace(BASELINE, **kwargs)


def test_record_fields_are_strict_and_commitments_round_trip():
    item = rec(
        about_ids=["old"],
        commitments=[{"kind": "promise", "by": "npc", "to": "hero", "about": ["old"]}],
        objective_changed=True,
        changes=[{"op": "state", "thing": "npc", "by": "hero", "axis": "mood", "value": "calm", "previous": "tense"}],
    )
    assert item.commitments[0].about == ["old"]
    assert item.changes[0].previous == "tense"
    assert PieceRecord.model_validate_json(item.model_dump_json()) == item
    with pytest.raises(ValidationError):
        rec(commitments=[{"kind": "promise", "by": "npc", "about": ["old"], "extra": 1}])
    with pytest.raises(ValidationError):
        rec(commitments=[("promise", "npc", None, ["old"])])


@pytest.mark.parametrize(
    "item",
    [
        rec(stop="clarification"),
        rec(stop="fixed"),
        rec(stop="infrastructure"),
        rec(stop="composed_rejected"),
        rec(stop="piece_failure"),
        rec(stop="warning", choice=None),
        rec(stop="warning", choice="go_back"),
        rec(line_restored=True),
    ],
)
def test_uncharged_records_do_not_count_anywhere_or_enter_history(item):
    assert not is_charged(item)
    assert progress_kind(item, [], BASELINE) is None
    assert npc_move_actor(item, BASELINE) is None
    assert not pressure_seen([item], "s")
    assert quiet_count([item], "s") == 0
    assert progress_kind(rec(about_ids=["old"]), [item], BASELINE) == "exploration"


def test_continued_warning_is_charged():
    item = rec(stop="warning", choice="continue")
    assert is_charged(item)
    assert pressure_seen([item.model_copy(update={"pressure_event": True})], "s")


def test_reveal_requires_granted_and_exploration_is_new_old_world_id():
    denied = rec(discovery={"requested": "secret", "verdict": "no", "granted": False})
    granted = rec(discovery={"requested": "secret", "verdict": "yes", "granted": True})
    assert progress_kind(denied, [], BASELINE) is None
    assert progress_kind(granted, [], BASELINE) == "reveal"
    visit = rec(about_ids=["old"])
    assert progress_kind(visit, [visit], BASELINE) is None
    assert progress_kind(visit, [visit.model_copy(update={"scene": "other"})], BASELINE) == "exploration"
    assert progress_kind(rec(about_ids=["new"]), [], BASELINE) is None


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({"op": "place", "thing": "invented", "by": "hero", "to": "place"}, None),
        ({"op": "place", "thing": "old", "by": "hero", "to": "invented"}, None),
        ({"op": "place", "thing": "old", "by": "invented", "to": "place"}, None),
        ({"op": "state", "thing": "old", "by": "hero", "axis": "mood", "value": "happy"}, "change"),
    ],
)
def test_change_requires_old_world_entities(change, expected):
    assert progress_kind(rec(changes=[change]), [], BASELINE) == expected


def test_change_never_counts_a_reached_value_and_fields_include_under_and_axis():
    def move(**kw):
        return {"op": "place", "thing": "old", "by": "hero", "to": "place", **kw}

    assert progress_kind(rec(changes=[move()]), [rec(changes=[move(previous="elsewhere")])], BASELINE) is None
    assert (
        progress_kind(
            rec(changes=[move(previous="elsewhere")]), [], baseline(start_values={("old", "place"): ("place", False)})
        )
        is None
    )
    assert progress_kind(rec(changes=[move(previous="elsewhere")]), [], BASELINE) == "change"
    same_piece = [move(previous="elsewhere"), move(previous="place")]
    assert progress_kind(rec(changes=same_piece), [], BASELINE) == "change"
    assert (
        progress_kind(rec(scene="s", changes=[move(under=True)]), [rec(changes=[move(under=False)])], BASELINE)
        == "change"
    )
    state = {"op": "state", "thing": "old", "by": "hero", "axis": "mood", "value": "calm"}
    other_axis = {**state, "axis": "status"}
    assert progress_kind(rec(changes=[state]), [rec(changes=[other_axis])], BASELINE) == "change"
    assert progress_kind(rec(changes=[move(previous="third")]), [], BASELINE) == "change"


def test_damage_start_value_is_not_new_change():
    damage = {"op": "damage", "thing": "old", "by": "hero", "value": "destroyed"}
    assert progress_kind(rec(changes=[damage]), [], baseline(start_values={("old", "damage"): "destroyed"})) is None


def test_damage_start_different_value_is_new_change():
    damage = {"op": "damage", "thing": "old", "by": "hero", "value": "incapacitated"}
    assert progress_kind(rec(changes=[damage]), [], baseline(start_values={("old", "damage"): "destroyed"})) == "change"


def test_change_history_is_scene_local_and_prior_same_piece_changes_block_values():
    change = {"op": "state", "thing": "old", "by": "hero", "axis": "mood", "value": "calm", "previous": "tense"}
    assert progress_kind(rec(changes=[change]), [rec(scene="other", changes=[change])], BASELINE) == "change"
    first = {**change, "value": "tense", "previous": "old"}
    assert progress_kind(rec(changes=[first, change]), [], BASELINE) == "change"
    assert progress_kind(rec(changes=[change]), [rec(changes=[change])], BASELINE) is None


@pytest.mark.parametrize(
    "commitment",
    [
        {"kind": "promise", "by": "invented", "to": "hero", "about": ["old"]},
        {"kind": "promise", "by": "group", "to": None, "about": ["old"]},
        {"kind": "promise", "by": "npc", "to": None, "about": ["invented"]},
    ],
)
def test_commitment_requires_old_actor_character_and_subject(commitment):
    assert progress_kind(rec(commitments=[commitment]), [], BASELINE) is None


def test_commitment_repeat_and_objective_id_exception():
    commitment = {"kind": "promise", "by": "npc", "to": "hero", "about": ["old"]}
    item = rec(commitments=[commitment])
    assert progress_kind(item, [item], BASELINE) is None
    assert progress_kind(rec(commitments=[{**commitment, "about": ["objective"]}]), [], BASELINE) == "commitment"


@pytest.mark.parametrize("event", ["opened", "pursued_without_result", "closing_cue_sent", "closed_empty", "dangling"])
def test_only_paid_off_thread_event_counts(event):
    assert progress_kind(rec(thread_events=[{"thread_id": "t", "event": event}]), [], BASELINE) is None
    assert progress_kind(rec(thread_events=[{"thread_id": "t", "event": "paid_off"}]), [], BASELINE) == "thread"


def test_additions_alone_do_not_count_and_priority_is_declared_order():
    item = rec(additions=[{"ref": "r", "id": "new", "kind": "thing", "role": "x", "origin_turn": 1}])
    assert progress_kind(item, [], BASELINE) is None
    assert (
        progress_kind(
            rec(discovery={"requested": "x", "verdict": "yes", "granted": True}, about_ids=["old"]), [], BASELINE
        )
        == "reveal"
    )


def test_npc_move_actor_uses_old_nonprotagonist_changes_then_commitments():
    assert (
        npc_move_actor(
            rec(changes=[{"op": "state", "thing": "old", "by": "hero", "axis": "m", "value": "x"}]), BASELINE
        )
        is None
    )
    assert (
        npc_move_actor(
            rec(changes=[{"op": "state", "thing": "old", "by": "invented", "axis": "m", "value": "x"}]), BASELINE
        )
        is None
    )
    assert npc_move_actor(rec(commitments=[{"kind": "promise", "by": "npc", "about": ["old"]}]), BASELINE) == "npc"


def test_stall_groups_pieces_by_line_and_handles_recovery_failure_and_progress():
    records = [
        rec(line_index=1, piece_index=1),
        rec(line_index=1, piece_index=2, stop="clarification"),
        rec(line_index=2, piece_index=3, stop="piece_failure"),
        rec(line_index=3, piece_index=4, recovery={"cost_committed": True, "cost_shown": True}),
        rec(line_index=4, piece_index=5, recovery={"cost_committed": True, "cost_shown": False}),
        rec(line_index=5, piece_index=6),
        rec(line_index=5, piece_index=7, stop="clarification"),
    ]
    assert stall_count(records, "s") == 4
    assert stall_count([rec(line_index=1), rec(line_index=2, progress=True), rec(line_index=3)], "s") == 1
    assert stall_count([rec(line_index=1, line_restored=True, progress=True), rec(line_index=2)], "s") == 1
    assert stall_count([rec(scene="other"), rec()], "s") == 1


@pytest.mark.parametrize("stop", ["clarification", "fixed", "infrastructure", "composed_rejected"])
def test_stall_free_stops_pending_warning_and_go_back_do_not_add(stop):
    assert (
        stall_count([rec(stop=stop), rec(stop="warning", choice=None), rec(stop="warning", choice="go_back")], "s") == 0
    )


def test_quiet_and_pressure_start_after_pressure_and_reset_on_three_events():
    before = rec(pressure_event=True)
    quiet = rec(piece_index=2)
    npc = rec(piece_index=3, npc_move=True)
    reveal = rec(piece_index=4, discovery={"requested": "x", "verdict": "yes", "granted": True})
    assert not pressure_seen([rec(pressure_event=True, stop="clarification")], "s")
    assert quiet_count([before, quiet, npc, quiet, reveal, quiet], "s") == 1
    assert quiet_count([rec(pressure_event=True), rec(npc_move=True), rec(pressure_event=True)], "s") == 0


@pytest.mark.parametrize("stop", ["piece_failure", "clarification", "warning"])
def test_uncharged_pressure_does_not_start_or_reset_quiet(stop):
    item = rec(stop=stop, choice="go_back" if stop == "warning" else None, pressure_event=True)
    assert quiet_count([item, rec()], "s") == 0


def test_quiet_ignores_other_scenes_and_denied_discovery():
    records = [
        rec(pressure_event=True),
        rec(scene="other", pressure_event=True),
        rec(discovery={"requested": "x", "verdict": "no", "granted": False}),
        rec(),
    ]
    assert quiet_count(records, "s") == 2


def test_quiet_matches_classifier_pacing_for_committed_runs():
    records = [rec(pressure_event=True), rec(grounding_ids=["g"]), rec(), rec(npc_move=True), rec()]
    run = classify_run(
        {
            "entry_facts": [],
            "turns": [
                {
                    "turn": i + 1,
                    "outcome": "committed",
                    "rejected": False,
                    "game_break": None,
                    "committed_facts": [],
                    "grounding_ids": (["g"] if i == 1 else []),
                    "null_grounding_ids": [],
                    "candidates_offered": [],
                    "pressure_event": item.pressure_event,
                    "npc_move": item.npc_move,
                    "recovery": None,
                    "transition_cause": "none",
                    "story_complete": False,
                    "text": "",
                    "ending_latched": False,
                    "matched_candidate": None,
                }
                for i, item in enumerate(records)
            ],
        },
        {"pacing_window": None},
    )
    assert max(quiet_count(records[:index], "s") for index in range(len(records) + 1)) == run["pacing"]["quiet_stretch"]


def test_must_not_charge_restored_line_for_progress_npc_quiet_or_pressure():
    restored = rec(
        line_restored=True,
        about_ids=["old"],
        pressure_event=True,
        changes=[{"op": "state", "thing": "old", "by": "npc", "axis": "mood", "value": "calm"}],
    )
    assert progress_kind(restored, [], BASELINE) is None
    assert npc_move_actor(restored, BASELINE) is None
    assert quiet_count([rec(pressure_event=True), restored], "s") == 0
    assert not pressure_seen([restored], "s")


def test_must_not_let_restored_progress_change_stall_count():
    assert stall_count([rec(line_index=1), rec(line_index=2, line_restored=True, progress=True)], "s") == 1
    assert stall_count([rec(line_index=1, line_restored=True, progress=True)], "s") == 0


def test_must_not_ignore_previous_values_when_deciding_reached_change_values():
    back_to_yard = {"op": "place", "thing": "old", "by": "hero", "to": "yard", "previous": "box"}
    away = {"op": "place", "thing": "old", "by": "hero", "to": "box", "previous": "yard"}
    locations = baseline(preplay_ids=BASELINE.preplay_ids | {"yard", "box"})
    assert progress_kind(rec(changes=[back_to_yard]), [rec(changes=[away])], locations) is None
    assert progress_kind(rec(changes=[back_to_yard]), [], locations) == "change"
    same_previous = {"op": "state", "thing": "old", "by": "hero", "axis": "mood", "value": "yard", "previous": "yard"}
    assert progress_kind(rec(changes=[same_previous]), [], BASELINE) is None


def test_must_not_count_value_reached_by_uncharged_change_earlier_in_piece():
    first = {"op": "state", "thing": "old", "by": "outsider", "axis": "mood", "value": "B", "previous": "A"}
    second = {"op": "state", "thing": "old", "by": "hero", "axis": "mood", "value": "A", "previous": "B"}
    assert progress_kind(rec(changes=[second]), [], BASELINE) == "change"
    assert progress_kind(rec(changes=[first, second]), [], BASELINE) is None


def test_must_not_find_npc_actor_in_uncharged_failure_or_taken_back_warning():
    change = {"op": "state", "thing": "old", "by": "npc", "axis": "mood", "value": "calm"}
    assert npc_move_actor(rec(stop="piece_failure", changes=[change]), BASELINE) is None
    assert npc_move_actor(rec(stop="warning", choice="go_back", changes=[change]), BASELINE) is None


def test_must_not_count_more_than_one_stall_per_typed_line():
    pieces = [rec(line_index=1, piece_index=1), rec(line_index=1, piece_index=2)]
    assert stall_count(pieces, "s") == 1
    assert stall_count(pieces + [rec(line_index=2, piece_index=3), rec(line_index=2, piece_index=4)], "s") == 2


def test_must_not_reset_stall_for_uncharged_progress_warning_or_pending_record():
    stalled = rec(line_index=1)
    warning = rec(line_index=2, stop="warning", choice="go_back", progress=True)
    pending = rec(line_index=3, stop="clarification", progress=True)
    assert stall_count([stalled, warning], "s") == 1
    assert stall_count([stalled, pending], "s") == 1


def test_must_not_count_stalls_or_resets_from_other_scenes():
    stalled_other = rec(scene="other", line_index=1)
    progress_other = rec(scene="other", line_index=2, progress=True)
    assert stall_count([stalled_other], "s") == 0
    assert stall_count([rec(line_index=1), progress_other], "s") == 1


def test_must_not_start_quiet_count_on_npc_move_without_pressure():
    records = [rec(npc_move=True), rec(piece_index=2), rec(piece_index=3)]
    assert quiet_count(records, "s") == 0


def test_must_not_count_quiet_or_start_it_from_other_scenes():
    after_pressure = [
        rec(pressure_event=True, line_index=1),
        rec(scene="other", line_index=2),
        rec(scene="other", line_index=3),
        rec(line_index=4),
    ]
    pressure_elsewhere = [rec(scene="other", line_index=1, pressure_event=True), rec(line_index=2)]
    assert quiet_count(after_pressure, "s") == 1
    assert quiet_count(pressure_elsewhere, "s") == 0


def test_must_not_see_pressure_event_from_other_scene():
    assert not pressure_seen([rec(scene="other", pressure_event=True)], "s")
