"""A backup (recovery) line never fires on the turn the player earns the same outcome, in any scene.

Run 3 of the whole game: on 3A turn 13 the player gave the signal and the recovery beat also fired, so the text said
both "Kristin gives the signal" and "Michelle keys the signal herself", and the two-sealed-blocks cost hit a player who
had done the right thing. The audit below lists every timed beat that sets a fact an earnable find also commits and
checks that each one either rules the find out in its `when` or waits for after the reply.
"""

from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.story_package.loader import load_story_package
from storygame.story_source.yamlio import load_document
from tests.scene_harness import scene_engine
from tests.test_draft_turn import reply

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
SCENES = Path("data/stories/continuity-initiative/source/scenes")
IDLE = reply("Kristin looks around.", attempt={"about": [], "relocates": []})

# Beats that share a fact with an earnable find but cannot hurt the player, with the reason for each.
ALLOWED = {
    # They share only `friend_abduction_suspicion`; the door find itself is guarded by `back_door_examined: false`.
    ("1A", "player_steadies_1a"),
    ("1A", "door_from_side_yard_1a"),
    # The van is a set piece; sharing `facility_proof` with the first find is harmless.
    ("1C", "van_arrives_1c"),
    # After the guard on `detention_uprising_started` it waits for the turn's changes and rules out the signal find;
    # it shares only the background facts of the reunion and codes finds, which the engine treats as already known.
    ("3A", "signal_recovery_3a"),
    # The office is reached here only while `executive_office_reached` is false, so the earned arrival cannot repeat it;
    # it shares `case_recovered` with the bargain, which can only open after this beat has put the player in the office.
    ("3B", "office_auto_3b"),
    # It writes no text and fires only on the swapped-case path, where the bargain is closed to the player on purpose.
    ("3B", "swap_site_list_lost_3b"),
    # Charles's call is the escalation, not a recovery: its say variants hand over the site list only while
    # `detention_locations_secured` is false, so an earned bargain is never narrated a second time.
    ("3B", "charles_speaks_3b"),
}


def _norm(value: object) -> str:
    return str(value).lower()


def _flagged_beats() -> set[tuple[str, str]]:
    flagged: set[tuple[str, str]] = set()
    for path in sorted(SCENES.glob("*.yaml")):
        if ".match." in path.name:
            continue
        document = load_document(path)
        earned = []
        for reveal in document.get("reveals") or []:
            for variant in (reveal.get("variants") or {}).values():
                if variant.get("earn_when"):
                    commits = {key: _norm(value) for key, value in (variant.get("commits") or {}).items()}
                    for advantage in (variant.get("outcome") or {}).get("advantages") or []:
                        commits.setdefault(advantage, "true")
                    earned.append(commits)
        for beat in document.get("beats") or []:
            sets = {key: _norm(value) for key, value in (beat.get("sets") or {}).items()}
            hits = [c for c in earned if any(c.get(key) == value for key, value in sets.items())]
            if not hits:
                continue
            when = {key: _norm(value) for key, value in (beat.get("when") or {}).items()}
            unguarded = [c for c in hits if not any(key in c and c[key] != value for key, value in when.items())]
            deferred = beat.get("trailing") is True or any(value == "false" for value in when.values())
            if unguarded or not deferred:
                flagged.add((path.stem, beat["id"]))
    return flagged


def test_every_recovery_beat_rules_out_its_own_earned_outcome() -> None:
    assert _flagged_beats() == ALLOWED


def _has(state, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


REVIEW_OK = {"answers_command": "yes", "changes_match": "yes", "discovery_met": "yes", "conflicts": []}
SIGNAL_READY = (
    "friend_reached",
    "uprising_prepared",
    "military_override_codes_available",
    "signal_window_missed",
    "signal_last_call_given",
)


def _run_3a_turn(discovery: str | None, command: str):
    state, _engine = scene_engine(PACKAGE, "3A", true_facts=SIGNAL_READY, turn_index=13)
    state.fired_event_ids.update(
        event.id for event in PACKAGE.pacing.events if event.scene_id == "3A" and event.id != "signal_recovery_3a"
    )
    answer = reply("Kristin answers.", attempt={"about": [], "relocates": []}, discovery=discovery)
    model = FakeModel(
        [{"kind": "draft", "piece": 1, "reply": answer}, {"kind": "review", "piece": 1, "reply": REVIEW_OK}] * 2
    )
    return state, run_draft_line(state, command, model, earlier=[], line_index=1)


def test_the_player_who_gives_the_signal_on_the_recovery_turn_is_not_punished() -> None:
    state, result = _run_3a_turn("o3", "Give the signal on the radio.")
    assert _has(state, "signal_given_by_player")
    assert not _has(state, "blocks_sealed_late")
    assert "keys the signal herself" not in result.published
    assert "never opened" not in result.published


def test_the_player_who_does_nothing_still_gets_the_recovery() -> None:
    state, result = _run_3a_turn(None, "Wait.")
    published = [result.published]
    for line_index in range(2, 6):
        answer = reply("Kristin inspects the sealed checkpoint.", attempt={"about": [], "relocates": []})
        model = FakeModel(
            [{"kind": "draft", "piece": 1, "reply": answer}, {"kind": "review", "piece": 1, "reply": REVIEW_OK}] * 2
        )
        result = run_draft_line(state, "Inspect the sealed checkpoint.", model, earlier=[], line_index=line_index)
        published.append(result.published)
    assert _has(state, "blocks_sealed_late")
    assert "never opened" in " ".join(published)


def test_the_signal_find_accepts_telling_the_friend_to_act() -> None:
    variants = next(r for r in load_document(SCENES / "3A.yaml")["reveals"] if r["id"] == "sl_3a_c")["variants"]
    earn_when = variants["r1"]["earn_when"].casefold()
    assert "gives the signal on the radio" in earn_when
    assert "tells $friend to start it" in earn_when


def test_the_evacuation_recovery_waits_for_a_player_who_is_earning_the_evacuation() -> None:
    beats = {beat["id"]: beat for beat in load_document(SCENES / "3C.yaml")["beats"]}
    assert beats["evacuation_recovery_3c"]["when"]["evacuation_complete"] is False


def test_the_deadline_line_is_not_repeated_after_the_deadline_find() -> None:
    beats = {beat["id"]: beat for beat in load_document(SCENES / "3A.yaml")["beats"]}
    assert "override_deadline_3a" not in beats
    assert beats["lockdown_called_3a"]["when"]["detention_lockdown_spreading"] is False
