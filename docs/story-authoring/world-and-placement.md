# World and placement

Part of [story authoring](../story-authoring.md).

## Catalog

`catalog.yaml` declares every stable thing once, keyed by id:

- `places`: `name`, `aliases`, `scoped_aliases`, optional `parent` place,
  optional `description` (shown when the protagonist is outside the scene's
  location; describe only what is visible from there), and `closes_when` with
  `closed_text` for a place the story shuts off after an entry fact.
- `connections`: `from`, `to`, `arrival` text and an optional `access_fact`
  that must be true before the way opens.
- `characters`: `name`, `aliases`, `narrator_bio` (lasting traits only) and an
  optional `kept_promise_line`. The protagonist is a character too.
- `groups`: crowds with the same `name` and alias fields as characters.
- `items`: described below.
- `kinds`: story sub-kinds, such as `{desk: {is: [furniture, supporter]}}`. A
  kind may set `fixed` and, when it descends from `container` or `supporter`,
  `enterable`. Furniture descendants are fixed unless the nearest kind or the
  item sets `fixed: false`.
- `names` and `terms`: `$` variables for prose (see [catalog terms](catalog-terms.md)).
- `protected_knowledge`, `protected_entities`, `disclosure_guards`: see
  [knowledge and disclosure](knowledge-and-disclosure.md).
- `unplaced_facts`: facts that belong to no scene.

`scoped_aliases` are plain words that name a thing only while it is placed and
in scene scope; they are not world aliases.

## Items

An item may set `name`, `aliases`, `scoped_aliases`, `noun`, `plural`,
`kind`, `fixed`, `description`, `hidden`, `openable`, `open`, `contents`,
`view`, `owner`, `enterable`, `unavailable`, `fallback_ids`, `axes` and
`facets`. A hidden item may have a declared place because it never reaches the
narrator, but it must not carry placement `text`.

Seats and things used from a seat:

- `seat_for` names the furniture the seat serves; `enter_pole` is the axis
  pole selected when a character enters it; `positions` lists its positions.
- `use_seated: true` makes the engine seat the protagonist before the item is
  used; `use_held: true` requires holding it.
- Short past-tense statements the engine tells the narrator as `Just before
  this`: `right_text` (make the `enter_pole` state ready), `enter_text`,
  `leave_text`, `take_text` (before using a seated-use thing not already in
  hand, unless it rests on the supporter the chosen seat serves) and
  `notice_text`. A container's `contents_take_text` replaces the plain taking
  sentence for contents with no `take_text` of their own.
- `enterable: false` overrides an enterable kind.
- An `axes` entry is a binary state with two opposite poles, such as
  `closed: [shut]` and `open: []`. The poles and all aliases in one axis must
  not overlap, ignoring case.
- Set `contents_complete: true` only when the world model lists everything
  that can be in or on that exact place. A look or search then tells the
  narrator nothing is left, so it does not invent an object. Leave it off
  wherever the story may add things.

## Placements

A scene's `items` and `participants` lists name what is in play. Its
`placements` mapping gives each thing a starting place by id:

```yaml
placements:
  friend_phone: {parent: kitchen, text: on the kitchen floor}
  key_evidence: {parent: friend_drawer, under: true}
  friend_drawer: {parent: friend_workstation, part_of: true}
  prisoners: {parent: yard}
  josephine: {parent: prisoners}
```

An item placement is a string or a mapping with `parent` (a place, item or
supporter), optional `text`, and optionally one of `under` or `part_of` (they
exclude each other; `part_of` marks a component of its parent), plus
`while_fact_true` or `while_fact_false` to scope it. Without `text` the bench
uses the parent's name. When an item authored under a place is no longer
there, the engine tells the narrator nothing more is under it.

A character placement has a required `parent` and optional non-empty `text`.
The parent is a known place or an enterable container or supporter, or a
declared group. Placing the protagonist replaces where the protagonist starts;
the scene's `location` does not change. Group keys need not be participants.

`companions` lists NPC participants who start with the protagonist. A
companion cannot be the protagonist, each scene resets the companions from its
own declaration, and a companion without a placement starts where the
protagonist starts. A companion follows only while in the same place as the
protagonist: a narrated split leaves the companion behind, and a narrated
rejoin makes it follow again.

`setting` is a list of true, visible-state sentences. Each is rendered
verbatim as its own narrator rule after the placement rules. Keep them short.

## Fact effects

A fact declared in a scene's `facts` (or in `unplaced_facts`) has a `purpose`
and may have `on_assert` effects that run when it becomes true: `move`,
`reveal`, `accompany` and `set_axis`. A `move` effect's optional `text`
becomes the narrator's place text until the thing or its holder moves again.
A fact may also carry a `delivery`; see
[knowledge and disclosure](knowledge-and-disclosure.md#cues-and-fact-delivery).

## Scene wants

`wants` maps a present NPC's id to one short, single-line want that is sent to
the narrator. It must hold no secret and must not name anyone but the
protagonist. Only package NPCs in the scene may have one.

## Writing rules

Write new narrator-facing sentences at a 12th-grade reading level; existing
8th-grade text stays as written. Placement and description text must state
only what is true in the world model.
