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
sentence for authored items whose location matters in a scene. String values and
the old `{placement: ...}` form still load. The new form also changes the world:
`{parent: item_or_location_id, text: ..., under: true, part_of: true}`. `under`
and `part_of` are mutually exclusive; use `part_of` when an item is a component
of its parent. `text` is optional; without it, the bench uses the parent's name.
When an item authored under a place is no longer there, the engine tells the
narrator nothing more is under it. No extra declaration is needed.
A hidden item may have a declared place because it never
reaches the narrator, but it must not carry `text`.

The optional `character_placements` mapping places a participant at scene
start. Each value has a required `parent` ID and optional non-empty `text`.
The parent must be a known area or an enterable container or supporter. The
protagonist may be listed; this replaces where the protagonist starts. The
scene's `location_id` does not change.

The optional `groups` list in `world.yaml` declares crowds with the same `id`,
`name`, and `aliases` fields as NPCs. A group or item may also declare
`scoped_aliases`, plain words that name it only while it is placed and in
scene scope; they are not world aliases. A `character_placements` key may name
a declared group; group keys need not be participants. A character placement
may use that group ID as its `parent`.

```yaml
groups:
  - {id: prisoners, name: Prisoners, aliases: [prisoners]}
character_placements:
  prisoners: {parent: yard}
josephine: {parent: prisoners}
```

### Disclosure policy

An entity without `disclosure` uses the legacy policy. `public` makes its name and
aliases ordinary words. A secret should use a `disclosure_guards` entry with its
terms and an unlock fact or knowledge ID. Choose the policy deliberately for each
new declaration.

The optional `companions` list names NPC participants who start with the
protagonist. A companion cannot be the protagonist. Each scene resets the
companions from its own declaration. A companion without its own character
placement starts where the protagonist starts.

```yaml
participant_ids: [ada, tom]
companions: [tom]
character_placements:
  tom: {parent: shore, text: mending nets on the shore}
```

The loader checks all IDs and placements. A companion follows only while it is
in the same place as the protagonist. A narrated split leaves the companion
behind. A narrated rejoin makes the companion follow again.

Locations may declare a `parent` location ID. `world.yaml` may declare story
sub-kinds with `kinds: [{id: desk, is: [furniture, supporter]}]`. A kind may
set `fixed: true` or `fixed: false` to control whether its entities can move.
It may also set `enterable: true` when it descends from `container` or `supporter`. Items
may set `kind`, `openable`, `hidden`, `contents`, `owner`, and `enterable`.
An item may also set `enter_pole` to an axis pole that is selected when a
character enters it, `seat_for` to the furniture it seats, and `axes` for a
two-pole state axis. For example:

```yaml
kinds:
- {id: seat, is: [supporter], enterable: true}
items:
- id: workstation_chair
  name: workstation chair
  kind: seat
  axes: [{overturned: [], upright: [standing]}]
  enter_pole: upright
  seat_for: josephine_workstation
```

An item with `use_seated: true` needs the engine to seat the protagonist before
it is used. A seat may provide `right_text` for making its `enter_pole` state
ready, `enter_text` for entering it, and `leave_text` for leaving it. An item
may provide `take_text`; the engine says it just before the player uses a
seated-use thing that is not already in the protagonist's hands, unless the thing
rests on the supporter that the chosen seat serves. These
must be short past-tense statements of what happened. The engine shows these
lines to the narrator as `Just before this` when the player command uses a
visible nearby seated-use item or leaves a seat.

`enterable: false` on an item overrides an enterable kind. The two poles and
all aliases in one axis must not overlap, ignoring case. Furniture descendants
are fixed unless the nearest kind or the item explicitly sets `fixed: false`.

Set `contents_complete: true` when the world model lists everything that can be in or on this place.
If a player looks at or searches it while it is empty, the engine tells the narrator that nothing is left, so the narrator does not invent an object.
Leave it off (the default) for any place where the story may add things; it applies to the exact place, not to what is inside it.

World facts may already declare `on_assert` effects. These effects run when the
fact becomes true. Supported effects include `move`, `reveal`, `accompany`, and
`set_axis`. A `move` effect may include optional `text`, which becomes the
narrator's place text after the move. It lasts until the thing or its holder
moves again.

The optional `setting_facts` list contains true, visible-state sentences. Each
sentence is rendered verbatim as its own narrator rule after the placement
rules. Use short sentences. Write new ones at a 12th-grade reading level;
existing 8th-grade sentences stay as they are.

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

`action_evidence` is separate, typed authoring data for an exact action matcher.
Each inner list contains conservative equivalent phrases; every non-empty list
must match the player's action. Pair it with `delivery_text` only when the
candidate is ready for authored handoff. The delivery must state every
`must_convey` group and must not contain package IDs or bookkeeping labels. It
is never sent to the narrator or exposed in the narrator's serialized context.

```yaml
  action_evidence:
  - [recover, retrieve]
  - [damaged recording, interrupted message]
  - [listen, play]
  delivery_text: >-
    Josephine's memory card contains a damaged recording. It warns against
    emergency broadcasts.
```

Keep aliases narrow and author-reviewed. A candidate without `delivery_text`
keeps the legacy narrator-proposal path.

An optional `reach_entity_ids` list makes a reveal require the protagonist to
be together with each named world item, character, or group. Use it when the
reveal is about something the protagonist must be physically near; omit it
when the reveal has no reach restriction. The loader validates every ID, and
the runtime checks reach after prerequisites and before source activation.

