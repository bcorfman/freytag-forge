"""Move Step 4 pacing cues from the system prompt into the user prompt."""

_MAKE = "Make one person or the clock act now."
_CLOCK = "This time use the clock."


def _is_wants_line(line: str) -> bool:
    return line.startswith("What ") and " wants: " in line


def _is_closing_line(line: str) -> bool:
    return line.startswith("If this action concerns ") and ", settle it now:" in line


def move_cue_lines(system: str, user: str) -> tuple[str, str]:
    """Move recognized pacing instructions into a ``THIS TURN`` user block."""
    if "THIS TURN:" in user:
        return system, user

    lines = system.split("\n")
    has_make = _MAKE in lines
    removable: set[str] = {_MAKE}
    if has_make:
        removable.add(_CLOCK)
    cue_lines = [
        line
        for line in lines
        if _is_wants_line(line) or line.startswith("What presses now: ") or _is_closing_line(line)
    ]
    person_lines = [line for line in lines if has_make and line.startswith("This time use ") and line != _CLOCK]
    person_line = person_lines[0] if person_lines else None
    removable.update(person_lines)
    if has_make and _CLOCK in lines:
        removable.add(_CLOCK)
    removable.update(cue_lines)
    if not has_make:
        removable.discard(_MAKE)

    recognized = [
        line
        for line in lines
        if line == _MAKE
        or (has_make and (line == _CLOCK or line in person_lines))
        or _is_wants_line(line)
        or line.startswith("What presses now: ")
        or _is_closing_line(line)
    ]
    if not recognized:
        return system, user

    new_system = "\n".join(line for line in lines if line not in removable)
    player_start = user.rfind("\nPLAYER:")
    if player_start < 0:
        player_start = 0 if user.startswith("PLAYER:") else -1
    if player_start < 0:
        return system, user
    player_line_start = player_start if player_start == 0 else player_start + 1
    protagonist_start = player_line_start + len("PLAYER:\n- ")
    place_marker = user.find(". Place:", protagonist_start)
    if place_marker < 0:
        return system, user
    protagonist = user[protagonist_start:place_marker]

    bullets: list[str] = []
    if has_make and person_line is not None:
        name = person_line[len("This time use ") :].removesuffix(".")
        bullets.extend(
            [f"- {_MAKE}", f"- {person_line}", f"- {name} acts on their own; {protagonist} does what the player said."]
        )
    elif has_make and _CLOCK in lines:
        bullets.extend([f"- {_MAKE}", f"- {_CLOCK}"])
        presses = next((line for line in lines if line.startswith("What presses now: ")), None)
        if presses is not None:
            bullets.append(f"- {presses}")
        bullets.append(f"- The clock moves on its own; {protagonist} does what the player said.")
    else:
        bullets.extend(f"- {line}" for line in cue_lines if _is_closing_line(line))
    if not bullets:
        return new_system, user

    block = "THIS TURN:\n" + "\n".join(bullets) + "\n\n"
    insertion = player_line_start
    return new_system, user[:insertion] + block + user[insertion:]
