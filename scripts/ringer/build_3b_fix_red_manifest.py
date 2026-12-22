"""Ringer manifest: red tests for the 3A authorization item and the 3B no-dead-end redesign (Opus design, owner-approved 2026-12-21)."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import middle_act_common as c  # noqa: E402

HARNESS = """FIRST read tests/test_3a_no_dead_end.py (it already drives scene 3A with a neutral staller: `_start_3a`, `_neutral_run`, `_source_scene`, `_match_scene`, `_beat`, `_fact`; reuse that style, copy the helpers you need into your new file, do not import from another test file), tests/test_canonical_entry_path.py, tests/test_stall_exit_audit.py, and storygame/runtime/entry_snapshots.py (`load_entry_snapshot(STORY, "3B")` and `state_from_snapshot(PACKAGE, snapshot, STORY)` give the real canonical entry state of a scene). Read data/stories/continuity-initiative/source/catalog.yaml, scenes/3B.yaml, scenes/3B.match.yaml, scenes/2A.yaml and scenes/3A.yaml. None of the design below is in the story yet. Do NOT change any other file."""

AUTH_BODY = HARNESS + """

THE DESIGN. In scene 3A a runner presses a "folded one-use authorization" into Kristin's hand (beat `treatment_wing_sealed_3a`, which sets the fact `military_override_codes_available`; the fact's `on_assert` moves the catalog item `override_codes` to the player). The catalog names that item "emergency override codes" with no alias, so when a player types "Use my one-use authorization on the emergency surface gates." the narrator is not told the item exists and says Kristin does not have it. The fix gives the item the words the story text uses.