Locations may also declare an optional `description` used when the protagonist
is outside the scene's location; it must be a non-blank string and should
describe only what is visible from that place.

An optional `leak_terms` list names vocabulary that narration must guard before
the knowledge is earned. Every multi-word phrase in the list is blocked;
single-word entries are not enforced. If the field is absent, the old behavior
remains: aliases and multi-word `must_convey` phrases are guarded. An empty list
means the item has no guarded vocabulary.

A knowledge statement may set `voiceable: false` when it records what the player character did, so a present non-player character does not repeat it as speech.
The default is true.

Each `FactDelivery` may also have an optional `cue_text`. A cue is one or two
short sentences about a concrete thing the player can already see or has
already been told in that scene. It points toward the missing fact without
stating that fact. Write new cues at a 12th-grade reading level; existing
8th-grade cues stay as they are. The runtime shows at
most one cue after the scene's nudge turn, and records each cue once per scene
visit. If the cue goes unanswered, the runtime may show one stronger pointer
later in the same visit, from the optional `escalation_text` (the `cue_text`
is reused when there is none). Write it at a 12th-grade reading level. A fact
asserted by a pacing event needs no `cue_text`; its Deadline delivery remains
the path that makes the fact true.

```yaml
  cue_text: The marked gate stands beside the service path. Fresh tire tracks cross the mud.
```

`pacing.yaml` supplies one ordered window
per scene plus typed fact predicates and a distinct priority for each outgoing
transition. `storylets.md` keeps the labelled companion format: each `SL-*`
entry links to `plot.md`, names its allowed scene, retains all required dramatic
sections, and declares `Pacing window` (`earliest`, `target`, `latest`).

A pacing event may have `realizations`, an ordered list of short, observable
pressure texts. The first entry whose `when` predicates match the current facts
wins. The last entry must have no `when`; it is the default. A realization text
creates pressure that is true and visible now. It must never carry unearned
knowledge or name a hidden location. A bridge may narrate only pressure facts
that its activation requires. Set `verbatim: true` when the authored text must
be emitted directly to the player rather than reproduced by the narrator.

### Optional incidents

An optional `incidents.yaml` file declares scene-local decision windows.
Each incident has an `id`, `scene_id`, two or more `outcomes`, a missed-window event, and a successor transition.
Each outcome names an `id`, one storylet realization, at least one advantage fact, and optional cost facts.
Observation knowledge IDs may name free knowledge available in that scene.
The loader requires exclusive realizations, known facts, scene-local events and transitions, and asserted outcome facts.
Advantages must be disjoint, and an outcome cannot list the same fact as both an advantage and a cost.
The missed-window event cannot grant an outcome fact or force the successor transition.
Fact delivery costs in the incident scene cannot duplicate outcome costs.
Phase 1 step 2 adds declarations and validation only; the engine does not act on incidents yet.

`storylet-routes.yaml` is the executable companion to `storylets.md`. It
declares scene-local activation predicates, exact fact operations for each
realization, protected boundaries, canonical bridge events, and canonical
resolution events. The runtime accepts a durable canonical fact from an LLM
only through an eligible storylet realization with those exact operations.
Pacing events remain authored in `pacing.yaml`; their job is observable pressure,
not unearned knowledge or arbitrary scene transitions.

Each realization may declare `source_beats`, the `plot.md` beat anchors whose
knowledge it reveals. It is required for every realization of a storylet with
more than one source beat; a single-beat storylet may omit it. If omitted, the
runtime uses the storylet's source beat links.

```yaml
  - id: SL-1C-C-R1
    dramatic_intent: Read the logistics categories.
    source_beats: [scene-1c3--the-nationwide-network]
    operations:
    - {op: assert, fact_id: national_detention_network_known, value: true}
```

Required storylet reveals must not depend on a true fact that is unavailable at scene entry and cannot be made true in that scene.
The loader checks incoming bridge guarantees, scene storylet and pacing effects, `FactDelivery` entries and costs, scene knowledge, and the scene entry fact.
Add a delivery or another scene-local producer when a required reveal needs an earlier fact.

Canonical route events may list `realization_storylets`, a tuple of storylet IDs
that must have been shown before the event can commit. This gating applies to
resolution events; bridge events still commit as soon as their activation holds.
The loader rejects an unknown storylet ID. A storylet named by a bridge or
resolution event is required, so it stays available past its optional expiry.

Every resolution event must also have a short, player-facing `fallback_text`.
Keep `fallback_realization` as an author note; it is not player prose. When a
resolution scene reaches its `handoff_after_turns` Deadline on an accepted turn,
the runtime commits each remaining activation-ready resolution event in
declaration order, shows its `fallback_text`, and marks its realization
storylets as shown. These fallback segments are returned with that turn.

Each fact in a resolution activation must be guaranteed at scene entry or by an
earlier resolution event in the same scene. Entry guarantees come from the
incoming scene's bridge event: use its `all_facts_true` facts or facts asserted
by its operations. The loader rejects a resolution chain that has no such
guarantee, naming the scene, event, and missing fact.

Load a package with `storygame.story_package.load_story_package(path)`. It is a
validated immutable authoring input; it does not interpret player text or add a
story-specific runtime branch.

The protagonist starts in the scene's location unless the scene gives the
protagonist a character placement. Things the protagonist carries therefore
move with the protagonist when the scene changes.
