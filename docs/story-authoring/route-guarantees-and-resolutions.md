# Route guarantees and resolutions

Part of [story authoring](../story-authoring.md).

A scene's `bridge` list holds the canonical route events. Each has an `id`, a
`kind` of `bridge` or `resolution`, `when` (or `when_any` with `at_least`)
conditions, `commits` facts, `realized_by` reveal ids and optional
`fallback_text`.

- A bridge event commits as soon as its activation holds.
- A resolution event commits only after every reveal in `realized_by` has been
  shown. A reveal named by a bridge or resolution event is required, so it
  stays available past its optional expiry. The loader rejects an unknown
  reveal id.
- Every resolution event needs a short, player-facing `fallback_text`. When
  the scene reaches its `handoff` deadline on an accepted turn, the runtime
  commits each remaining activation-ready resolution event in declaration
  order, shows its `fallback_text`, and marks its reveals shown. These
  segments are returned with that turn.
- Each fact in a resolution's activation must be guaranteed at scene entry or
  by an earlier resolution event in the same scene. Entry guarantees come from
  the incoming scene's bridge event. The loader rejects a chain with no such
  guarantee and names the scene, event and missing fact.
- A required reveal must not depend on a true fact that is unavailable at scene
  entry and cannot be made true in that scene. The loader checks incoming
  bridge guarantees, scene reveal and beat effects, fact deliveries and costs,
  scene knowledge and the entry fact. Add a delivery or another scene-local
  producer when a required reveal needs an earlier fact.

Run `story_cli impact <address>` to see what sets and reads a fact before
changing it.
