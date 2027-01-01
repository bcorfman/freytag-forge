# Pacing and incidents

Part of [story authoring](../story-authoring.md).

Each scene's `turns` gives `min`, `nudge` and `handoff`: the earliest turn the
scene may end, the turn when cues and nudges begin, and the deadline turn when
the runtime hands off. Handoff only fires on an accepted turn.

## Beats

A scene's `beats` are ordered pacing events. Each has an `id`, `at_turn`, `sets`
(facts it asserts), optional `when` conditions and `unless` fact IDs, optional `exit` (a transition
id) and `where` (a place the player must be in), optional `delivers` (claim ids
its facts make deliverable, checked against the facts the beat sets), and
`say`: either one passage or an ordered list of realizations.

An event with `unless: [fact_id, ...]` is not due while any listed fact is
true. The fact IDs must be declared story facts. Unlike a false `when`
predicate, `unless` does not defer an event from the pre-narration pass; it
removes the event from the due set entirely.

- The first realization whose `when` matches the current facts wins. The last
  must have no `when`; it is the default.
- A realization text is pressure that is true and visible now. It must never
  carry unearned knowledge or name a hidden location. A bridge may narrate only
  pressure facts that its activation requires.
- `verbatim: true` emits the authored text directly instead of letting the
  narrator reproduce it.
- `trailing: true` lands the effects after the player's action: the narrator
  sees the world as it was before the event, then the effects apply and the
  verbatim text is appended. Use it for an arrival or departure the player's
  own command should still be able to address. Default false.
- `waits_for_quiet_turn: true` (where beats only) holds the beat on a turn that
  delivered a find; it fires on the next turn that did not, if its conditions
  still hold.
- A `say` passage may include `told_by`, a list of declared fact IDs. Its effects
  still apply, but its text is omitted when any listed fact is already true. Use
  this for timed reminders whose information may have arrived through another
  route; every ID in `told_by` must be a declared story fact.

`pressure_moments` maps a present NPC's id, or `clock`, to a list of short
story-text lines. Each line shows at most once after a quiet pressure turn;
when a character's list is exhausted the `clock` list is used. Lines may use
`$name` variables and must be non-empty. The protagonist has no list.

## Incidents

A scene's `incidents` list declares decision windows. Each incident has an `id`,
a `reveal` it observes, two or more `outcomes`, a `recovery` storylet, a
`missed_window` event, `observed_by`, an optional `successor` transition and an
optional `completes_scene` flag. Each outcome names its own realization, at
least one advantage fact and optional cost facts.

The loader requires exclusive realizations, known facts, scene-local events
and transitions, asserted outcome facts and disjoint advantages. An outcome
cannot list the same fact as both advantage and cost. The missed-window event
cannot grant an outcome fact or force the successor. The engine uses the first
outcome whose advantages are all true (`storygame/runtime/incidents.py`).

Use `scripts/branch_report.py <incident>` to see each branch, its way out and
how its state is handed to the next scene.
