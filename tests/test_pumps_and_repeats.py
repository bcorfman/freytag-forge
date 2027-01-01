"""The pumps answer only from where they can be worked, and the removed repeats stay removed."""

from tests.scene_harness import scene_engine
from tests.story_words import sw
from tests.test_branches_said_once_accept import PACKAGE, _published


def test_the_pumps_cannot_be_worked_from_the_broadcast_chamber():
    state, _ = scene_engine(PACKAGE, "3C", true_facts=("broadcast_started",))

    text = _published(state, "Power the pumps and hold the barrier.", "k_sl_3c_j_r1")

    assert sw("$player.first can't work them from up here.") in text
    assert "all " + sw("$player.first") + " can do is watch" not in text


def test_no_passage_repeats_the_empty_box_in_the_broadcast_chamber():
    texts = [
        passage.text
        for event in PACKAGE.pacing.events
        if event.id in {"executive_reaches_case_3c", "executive_reaches_case_late_3c"}
        for passage in event.realizations
    ]

    assert texts
    assert not any("empty box" in text for text in texts)


def test_searching_the_ramp_after_the_van_has_its_own_words():
    claim = next(item for item in PACKAGE.knowledge.knowledge if item.id == "k_sl_1c_b_r2")

    assert any("one hood at a time" in variant.text for variant in claim.delivery_variants)
