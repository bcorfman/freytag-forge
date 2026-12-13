# Step 4: things leave the world when the story leaves them (design)

## Summary (plain words)

Today the world never forgets a thing. The kitchen's refrigerator, photograph and mug
are still "in the kitchen" when the story ends at the facility. Recommended rule, the
same in every story. **When a scene begins, a thing stays only if:**
1. **Someone has it.** Claire or anyone else holds or wears it, it is inside something
   they hold, or a person sits in or on it (a vehicle and what is in it).
2. **The new scene's own text names it** (item list, placements, or any mention in the
   scene file).
3. **It is in a place the player can still walk to** from where the scene starts.
4. **A promise or relationship the story recorded names it.**

Anything else goes back to how the story first declared it, with no place. If the model
made it up, it is deleted. People, groups and places are never removed.

**Going back to old places.** The player already cannot go back to an earlier scene's
place, except in 3B and 3C. There the whole facility becomes walkable again: the docks
with the truck, the perimeter, the archive, the purge chamber. I recommend letting each
place be **closed behind the player** by a story fact, with one authored sentence that
explains why ("The patrol marked the house. Going back now means being caught there.").
Closing is what makes rule 3 safe: a closed place loses its things, and the player can
never walk back into an emptied room. This story needs about seven such lines (13 places), plus one
re-placement in 3B (the archive panel). A new free check proves that no scene keeps a
thing it should have dropped, and that no open place was emptied earlier.

Fun cost: none. Every later callback to an earlier thing is a memory gated on a story
fact, not a visit: the thermos lot number in 1C, the calendar's lemon cake in 3A,
the truck-radio timing in 3A; I checked each gate in the scene files. A refusal line adds pressure instead of a flat "you can't".

## 1. Where scenes change and where things are placed

- The scene change happens in one place, `RuntimeState.apply_proposal`
  (storygame/runtime/state.py:271-290). When `changed_scene` is true it sets the entry
  fact, then calls `apply_scene_placements` (:289), then `apply_world_effects`. Bootstrap
  does the same for 1A after `World.seed()` (state.py:145-152).
- `apply_scene_placements` (storygame/runtime/world_model.py:141-209) places the
  protagonist, groups, each `item_placements` entry via `world.place` (:160-173), then
  characters and companions. On the entering turn, capture re-applies it after the
  narrated changes (storygame/runtime/capture.py:536-541, :692-697).
- `World.seed()` (packages/worldkeeper/src/worldkeeper/model.py:852-868) writes for every
  declared entity a parent from a container's `contents:`, starting axes, and hidden
  (first seed only). The 1A drawer's pens, clips, stapler and batteries come from
  `contents:` on `friend_drawer` (catalog.yaml:228-236): declared, not invented.
- A non-area parent comes only from a `wk_parent` fact (model.py:1079-1081). A declared
  entity always exists through the schema (model.py:543-556). So "removing" a declared
  thing means clearing its facts. It still exists, but it has no place.
- `_canonical_entries` (storygame/runtime/entry_snapshots.py:106-128) plays one state
  forward scene after scene, so the build-up is real runtime behaviour. Measured: placed
  things outside the scene's item list grow 4 (1A), 24, 37, 48, 57, 62, 66, 72, 74 (3C).

## 2. "Referenced by scene S"

- Definition: every catalog item id that appears anywhere in `scenes/S.yaml`. That covers
  structured values (`items`, `placements`, fact `on_assert` targets, claim
  `entities`/`reach`/`relevance`, `source_entity`, beats) and `$id` / `$id.noun` tokens
  in any text.
- Text and effect mentions matter. A scan of `items` alone misses: 2B
  `copied_secret_system_files` (on_assert move), 3A `detention_medical_records`
  (on_assert move), 3B `author_record` (entry addition), 3C `author_record` (prose), and
  1A `park_bench` (claims). The loaded package has already expanded the tokens (3B's
  variant reads "build record"), so the set must be computed when the scene is compiled.
