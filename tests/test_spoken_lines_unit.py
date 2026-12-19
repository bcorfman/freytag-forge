from __future__ import annotations

from storygame.runtime.knowledge import SPOKEN_OVERLAP_THRESHOLD, spoken_overlap

ECHO_3A = (
    "Claire starts moving towards the checkpoint, with the detention captives following her. Daniel is by her side. "
    "As they approach the checkpoint, Claire sees the checkpoint reader beside the door at the top of the block. "
    'She says, "We need to get through this checkpoint to move forward." The imprisoned senior official, among the '
    'captives, says, "Dr. Castillo\'s been organizing everyone with secret announcements over the stolen radios."'
)
ECHO_3C = (
    "Claire heads to the maintenance network to restore power to the drainage pumps. She finds the drainage pump "
    "controls and begins to work on them, trying to get the pumps back online. As she works, Josephine says, "
    '"Claire sends video of the captives, JANUS records, planning sessions, and detention locations to independent '
    'networks." Water seeps under the outer doors. Claire left without a copy of the development record bearing '
    "Daniel's name."
)
QUIET_3A = (
    "Claire walks over to the gate-status panel on the detention level. She examines the panel to see the current "
    "status of the gates. The panel displays the security lockdown status, showing which gates are currently sealed "
    "and which ones are still accessible."
)
QUIET_2B = (
    "Claire navigates to the build record on the archive terminal, scrolling down to find the access section. She "
    "clicks on the access section, and the terminal displays the information. Daniel watches over her shoulder, "
    "waiting for her to find what they're looking for. In the build record, the access section lists what the badge "
    "readers check. There are three checks, the same three Daniel said he knew at the gate."
)


def test_verbatim_line_has_full_overlap_and_empty_narration_has_none() -> None:
    line = "Dr. Castillo's radios are active."

    assert spoken_overlap(line, line) == 1.0
    assert spoken_overlap(line, "") == 0.0


def test_spoken_overlap_threshold_is_exactly_eighty_percent() -> None:
    assert SPOKEN_OVERLAP_THRESHOLD == 0.8


def test_recorded_echoes_clear_the_threshold_but_quiet_text_does_not() -> None:
    josephine_3a = "I've been organizing everyone with secret announcements over our stolen radios."
    daniel_3a = "Dr. Castillo's been organizing everyone with secret announcements over the stolen radios."
    claire_3c = (
        "Claire sends video of the captives, JANUS records, planning sessions, and detention locations to independent "
        "networks."
    )
    own_file = "Claire pulls and reads her own file in the archive."

    assert spoken_overlap(josephine_3a, ECHO_3A) >= 0.8
    assert spoken_overlap(daniel_3a, ECHO_3A) >= 0.8
    assert spoken_overlap(claire_3c, ECHO_3C) >= 0.8
    assert spoken_overlap(josephine_3a, QUIET_3A) < 0.2
    assert spoken_overlap(daniel_3a, QUIET_3A) < 0.2
    assert spoken_overlap(own_file, QUIET_2B) < 0.8


def test_overlap_tokenization_ignores_case_and_punctuation_and_keeps_apostrophes() -> None:
    line = "Castillo's radios—can't fail, 3A!"

    assert spoken_overlap(line, "castillo's radios can't fail in 3A.") == 1.0
