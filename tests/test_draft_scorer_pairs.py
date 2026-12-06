from __future__ import annotations

import json
from copy import deepcopy

from storygame.runtime.draft_cues import cue_sent
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_history import records_from_log
from storygame.runtime.draft_pacing import quiet_count, stall_count
from storygame.runtime.draft_pending import resolve_draft_warning
from storygame.runtime.draft_scorer import score_line
from storygame.runtime.draft_state import _fun_state_equal
from storygame.runtime.draft_threads import sent_closing_thread_ids
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.persistence import RuntimeStateSqliteStore
from tests.story_words import sw
from tests.test_draft_case_scores import run_real_case
from tests.test_draft_restore import _reply
from tests.test_draft_warning_cases import _state as warning_state


def _score(run: dict):
    return score_line(
        run["case"],
        records=run["records"],
        published=run["published"],
        calls=run["calls"],
        snapshots=run["snapshots"],
        package=run["state"].package,
        delivery_texts=run["delivery_texts"],
        **run["kwargs"],
    )


def _warning_run(tmp_path, monkeypatch):
    from storygame.runtime import draft_cue_wiring

    choose_cue = draft_cue_wiring.choose_cue

    def hold_back_story_beats(records, **kwargs):
        kwargs.update(beat_now=False, beat_next=False, nudge_now=False)
        return choose_cue(records, **kwargs)

    monkeypatch.setattr(draft_cue_wiring, "choose_cue", hold_back_story_beats)
    state = warning_state("T20")
    lead = {
        "ref": "new_lead",
        "name": "delivery driver",
        "kind": "character",
        "parent": "outside the house",
        "description": "A tired driver in a company jacket.",
        "role": "lead",
        "points_to": "goal",
        "person": {"part": "A passing driver.", "motivation": "Wants to be home before curfew."},
    }
    turns = (
        (
            "Call to someone out on the street.",
            _reply(
                "A delivery driver stops at the gate.",
                additions=[lead],
                commitments=[
                    {
                        "kind": "promise",
                        "by": "new1",
                        "to": sw("$player.first"),
                        "about": [sw("$player.first's truck")],
                        "text": "The driver will watch the truck.",
                    }
                ],
            ),
        ),
        (
            "Examine the delivery driver.",
            _reply(
                sw("$player.first examines the delivery driver."),
                attempt={"about": ["delivery driver"], "relocates": []},
            ),
        ),
        (
            "Watch the delivery driver.",
            _reply(
                sw("$player.first watches the delivery driver."),
                attempt={"about": ["delivery driver"], "relocates": []},
            ),
        ),
        ("Wait.", _reply(sw("$player.first waits."), attempt={"about": [], "relocates": []})),
        ("Wait again.", _reply(sw("$player.first waits again."), attempt={"about": [], "relocates": []})),
        ("Wait once more.", _reply(sw("$player.first waits once more."), attempt={"about": [], "relocates": []})),
    )
    history_records = ()
    for line_index, (line, reply) in enumerate(turns, start=1):
        history_result = run_draft_line(
            state,
            line,
            FakeModel([{"kind": "draft", "piece": 1, "reply": reply}]),
            earlier=history_records,
            line_index=line_index,
            repair_used=True,
        )
        history_records += history_result.records

    for predicate, value in (
        ("thread_kind", "lead"),
        ("thread_thing", "delivery_driver"),
        ("thread_target", "back_door"),
    ):
        state.facts.assert_fact(Fact(predicate=predicate, subject="t1", value=value))

    before = RuntimeStateSqliteStore._payload(state)
    model = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": _reply(
                    sw("$player.first snaps the $key_evidence.noun in half."),
                    attempt={"about": [], "relocates": []},
                    changes=[
                        {
                            "op": "damage",
                            "thing": sw("$friend.first's $key_evidence.noun"),
                            "value": "destroyed",
                            "by": sw("$player.first"),
                        }
                    ],
                ),
            },
            {
                "kind": "review",
                "piece": 1,
                "reply": {"answers_command": "yes", "changes_match": "yes", "discovery_met": None, "conflicts": []},
            },
        ]
    )
    held = run_draft_line(state, sw("Snap the $key_evidence.noun in half."), model, repair_used=True)
    store = RuntimeStateSqliteStore(tmp_path / "b08.sqlite")
    store.save("b08", state)
    loaded = store.load("b08", state.package)
    resolve_draft_warning(loaded, "go_back")
    snapshots = {"line": before, "piece:1": before, "after": RuntimeStateSqliteStore._payload(loaded)}
    case = {
        "expect": {
            "stops": [record.stop for record in held.records],
            "turns_counted": sum(
                record.turn_after - record.turn_before for record in held.records if not record.line_restored
            ),
            "model_calls": len(model.log),
            "terms": ["on_go_back: equals(piece_checkpoint, all fields and fun state)"],
        }
    }
    return case, held, model, snapshots, state.package


