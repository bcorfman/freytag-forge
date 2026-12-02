# How the scorer reads world state

Status: **approved** (owner, 2026-11-28) and **built** (2026-11-29, `storygame/runtime/draft_state.py`). A term whose
saved state is missing stays `unscored`, and an unscored term never counts as passed. Terms in the
last table below are still unscored.

## Where state comes from

The scorer does not take the engine's word for state. The test runner saves the whole runtime state, in
the same form a save file holds (`RuntimeStateSqliteStore._payload`: every field except the package),
at these points:

| Snapshot | Taken |
|---|---|
| `line` | before the line is split |
| `piece:k` | before piece k counts its turn |
| `pending` | when a warning is raised, if one is |
| `after` | after the line, or after the player's choice at a warning |
| `reloaded` | after a case's `save_load` step |
| `earlier:<case>` | the `after` snapshot of the case that an `after:<case>` setup builds on |

The scorer builds a `World` from a snapshot's facts and the story package, and asks `World` queries. It
reads no engine record for a state term. Records say only what happened and why.

## Finding a thing by name

Examples name things. The scorer matches a name the way W1 does: every name form, hidden things
included, with no resolver and no model. If nothing matches, or two things match, the term fails with
its own reason. The scorer never guesses.

## Terms

| Term | Holds when |
|---|---|
| `holder`, `not_holder` | `holder()` in `after` is, or is not, that person |
| `parent(x, p, relation)` | `parent()` and `relation()` in `after` |
| `axis`, `hidden`, `status`, `not_status` | `axis_values()`, `is_hidden()`, `status()` in `after`; "before decision" reads `pending` |
| `created(x, kind, p)` | no match in `line`; one match in `after`, with that kind and parent |
| `not_created(x)`, `no_new_entity` | no match in `after` that was not in `line`, also when two things already share the name; the entity IDs are the same set |
| `request(k).custody_includes(x, p)` | piece k's draft request lists it, and `holder()` in `piece:k` agrees |
| `on_go_back: equals(piece_checkpoint, all fields and fun state)` | the fields match, and so do the counts, sent cues and closing threads derived from each saved turn log |
| `counted_failure` | the record says so, and the stall count derived from the log in `after` is one more than in `line` (zero if the line made progress) |
| `unmoved(x)` | the same parent and relation in `line` and `after` |
| `same_id(x)` | the ID found in `after` equals the one in `earlier:<case>` |
| `no_temporary_refs_stored` | no fact in `after` holds a `ref` from the case's replies in any field |
| `restored(line or piece)`, `nothing_changed`, `on_go_back: equals(piece_checkpoint)` | the whole snapshot equals that checkpoint, field by field |
| `after_save_load(...)` | `reloaded` equals `after` (or `pending`) |

Comparing whole snapshots also covers fun state, since it is stored as facts or derived from records.

## Still unscored after E3

| Terms | Wait for |
|---|---|
| `commitment`, `thread_open`, `no_thread`, `role`, `description`, `downgraded`, `knows_no_protected_secret`, `dependency_not_met_by` | the fact shapes from W5, W6, E6 and E11 |
| `review_saw_delivery`, `repair_message_omits` | the log of model requests (E5, E9) |
| `fallback`, the not-done line | the engine's fallback text (E9) |

## Rows this unblocks

B01, B03 and B16 can be built with E3, and so can B04, now that T01 expects Kristin not to move. B05, B08, B10, B13 and B15 were built on 2026-12-01 ([record](../new-game-plan/e14-finish.md)).
