"""Brandon's comic voice: a little funny, a little over the top, and every riff set up before it pays off.

The jokes ride on existing beats and variants (no new turns). Callbacks are guarded on the fact that proves
their setup was seen, and the 3C farewell is preceded by the smoke that explains his cough.
"""

from __future__ import annotations

import json
from pathlib import Path

from storygame.fast_yaml import load

ROOT = Path("data/stories/continuity-initiative/source/scenes")


def _scene(scene: str) -> dict:
    return load((ROOT / f"{scene}.yaml").read_text())


def _variants(scene: str):
    for storylet in _scene(scene)["reveals"]:
        for key, variant in (storylet.get("variants") or {}).items():
            yield storylet["storylet_id"], key, variant


def _beat(scene: str, beat_id: str) -> dict:
    return next(b for b in _scene(scene)["beats"] if b["id"] == beat_id)


def _variant_with(scene: str, needle: str) -> dict:
    found = [v for _s, _k, v in _variants(scene) if needle in json.dumps(v)]
    assert len(found) == 1, (scene, needle, len(found))
    return found[0]


def test_1b_stranger_shrugs_that_the_voice_is_disciplined_not_a_tape() -> None:
    text = _variant_with("1B", "mouths the words a half-beat ahead")["text"]
    assert 'He shrugs. "Same breath, same place, every pass.' in text
    assert "I say he's that disciplined." in text
    assert "signs it" not in text


def test_1b_gate_has_the_oiled_door_line() -> None:
    text = _variant_with("1B", "latch freshly oiled")["text"]
    assert '"I oil it every week," he whispers. "Nobody else does. That\'s how you know a door is yours."' in text


def test_1c_water_pallets_have_the_four_letters_riff() -> None:
    text = _variant_with("1C", "lot number matches")["text"]
    assert "County water, on a dock nobody uses. I wrote letters about that water. Four letters." in text
    assert "They mailed me a pamphlet on managing stress." in text


def test_2a_gate_has_the_three_questions_plan_before_his_murmur() -> None:
    entry = _scene("2A")["entry"]
    plan = "If he asks a third question, you faint."
    assert plan in entry
    assert entry.index(plan) < entry.index("This is your field")


def test_2b_pressure_pool_has_the_pipe_line() -> None:
    pool = _scene("2B")["pressure_moments"]["theorist"]
    assert any("If that thing chirps at us, I'm a pipe. I've been a pipe before." in line for line in pool)
    assert len(pool) == 2


def test_2b_not_a_tape_only_for_players_who_saw_the_stranger_in_1b() -> None:
    says = _beat("2B", "audit_recovery_2b")["say"]
    guarded = [s for s in says if "Not a tape" in s["text"]]
    plain = [s for s in says if "Not a tape" not in s["text"]]
    assert len(guarded) == 2 and len(plain) == 2
    assert all((s.get("when") or {}).get("stranger_knows_script") is True for s in guarded)
    assert says.index(guarded[0]) < says.index(plain[0])
    assert all('"Let the woman walk."' in s["text"] for s in says)


def test_3a_reader_says_still_three_for_players_who_heard_the_gate_line() -> None:
    variant = _variant_with("3A", "It is the same ease he showed at the gate.")
    hit = [t for t in variant["text_when"] if "badge_craft_noted" in t["when"]]
    assert len(hit) == 1
    assert '"Still three," he murmurs. "They never add a fourth.' in hit[0]["text"]


def test_3b_login_offer_opens_with_the_key_under_the_mat() -> None:
    text = _beat("3B", "theorist_login_offer_3b")["say"][0]["text"]
    assert "\"I left a key under the mat years ago. I'm a little insulted nobody found it. I still have a login" in text


def test_the_relay_is_scorched_and_smoked_before_he_coughs() -> None:
    entry = _scene("3C")["entry"]
    assert "its housing is scorched black, and the air around it is bitter" in entry
    assert "smoke" not in entry  # a smoking prop invites a put-it-out chore
    assert json.dumps(_scene("3C")).count("hoarse and coughing on the fumes from the scorched housing") == 5
    relay = " ".join(s["text"] for s in _beat("3B", "theorist_goes_3b")["say"])
    assert "smoke" in relay


def test_3c_farewell_is_a_struggling_voice_shown_on_every_path_in_the_ending() -> None:
    scene = _scene("3C")
    farewell = scene["lines"]["theorist_farewell_3c"]
    assert "the calm voice of the emergency statement" in farewell
    assert "coughing on the fumes from the scorched relay housing" in farewell
    assert "That's not $antagonist.first... that's me." in farewell
    assert "Everyone does what that dumb voice says" in farewell
    assert "Go up... Find out what home means now... and tell me about it someday." in farewell
    assert farewell.count("...") >= 5
    assert "Kidding" not in farewell and "Mostly" not in farewell
    assert farewell.endswith("Then his voice falls silent.")
    assert scene["ending"]["text"].startswith("$lines.theorist_farewell_3c Dawn finds")
    assert json.dumps(scene).count("$lines.theorist_farewell_3c") == 1
