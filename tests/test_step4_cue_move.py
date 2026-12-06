from storygame.runtime.step4_cue_move import move_cue_lines


def _user(command: str = "Look around.") -> str:
    return f"SCENE:\n- Place: archive.\n\nPLAYER:\n- Kristin. Place: archive.\n- {command}"


def test_moves_person_pressure_and_drops_wants() -> None:
    system = (
        "before\nMake one person or the clock act now.\nThis time use Brandon.\nWhat Brandon wants: To help.\nafter"
    )
    new_system, new_user = move_cue_lines(system, _user())
    assert new_system == "before\nafter"
    assert "What Brandon wants" not in new_user
    assert new_user == (
        "SCENE:\n- Place: archive.\n\nTHIS TURN:\n"
        "- Make one person or the clock act now.\n"
        "- This time use Brandon.\n"
        "- Brandon acts on their own; Kristin does what the player said.\n\n"
        "PLAYER:\n- Kristin. Place: archive.\n- Look around."
    )


def test_moves_clock_pressure_with_optional_press() -> None:
    system = "Make one person or the clock act now.\nThis time use the clock.\nWhat presses now: The alarm sounds."
    _, new_user = move_cue_lines(system, _user())
    assert "- What presses now: The alarm sounds." in new_user
    assert "The clock moves on its own; Kristin does what the player said." in new_user


def test_moves_clock_pressure_without_press() -> None:
    system = "Make one person or the clock act now.\nThis time use the clock."
    new_system, new_user = move_cue_lines(system, _user())
    assert new_system == ""
    assert "What presses now" not in new_user
    assert "- This time use the clock." in new_user


def test_moves_closing_and_preserves_repair_section() -> None:
    system = "keep\nIf this action concerns the badges, settle it now: pay it off through what Kristin promised.\nkeep"
    user = "SCENE\n\nREPAIR:\n- Fix the JSON.\n\nPLAYER:\n- Kristin. Place: archive.\n- Inspect badges."
    new_system, new_user = move_cue_lines(system, user)
    assert new_system == "keep\nkeep"
    assert new_user.index("THIS TURN:") > new_user.index("REPAIR:")
    assert new_user.index("THIS TURN:") < new_user.index("PLAYER:")
    assert "- If this action concerns the badges, settle it now: pay it off through what Kristin promised." in new_user


def test_no_cue_is_unchanged_and_system_otherwise_stays_byte_identical() -> None:
    system = "line one\nline two\n"
    user = _user()
    assert move_cue_lines(system, user) == (system, user)
    system = "line one\nMake one person or the clock act now.\nline two\n"
    new_system, _ = move_cue_lines(system, user)
    assert new_system == "line one\nline two\n"


def test_move_is_idempotent() -> None:
    system = "Make one person or the clock act now.\nThis time use Brandon."
    moved = move_cue_lines(system, _user())
    assert move_cue_lines(*moved) == moved