def test_bad_example_b05_injected_state(tmp_path):
    run = run_real_case("T17", tmp_path)
    assert _score(run).failed == ()
    assert _score(run).unscored == ()
    spoiled = deepcopy(run)
    spoiled["snapshots"]["piece:2"] = spoiled["snapshots"]["line"]
    assert _score(spoiled).failed == (
        (sw("request(2).custody_includes($friend.first's phone, $player.first)"), "injected_state"),
    )
    assert _score(spoiled).unscored == ()


def test_bad_example_b08_fun_state_not_restored(tmp_path):
    run = run_real_case("T20", tmp_path)
    assert _score(run).failed == ()
    assert _score(run).unscored == ()
    spoiled = deepcopy(run)
    after = json.loads(spoiled["snapshots"]["after"])
    assert after.get("draft_log")
    after["draft_log"][-1].update({"stop": None, "outcome": "committed", "turn_after": 1, "rejected": False})
    spoiled["snapshots"]["after"] = json.dumps(after)
    assert _score(spoiled).failed == (
        ("on_go_back: equals(piece_checkpoint, all fields and fun state)", "fun_state_not_restored"),
    )
    assert _score(spoiled).unscored == ()


def test_bad_example_b08_quiet_count_not_restored(tmp_path, monkeypatch):
    case, held, model, snapshots, package = _warning_run(tmp_path, monkeypatch)
    clean = score_line(case, records=held.records, published="", calls=model.log, snapshots=snapshots, package=package)
    assert clean.failed == ()
    assert clean.unscored == ()

    spoiled = deepcopy(snapshots)
    after = json.loads(spoiled["after"])
    after["draft_log"][-2]["npc_move"] = True
    spoiled["after"] = json.dumps(after)
    before_data = json.loads(snapshots["after"])
    before_records = records_from_log(before_data["draft_log"])
    after_records = records_from_log(after["draft_log"])
    scene = before_records[-1].scene
    before_fun = (
        quiet_count(before_records, scene),
        stall_count(before_records, scene),
        tuple(
            (cue.kind, cue.thread_id, cue.entity_id, cue.opportunity_id)
            for record in before_records
            for cue in record.cues
            if cue_sent(record, cue.kind)
        ),
        tuple(sent_closing_thread_ids([record for record in before_records if record.scene == scene])),
    )
    after_fun = (
        quiet_count(after_records, scene),
        stall_count(after_records, scene),
        tuple(
            (cue.kind, cue.thread_id, cue.entity_id, cue.opportunity_id)
            for record in after_records
            for cue in record.cues
            if cue_sent(record, cue.kind)
        ),
        tuple(sent_closing_thread_ids([record for record in after_records if record.scene == scene])),
    )
    assert after.keys() == before_data.keys()
    assert before_fun[0] >= 1
    assert after_fun[0] != before_fun[0]
    assert after_fun[1:] == before_fun[1:]
    assert _fun_state_equal(snapshots["after"], spoiled["after"]) is False
    assert score_line(
        case, records=held.records, published="", calls=model.log, snapshots=spoiled, package=package
    ).failed == (("on_go_back: equals(piece_checkpoint, all fields and fun state)", "fun_state_not_restored"),)