Required behaviour (write each as its own test; assert on the real compiled PACKAGE and the real runtime, not on text you copied):
1. Catalog item `override_codes` is named "one-use authorization" (the `name` field), and its names as the world reports them (`world_for(PACKAGE, facts).names("override_codes")`, see storygame/runtime/world_model.py `world_for`) include ALL of: "one-use authorization", "authorization", "gate authorization", "emergency gate authorization", "override codes", "emergency override codes".
2. The catalog entry `override_codes` is no longer hidden-without-a-handle: after the fact `military_override_codes_available` is asserted in a running 3A engine (use `_start_3a` and engine.turn as the 3A test file does), the world places `override_codes` with the player (carried), and it is visible to the player.
3. Name matching: using the same name matcher the narrator request uses (`_command_names_thing` in storygame/runtime/item_facts.py, or the `_referred_lines_for_command` path through the real `ItemFactsProvider` subclass used elsewhere in tests; find how tests/test_draft_held_use.py or tests/test_draft_names_short.py exercise it), the commands "Use my one-use authorization on the emergency surface gates." and "Show the authorization to the gate reader." both name `override_codes` once it is carried, and the held-item information given to the narrator request for the first command contains the item (assert on the observable request text or lines that mention the item's name).
4. Source rule: every 3A, 3B and 3C story text (entry, entry additions, beats `say`/`text`, reveal variant text, text_when, says, bridge, ending additions in source/scenes/*.yaml) that contains the word "authorization" is covered by an item whose names include that word, so the narrator can resolve it (assert the catalog has such an item and that the item `override_codes` is the only 3A item whose names include "authorization").
5. Leak guard: the new alias "authorization" must not appear in the names of any item or place that is placed in scenes 1A to 2C (assert no catalog entry other than `override_codes` has "authorization" or "gate authorization" among its name, aliases or scoped_aliases).

Write at least 4 tests in the new file. Use the existing test style (plain pytest functions). Do NOT edit catalog.yaml."""

B3_BODY = HARNESS + """

THE DESIGN. Scene 3B must have no dead end. A real blind-player run never left it: the console was in a different area from the player and every console command was rejected, nothing spoke for the first 8 turns, and the office chain needed words the player had never seen. The redesign (all story data) is below. Write each rule as its own test with a clear name. Source rules read the YAML with the same loader helper as tests/test_3a_no_dead_end.py; behaviour rules drive the real runtime from the real canonical entry state of 3B (neutral staller: provider.selected = (), command "Inspect the nearest concrete feature for a safe route." each turn, as tests/test_stall_exit_audit.py does).

SOURCE RULES
1. Catalog items exist: `relief_valves` (fixed, names include "relief valves", "valves", "valve wheels"), `corridor_diagnostics_box` (fixed, names include "diagnostics box", "wall box", "console"), `executive_screen` (fixed, names include "executive screen", "screen"), `marked_site_list` (names include "marked site list", "site list"). Existing catalog items gain names: `secret_channel` includes "radio"; `detention_medical_records` includes "records", "signed records", "treatment files"; `executive_office` (an area) includes "office". Check names with `world_for(PACKAGE, facts).names(id)` on the compiled PACKAGE.
2. Scene 3B `items` list contains relief_valves, corridor_diagnostics_box, executive_screen, marked_site_list, national_broadcast_controls and does NOT contain inspection_console or cooling_service_archive_panel. Placements: relief_valves and corridor_diagnostics_box have parent security_corridors; executive_screen parent executive_office; marked_site_list parent executive_desk; national_broadcast_controls parent broadcast_chamber.
3. No 3B story text (entry, entry_additions, beats say/text, reveal variant text, text_when, says, bridge, lines) contains, case-insensitively, "inspection console", "access panel" or "intercom". The 3B entry text mentions "relief valves", the "radio", the "diagnostics box", "broadcast controls" and the word "executive" (the player needs to see her options).
4. 3B `turns` is min 7, nudge 11, handoff 15.
5. 3B beats: ids and turns exactly `friend_valve_look_3b` 2, `theorist_login_offer_3b` 3, `theorist_login_used_3b` 4, `office_cue_3b` 6, `records_chime_3b` 7, `relay_power_3b` 8, `relay_cost_3b` 9, `bargain_fallback_3b` 10, `charles_speaks_3b` 11, `theorist_offer_3b` 12, `theorist_goes_3b` 13. Beats `destruction_3b` and `relay_drop_3b` no longer exist. `relay_cost_3b` has no say/text (it only sets `theorist_hurt_at_relay`) and is guarded so it sets it only when `relay_open` is false. `theorist_login_used_3b` sets `human_security_control` and `theorist_flagged`. `office_cue_3b` sets `executive_office_reached`. `theorist_goes_3b` sets `relay_open` and `theorist_confession_available`. `bargain_fallback_3b` sets `detention_locations_offer_known`, `detention_locations_secured` and `case_recovered`.
6. Reveal (storylet) SL-3B-A (`sl_3b_a`) has four decoy variants whose earn conditions mention (one each) the "relief valves", the "radio", the old login / "old access", and the "diagnostics box", each variant's outcome commits `human_security_control`, and the cost facts `false_flood_set`, `radio_feint_used`, `theorist_flagged`, `badge_burned` are each committed by exactly one variant. No variant's earn_when or match words contain "console", "screen", "log" (as a word), "approvals", "flood order" or "confession". Declare any new facts in scene 3B's facts.
7. Catalog: `tech_badge` has `owner: pump_tech`; `case_plate` description contains "A label, not a lock". Scene 2A source: the fact `badge_taken` has an `on_assert` move of `tech_badge` to the player, and `tech_knocked_out` has a `set_axis` making `pump_tech` unconscious (find how other facts in scenes/*.yaml declare on_assert moves and axis changes).

BEHAVIOUR RULES (real runtime, from the real canonical 3B entry state)
8. In the canonical 3B entry state, `tech_badge` is carried by the player and `pump_tech` is unconscious (read it from the world built from the entry state).
9. Stall run: a neutral staller leaves 3B (state.current_scene_id != "3B") by turn 13, and before leaving these facts are true: `executive_office_reached`, `antagonist_abandoned_executive`, `case_recovered`, `theorist_flagged`, `theorist_hurt_at_relay`, `relay_open`. At most one beat text is published per turn and every turn from 2 to 13 either publishes a text or is exactly turn 9 (the textless cost turn); assert no two ladder beats' texts appear in one turn's narration.
10. Case handed over: the same stall run with the fact `case_handed_over` true at the start still ends with `case_recovered` true.
11. Fast path: starting from the entry state with player commands that select the knowledge ids of SL-3B-A (a decoy), then SL-3B-E, SL-3B-B, SL-3B-D and SL-3B-C in order (select a knowledge id the way tests/test_richer_3a.py or tests/test_canon_journey.py `_drive` does; ids come from the compiled PACKAGE `knowledge_indexes`), the scene exits by turn 7 and `theorist_hurt_at_relay` is false.
12. Typed-command acceptance: from the entry state, the commands "Examine the diagnostics box.", "Open the relief valves.", "Use my radio." and "Go to the office." are each accepted by the runtime without a rejection (engine.turn returns normally and the turn is not a rejected turn; find how tests/test_reference_clarification.py or tests/test_stall_exit_audit.py detect a rejection).
13. The stall-run published narration for the whole run never contains "inspection console", "access panel" or "intercom".

Write at least 10 tests. If a behaviour assertion cannot be written because the harness does not expose something, assert the nearest observable fact (a fact value, scene id or published text) rather than skipping."""

manifest = {
    "run_name": "3b-fix-red",
    "workdir": c.WORK,
    "max_parallel": 2,
    "worktrees": True,
    "repo": c.REPO,
    "tasks": [
        c.red_task("auth-red", "tests/test_3a_authorization_item.py", 3, AUTH_BODY),
        c.red_task("b3-red", "tests/test_3b_no_dead_end.py", 8, B3_BODY),
    ],
}
Path(__file__).with_name("3b-fix-red-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
