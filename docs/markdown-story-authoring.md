# Markdown story authoring

A story package is an immutable source directory containing `plot.md`,
`world.yaml`, `pacing.yaml`, `storylets.md`, `storylet-routes.yaml`, and
`knowledge.yaml`. The loader rejects unknown
references, malformed Markdown/YAML, invalid timing, ambiguous transitions,
and cyclic scene dependencies before a package can reach runtime.

`plot.md` retains the human-readable narrative canon. Every playable `## Scene 1A` heading
is immediately followed by YAML frontmatter with its stable scene ID, location,
Freytag phase, objective, participant/item IDs, entry text, and transition IDs.
Its metadata is descriptive; prose is scene-local model guidance, never runtime
truth.

The optional `item_placements` mapping gives the narrator a positive placement
sentence for authored items whose location matters in a scene. Author it per
scene as needed; it is not required to cover every item.

```yaml
item_ids: [memory_card, josephine_phone]
item_placements:
  josephine_phone: on the kitchen floor
```

`world.yaml` declares stable IDs for locations, NPCs, items, facts, protected
knowledge, and explicit fallbacks. `knowledge.yaml` is currently schema `2.0`:
it supplies typed fact purposes, one safe frame per scene, and audience-scoped
claims with aliases, prerequisites, exact effects, and one typed source
(storylet realization, canonical route event, or scene entry). Its fact catalog
must match `world.yaml`; each claim's effects must be authorized by its named
source. Schema-2 saves use persistence version 2 and intentionally reject
older snapshots rather than silently reinterpreting prose-era state.

A selectable knowledge claim may also declare `earn_when`: one short,
player-safe sentence fragment describing the in-world action that earns the
claim. It is shown only with an already eligible candidate. It guides the
narrator's proposal; it never commits a fact or replaces selection, grounding,
must-convey, effect, or narration-safety validation.

`action_evidence` is separate, typed authoring data for a shadow-only matcher.
Each inner list contains equivalent accepted phrases; every list must match a
player action before a candidate is reported. It is never sent to the narrator
and currently has no effect on candidates, narration, selections, or facts.
`pacing.yaml` supplies one ordered window
per scene plus typed fact predicates and a distinct priority for each outgoing
transition. `storylets.md` keeps the labelled companion format: each `SL-*`
entry links to `plot.md`, names its allowed scene, retains all required dramatic
sections, and declares `Pacing window` (`earliest`, `target`, `latest`) plus a
`Pacing impact` of `none`, `brief_delay`, `pressure_increase`, or
`advance_readiness`.

`storylet-routes.yaml` is the executable companion to `storylets.md`. It
declares scene-local activation predicates, exact fact operations for each
realization, protected boundaries, canonical bridge events, and canonical
resolution events. The runtime accepts a durable canonical fact from an LLM
only through an eligible storylet realization with those exact operations.
Pacing events remain authored in `pacing.yaml`; their job is observable pressure,
not unearned knowledge or arbitrary scene transitions.

Load a package with `storygame.story_package.load_story_package(path)`. It is a
validated immutable authoring input; it does not interpret player text or add a
story-specific runtime branch.