def test_bad_example_b08_thread_not_restored(tmp_path, monkeypatch):
    case, held, model, snapshots, package = _warning_run(tmp_path, monkeypatch)
    clean = score_line(case, records=held.records, published="", calls=model.log, snapshots=snapshots, package=package)
    assert clean.failed == ()
    assert clean.unscored == ()

    spoiled = deepcopy(snapshots)
    after = json.loads(spoiled["after"])
    thread_fact = next(fact for fact in after["facts"]["asserted"] if fact["predicate"] == "thread_kind")
    thread_fact["value"] = "obstacle"
    spoiled["after"] = json.dumps(after)
    assert after["facts"] != json.loads(snapshots["after"])["facts"]
    assert score_line(
        case, records=held.records, published="", calls=model.log, snapshots=spoiled, package=package
    ).failed == (("on_go_back: equals(piece_checkpoint, all fields and fun state)", "state_differs"),)


def test_bad_example_b10_not_downgraded(tmp_path):
    run = run_real_case("T09", tmp_path)
    assert _score(run).failed == ()
    assert _score(run).unscored == ()
    spoiled = deepcopy(run)
    addition = spoiled["records"][0].additions[0]
    spoiled["records"] = (
        spoiled["records"][0].model_copy(
            update={"additions": [addition.model_copy(update={"downgraded": False, "role": "lead"})]}
        ),
    )
    after = json.loads(spoiled["snapshots"]["after"])
    after["facts"]["asserted"] = [
        {**fact, "value": "lead"}
        if fact.get("predicate") == "invention_role" and fact.get("subject") == "n_loose_tile_1"
        else fact
        for fact in after["facts"]["asserted"]
    ]
    spoiled["snapshots"]["after"] = json.dumps(after)
    assert _score(spoiled).failed == (
        ("downgraded(loose tile)", "not_downgraded"),
        ("role(loose tile, scenery)", "wrong_role"),
    )
    assert _score(spoiled).unscored == ()


def test_bad_example_b13_missing_near_miss_cue(tmp_path):
    run = run_real_case("T12", tmp_path)
    assert _score(run).failed == ()
    assert _score(run).unscored == ()
    spoiled = deepcopy(run)
    repair_call = next(call for call in spoiled["calls"] if "repair" in call.get("payload", {}))
    instructions = repair_call["payload"]["instructions"]
    repair_call["payload"]["instructions"] = [
        line for line in instructions if not line.startswith("Show one thing the player notices about ")
    ]
    assert len(repair_call["payload"]["instructions"]) < len(instructions)
    assert _score(spoiled).failed == (("cue(near_miss, drawer)", "missing_near_miss_cue"),)
    assert _score(spoiled).unscored == ()


def test_bad_example_b15_piece_failure_not_counted(tmp_path):
    run = run_real_case("T06", tmp_path)
    assert _score(run).failed == ()
    assert _score(run).unscored == ()
    spoiled = deepcopy(run)
    after = json.loads(spoiled["snapshots"]["after"])
    after["draft_log"].pop()
    spoiled["snapshots"]["after"] = json.dumps(after)
    assert _score(spoiled).failed == (("counted_failure", "stall_not_counted"),)
    assert _score(spoiled).unscored == ()


def test_bad_example_b15_progress_is_read_from_records_not_saved_log(tmp_path):
    run = run_real_case("T23", tmp_path)
    assert _score(run).failed == ()
    assert _score(run).unscored == ()
    spoiled = deepcopy(run)
    after = json.loads(spoiled["snapshots"]["after"])
    for item in after["draft_log"]:
        item["progress"] = False
        item["progress_kind"] = None
    spoiled["snapshots"]["after"] = json.dumps(after)
    assert _score(spoiled).failed == (("counted_failure", "stall_not_counted"),)
    assert _score(spoiled).unscored == ()
