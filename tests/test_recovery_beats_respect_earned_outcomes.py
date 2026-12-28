"""A backup (recovery) line never fires on the turn the player earns the same outco\
me, in any scene.\n\nRun 3 of the whole game: on 3A turn 13 the player gave the \
signal and the recovery beat also fired, so the text said\nboth "$player.first g\
ives the signal" and "$friend.first keys the signal herself", and the two-sealed\
-blocks cost hit a player who\nhad done the right thing. The audit below lists e\
very timed beat that sets a fact an earnable find also commits and\nchecks that \
each one either rules the find out in its `when` or waits for after the reply.\n\
"""

from __future__ import annotations

from pathlib import Path

from storygame.story_package.loader import load_story_package
from storygame.story_source.yamlio import load_document
from tests.test_3a_the_word import _has, _say, _start

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
SCENES = Path("data/stories/continuity-initiative/source/scenes")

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
    # $antagonist.first's call is the escalation, not a recovery: its say variants hand over the site list only while
    # `detention_locations_secured` is false, so an earned bargain is never narrated a second time.
    ("3B", "antagonist_speaks_3b"),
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


def test_the_player_who_gives_the_word_on_the_recovery_turn_is_not_punished() -> None:
    state = _start("friend_reached")
    _say(state, "Ask the official for the gate authorization.")
    while state.turn_index < 5:
        _say(state, "Wait.")
    assert not _has(state, "detention_uprising_started")
    text = _say(state, "Give my word to the captives.")
    assert _has(state, "signal_given_by_player")
    assert "keys the radio herself" not in text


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
    assert beats["lockdown_unwon_3a"]["when"]["detention_lockdown_spreading"] is False