- Build: add `SceneMetadata.mentioned_item_ids` (sorted tuple), filled in
  `storygame/story_source/c_scene.py::_metadata` (:108-141) by one recursive scan of the
  scene mapping against the catalog item ids. It stays story-agnostic.
- Verified, for free: all 125 claims' item refs appear in each of their
  `available_in_scenes` files; every fact-effect target appears in some scene file;
  `.match.yaml` files add no extra ids.

## 3. "Carried", and what comes with a kept thing (all world-only)

- Roots always kept: every thing with a character or group in its parent chain (held,
  worn, in a held bag, a companion's, picked up in play), and every non-area thing in the
  chain of a placed character or group (the seat or vehicle someone is in).
- Closure: **ancestors** of a kept thing are kept only as its place (their other
  contents are not added). **Descendants** of a root are kept: the truck's console and
  the laptop in it, a held bag's contents.
- Only things with a place in the area tree, or a free-text place, can be retired.
  Things never placed (later scenes' items, contents of unplaced containers) are left
  exactly as they are.
- The truck: placed again by 1B and 1C, so it and its contents stay through 1C; at 2A it
  sits unnamed and empty at the freight terminal, so it goes.

## 4. Invented things, people, places, other facts

- In scope: things only. People, groups and areas (model-created areas and their
  connections included) are never retired. I agree with that scope.
- A declared thing is **reset to its declared start**: retract every `wk_` fact with that
  subject (parent, relation, side, place_text, unplaced, moved, condition, status, axes,
  hidden, opens, facet, alias), then write back its seed facts (declared parent from
  `contents:` only, starting axes, declared hidden). A later scene that places it again (inspection_console: 2A, then 3B) gets it fresh.
  Play-changed state does not survive a gap; a story that needs it to must name the
  thing in the scenes between.
- An invented thing (one with a `wk_kind` fact, incidental props included) is
  **deleted**: all its facts go, and so does its `wk_memory` "addition:<id>" entry. Rule
  4 keeps it if a `wk_commitment_about` link names it. The canonical path has no
  accepted inventions, so this affects only live play.
- Story facts (non-`wk_`) are never touched. A later `on_assert` move of a retired thing
  places it again normally; a reveal is harmless.

## 5. Retiring safely

- Worldkeeper has no remove-entity method (`set_unplaced`, model.py:2048-2059, clears only
  the parent). Add `World.retire_things(root_ids, open_area_ids) -> tuple[str, ...]`: it
  works out carried things and the closure itself, resets or deletes the rest, returns
  what it retired, and changes nothing when run twice. No new predicate, so `state_export`
  (WORLD_PREDICATES gate, state_export.py:113) and the saved-game format are unchanged.
- `World.reachable_areas` (model.py:1365-1403) gains `closed=frozenset()`. A closed area
  is left out of both reachable and shut. Only the named area closes, not its children:
  3C needs `maintenance_network`, which sits under `purge_chamber`.
- Storygame adapter: call `retire_things` at the end of `apply_scene_placements`
  (world_model.py:141), with roots = the scene's `mentioned_item_ids` plus items in
  commitments, and open areas = reachable plus shut areas from the scene's ground root,
  after closings. This covers the real scene change (state.py:289), capture's re-apply
  (capture.py:537, :693) and the simulators (branch_report, gap_rules). Move `ground_root`
  and `route_states` (draft_travel.py:14-43) into world_model.py to avoid an import cycle.
- Undo/replay: `RuntimeSnapshot` clones facts (state.py:164-205), so undoing a scene change
  brings things back. Old saves keep extras until their next scene change.
- Retired ids elsewhere: name binding already scopes to what is perceivable, reachable or
  known (draft_names.py:23; draft_request.py:400-410). Run on a 1B entry state, "lake
  photograph", "kitchen" and "Josephine's house" are already `unavailable`. Leak scans are
  package-level. Knowledge projection only reads scene items (knowledge.py:112, 199), and
  every claim's things count as referenced (section 2).

## 6. Effects on tests and proofs

- **Entry snapshots:** 1A.json byte-identical (nothing to retire at bootstrap); 1B–3C
  change; fingerprint.json changes only because the source changes (closings, 3B panel).
  tests/golden/continuity_universe.json pins only knowledge/storylet counts: no change.
- **Frozen requests:** a request lists the visible THINGS, plus up to 6 reachable places
  with 3 things each (draft_travel.py:54-79). A scratch check against every frozen row:
  - no 1A–3A row names a thing these rules retire (a 3A "transfer carts" hit is entry
    text);
  - the 3B/3C rows change: they list "Facility perimeter. Things: alarm log, cooling
    manifold, facility gate" (dry/payloads.jsonl S-3B/S-3C, m6 3B, m7 3C). Closing the
    perimeter removes that row and brings in the next-closest place.
  - Rejected alternative: "keep everything at the same top-level site" leaves every row
    unchanged, but keeps the truck, docks, perimeter, archive and purge-chamber things
    through 3C. That breaks the owner's rule.
- **Free proof:** `python -m storygame.runtime.sync_derived --check` (sync_derived.py:79-105)
  rebuilds dry/, dry/m6 and dry/m7 with the dry transport, writes nothing, and names the
  stale files; a scratch diff by case must show only 3B/3C cases changed. dry/m6-cuemove
  and dry/m7-1c* are outside sync_derived and stay as records. Billed M-series results
  (M5 sheet, m-fixes-proof) are 1A/1C evidence and stay valid.
- **Tests that probably pin the old build-up** (T5 runs exactly these and may update
  old-behaviour tests): tests/test_entry_snapshots.py, test_late_scene_repro.py (3B/3C
  names and placements), test_draft_guard_pins.py (2B snapshot), test_draft_request.py,
  test_draft_names_short.py, test_draft_travel.py (:56 places 3A on a 1A state),
  test_step4_park.py, test_1c_clock.py, test_start_scene_session.py, test_gap_rules.py,
  test_sync_derived.py.

## 7. Going back to earlier places (owner question)

**Today.** All 8 scene changes go forward (t_1a_1b … t_3b_3c). The only connections are
house↔outside, both in 1A. Travel is limited to the ground root's subtree plus
connections (model.py:1365; draft_travel.py:46). A move outside it is refused
`place_unreachable` (draft_changes.py:122-135) with the generic line "cannot get to X
from here now. Show the attempt." (draft_repair.py:22). Two catches:

- **1B:** "Josephine's house" does not bind, so it fails as `name_not_available` with no
  story reason. `house_marked_for_return` is set in 1A and never read again.
- **3B/3C:** the ground root widens to `regional_facility`, the smallest area holding
  both the location and the player's placement (security_corridors, broadcast_chamber).
  So the truck's freight terminal, the perimeter, the archive and the purge chamber are
  all walkable in the climax.

**Recommendation: forbid return, with an authored reason.** The engine stays
story-agnostic:
catalog place fields `closes_when: <story fact>` and `closed_text: <one sentence>` (the
scene-entry facts `scene_2b_entry_known` … already exist, state.py:301, so "closed once the
story leaves" needs no new fact); worldkeeper `reachable_areas(closed=…)`;
`draft_names.known_ids` adds places whose closing is active, so the name binds and is then
refused; `draft_repair` uses "{closed_text} Show {mover} deciding against it." instead.

Closings to author (story CLI):

| Places | Closed when |
| --- | --- |
| friend_home, kitchen, outside_house (patrol line; leaving 1A already needs the patrol pressure) | `scene_1b_entry_known` |
| los_angeles_park | `scene_1c_entry_known` |
| freight_terminal, loading_docks, dock_ramp, service_level, intake_bay | `scene_2a_entry_known` |
| theorist_hideout, facility_perimeter | `scene_2b_entry_known` |
| secret_system_archive | `scene_2c_entry_known` |
| purge_chamber (only itself) | `scene_3a_entry_known` |

Left open in 3B/3C (the climax uses them): detention, medical, holding, infrastructure
corridors, executive office, escape, maintenance network. Re-place
`cooling_service_archive_panel` in 3B (corridors reachable again; it was dropped at 2C).
Claude writes the seven lines; the owner reviews them.

**One rule.** Rule 3 uses exactly this reachable set. Things leave when nobody has them,
the scene does not name them, and the player cannot walk to them. With the closings, the
things dropped are: 1B the house and kitchen; 1C the park; 2A the truck and docks; 2B the
perimeter and hideout; 2C the archive; 3A the purge chamber.

## 8. Things that legitimately cross scenes (for the owner to eyeball)

- **Held by Claire:** key_evidence (1A→3C), route_clue, coded_clue, friend_photograph
  (1B→3C), inspector_badges (2A→3C), copied_secret_system_files (2B/2C→3C),
  override_codes and secret_channel (3A→3C).
- **Held by someone else:** player_watch. Claire wears it in 1A and 1C. She gives it to
  the hooded woman in 1C, and it is with Josephine from 3A to 3C.
- **Named again by the next scene:** player_truck with its two seats, radio, console, and
  player_laptop in the console (1A→1C); cooling_service_archive_panel (2A→2B, and 3B after
  the re-placement); emergency_surface_gates (3A→3C); inspection_console (2A, 3B→3C).
- **Still reachable:** gate_status_panel, wrist_tags, checkpoint_reader and
  detention_medical_records (3A→3C); executive_desk (3B→3C).

## 9. Risks and things not verified

- A gap scene resets changed state (section 4). Harmless here: inspection_console is
  fixed and has no axes.
- `item_facts._package_seed` (item_facts.py:204-221) projects a scene on a clone and will
  now retire too. That is consistent, but its `_view` for a non-current scene was not
  checked.
- Not verified: whether the older item_facts path checks reachability (draft path does).

## 10. Tests (time each new pytest; report any over 10 s)

- packages/worldkeeper/tests/test_retire_things.py: `test_held_thing_and_its_contents_stay`,
  `test_thing_in_closed_area_resets_to_declared_start`,
  `test_contents_child_gets_its_declared_parent_back`,
  `test_invented_thing_is_deleted_with_its_memory_entry`, `test_thing_named_by_a_promise_stays`,
  `test_vehicle_a_person_sits_in_stays_with_its_contents`, `test_retire_twice_changes_nothing`.
- packages/worldkeeper/tests/test_reach.py: `test_closed_area_is_neither_reachable_nor_shut_but_its_child_is`.
- tests/test_scene_mentions.py: `test_token_and_effect_mentions_count_for_the_scene`.
- tests/test_scene_retire.py: `test_1b_entry_has_no_kitchen_things`,
  `test_truck_stays_through_1c_and_goes_at_2a`, `test_undo_across_a_scene_change_restores_things`.
- tests/test_place_closings.py: `test_going_back_to_the_house_in_1b_gets_the_patrol_line`
  ("Go back to Josephine's house.").
- tests/test_scene_things_rule.py, the free check on the real story: for every scene, (a) no
  placed thing that is not kept, and (b) no reachable area that lost things at an earlier
  entry. Both must be empty. `python -m storygame.runtime.scene_things` prints section 8.

## 11. Build order (Ringer tasks, one file group each)

1. **T1 worldkeeper:** `retire_things` and `reachable_areas(closed=)`, plus their tests.
2. **T2 compile:** `mentioned_item_ids`; the place fields `closes_when`/`closed_text`
   (models.py, c_scene.py, c_world/loader check, story CLI support); tests.
3. **T3 runtime:** world_model adapter, the ground_root move, draft_names, draft_repair;
   tests.
4. **T4 story source via the story CLI:** the closings and the 3B panel; write the entry
   snapshots; add storygame/runtime/scene_things.py and tests/test_scene_things_rule.py.
5. **T5 re-freeze:** `sync_derived --check` and the by-case diff (only 3B/3C may change),
   then write with `sync_derived`; update the section 6 tests; add shard-duration entries.

Run the full suite once, at the end.
