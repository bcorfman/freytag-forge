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
