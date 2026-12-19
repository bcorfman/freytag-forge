from __future__ import annotations

from storygame.runtime.knowledge import SPOKEN_OVERLAP_THRESHOLD, spoken_overlap

ECHO_3A = (
    "Kristin starts moving towards the checkpoint, with the detention captives following her. Brandon is by her side. "
    "As they approach the checkpoint, Kristin sees the checkpoint reader beside the door at the top of the block. "
    'She says, "We need to get through this checkpoint to move forward." The imprisoned senior official, among the '
    'captives, says, "Dr. McGehee\'s been organizing everyone with secret announcements over the stolen radios."'
)
ECHO_3C = (
    "Kristin heads to the maintenance network to restore power to the drainage pumps. She finds the drainage pump "
    "controls and begins to work on them, trying to get the pumps back online. As she works, Michelle says, "
    '"Kristin sends video of the captives, JANUS records, planning sessions, and detention locations to independent '
    'networks." Water seeps under the outer doors. Kristin left without a copy of the development record bearing '
    "Brandon's name."
)
QUIET_3A = (
    "Kristin walks over to the gate-status panel on the detention level. She examines the panel to see the current "
    "status of the gates. The panel displays the security lockdown status, showing which gates are currently sealed "
    "and which ones are still accessible."
)
QUIET_2B = (
    "Kristin navigates to the build record on the archive terminal, scrolling down to find the access section. She "
    "clicks on the access section, and the terminal displays the information. Brandon watches over her shoulder, "
    "waiting for her to find what they're looking for. In the build record, the access section lists what the badge "
    "readers check. There are three checks, the same three Brandon said he knew at the gate."
)


def test_verbatim_line_has_full_overlap_and_empty_narration_has_none() -> None:
    line = "Dr. McGehee's radios are active."

    assert spoken_overlap(line, line) == 1.0
    assert spoken_overlap(line, "") == 0.0


def test_spoken_overlap_threshold_is_exactly_eighty_percent() -> None:
    assert SPOKEN_OVERLAP_THRESHOLD == 0.8


def test_recorded_echoes_clear_the_threshold_but_quiet_text_does_not() -> None:
    michelle_3a = "I've been organizing everyone with secret announcements over our stolen radios."
    brandon_3a = "Dr. McGehee's been organizing everyone with secret announcements over the stolen radios."
    kristin_3c = (
        "Kristin sends video of the captives, JANUS records, planning sessions, and detention locations to independent "
        "networks."
    )
    own_file = "Kristin pulls and reads her own file in the archive."

    assert spoken_overlap(michelle_3a, ECHO_3A) >= 0.8
    assert spoken_overlap(brandon_3a, ECHO_3A) >= 0.8
    assert spoken_overlap(kristin_3c, ECHO_3C) >= 0.8
    assert spoken_overlap(michelle_3a, QUIET_3A) < 0.2
    assert spoken_overlap(brandon_3a, QUIET_3A) < 0.2
    assert spoken_overlap(own_file, QUIET_2B) < 0.8


def test_overlap_tokenization_ignores_case_and_punctuation_and_keeps_apostrophes() -> None:
    line = "McGehee's radios—can't fail, 3A!"

    assert spoken_overlap(line, "mcgehee's radios can't fail in 3A.") == 1.0
