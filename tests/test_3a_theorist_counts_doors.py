"""$theorist.first speaks in 3A while the blocks are sealed.\n\nFull-run review: 3A\
 turns 3 to 9 had no $theorist.first lines at all. The lockdown beat now has him\
 counting the doors with\n$friend.first, in his paranoid pattern-spotting voice.\
\n\
"""

from __future__ import annotations

from pathlib import Path

SOURCE = Path("data/stories/continuity-initiative/source/scenes/3A.yaml").read_text()


def test_the_lockdown_beat_has_a_theorist_line() -> None:
    assert '$theorist is counting too. "In order," he says under his breath.' in SOURCE
    assert "Nobody does anything in order unless somebody wrote it down first." in SOURCE
