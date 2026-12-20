# Sit at the workstation (2026-12-19)

Problem: "Sit down at the workstation." was narrated as sitting, but the world never recorded Kristin as seated, so "Examine the drawer." was narrated as walking over again.

Done (uncommitted, in the working tree):
- Engine seats her before the narrator (`World.seat_to_sit_at`, `sit_at_thing`, Jev question `sits_at_thing`), from any area she can walk to in the scene.
- A narrator reply that only restates the seat's place no longer lifts her out (`World.restates_seated_place`).
- Observation list drops things the leak guard protects (`entity_is_protected`), so the sit turn no longer requires "drawer markings" while the guard rejects it.

Evidence (logged billed replay, 4 replicates, 2026-12-19): 0 rejected turns (was 4 of 4), 4 of 4 seated, no "walks over" on the examine turn, sit prompt has no "drawer markings".

Cue and examine text (owner decisions 2026-12-19, after an Opus fun review): who carved the initials stays a question; the cue only points at the drawer and hints the mark is seen from the chair; the examine text carries the discovery (KMS, "did not make them", the college notes).
Live check (4 replicates): 0 rejections, 4 of 4 seated, the sit-turn cue no longer names the letters, no early letters from the narrator, 2 of 4 examine turns narrated from the chair ("leans forward in the wooden chair").
Cue reworded (owner, 2026-12-19) to "...the kind of mark you would only see from the chair." so it reads right whether or not she is already seated. Full suite: 5916 passed, 1 stale stub fixed (test_observation_resume).
Tried and dropped: hiding `drawer_markings` in story source; it broke scoped-statement tests.

## 2026-12-20 follow-up: officer slam, phone, card wording (owner requests; uncommitted)

- Phone: both first-read texts (`SL-1A-J` r1, r2) now open "She had missed the phone at first in the clutter on the floor."
- Officer slam (`officer_rams_drawer_1a`): could not reproduce a missing slam (5 of 5 replays of the owner's commands: the find at turn 6 recovered the card, which skips the slam on purpose). Real gap found: it fired only with Kristin in the kitchen. Now it also has an `elsewhere` sound line and sets `officer_rammed_drawer`; new beats `officer_witness_check_1a` (sets `drawer_ram_witnessed` when she is there) and `drawer_gap_found_on_return_1a` (first kitchen turn after an unseen slam: Reyes says he went through the desk; plain variant once the patrol has left). Five tests in `tests/test_1a_drawer_ram_return.py`.
- Card find wording (owner): `lines.drawer_search_1a` is now "looks under the drawer, reaches under the drawer, or feels in the drawer gap or the space beneath it" (`o6` examine wording unchanged). Finding the card needs no gap, so the "notes under desk drawers" hint stays where it is.
- Dropped: a per-fact switch to turn off the deadline fallback. No evidence the fallback ever fired (new turn: card never in THINGS through turn 20, engine never handed it over, narrator moves of the hidden card are refused). Waiting on the owner's staging transcript.
