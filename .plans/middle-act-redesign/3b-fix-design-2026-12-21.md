# 3B fix design (Opus, 2026-12-21); owner approval to build is still pending

Source: Opus design pass after the seeded playthrough (see `playthrough-2026-12-21.md`, defects 2 and 5). I verified two claims in the files: `inspection_console` is placed in `infrastructure_corridors` (3B.yaml:198-199) while the player starts in `security_corridors` (3B.yaml:204-205); `tech_badge` has no owner and 2A's `badge_taken` shows no move. The rest is Opus's reading and is not yet verified.

## Diagnosis
1. The console is out of reach, yet the entry, the `human_security_control` cue and its nudge all point at it. All five console commands were rejected, and rejected turns do not advance the scene clock, so the harness stopped at 5 rejections.
2. Nothing moves a stalling player. No 3B beat speaks before turn 9; every later storylet needs `human_security_control`, which no beat sets. In an in-memory stall run turns 1 to 14 were silent, then the turn-15 backstop dumped every fallback at once, skipped the office and Charles, and never set `case_recovered`.
3. The case is a trap. The entry gives no goal, and the `theorist_name_kept` line ("Anyone who opens it will read who built this", 3B.yaml:47) invites opening it. `case_plate` is a separate fixed item on the case.
4. The badge never moved: in the 3B entry snapshot `tech_badge` is still on `pump_tech`, and the tech is still conscious, yet the entry says the badge is clipped to Kristin's jacket.
5. The office chain needs words the player never saw ("approvals" 3B.yaml:405, "flood order" :523, "confession" :577). Text also names undeclared things: marked site list, intercom, executive screen, "access panel" (resolves to the 2B archive panel), broadcast controls.
6. Beat timing: `destruction_3b` and `relay_power_3b` both speak at turn 9; `relay_drop_3b` (turn 10) needs `relay_open`, which SL-3B-C does not target until turn 11.

## Design (story data only, no engine code)
**Catalog.** New fixed items: `relief_valves` (aliases relief valve, pressure-relief valves; scoped valves, valve wheels), `corridor_diagnostics_box` (name "diagnostics box"; scoped wall box, console), `executive_screen` (scoped screen, channel, call). New `marked_site_list` (scoped site list, list). New scoped aliases: `secret_channel` radio; `detention_medical_records` records, signed records, treatment files; `broadcast_relay` relay, relay chamber; `executive_office` office. `tech_badge` owner `pump_tech`. `case_plate` description "A brass maker's plate riveted to the lid. A label, not a lock."

**2A.** `badge_taken` gets an `on_assert` move of `tech_badge` to the player ("clipped to $player's jacket"); `tech_knocked_out` sets pump_tech unconscious. Rerun entry snapshots.

**3B items.** Drop `inspection_console` and `cooling_service_archive_panel` from 3B; add `national_broadcast_controls` in `broadcast_chamber`; valves and diagnostics box in `security_corridors`; site list on `executive_desk`; screen in `executive_office`. Text fixes: "access panel" to "relay chamber door", "intercom" to "executive screen", "national network controls" to "broadcast controls"; no 3B text names "inspection console".

**New entry text.** "Doors slam shut ahead of them before they reach them. A camera swings to the next junction and waits. $theorist watches it settle. 'It isn't following us. It's waiting for us.' $friend looks at the red valve wheels on the wall, then at the radio in $player's hand. 'Then give it somewhere else to wait.' / $player counts what she has: the relief valves on the water mains; the radio, and $friend's people below; the diagnostics box on the wall, the same make she worked at the gate; and $theorist, who keeps looking at the door readers. The broadcast controls are in $executive's office at the end of these corridors. $secret_system holds every door between."
Entry additions: plate ("$theorist's name is still on the brass plate of the case. He has not looked at it since the archive."); badge ("The pump tech's county badge is still clipped to $player's jacket. $friend has seen whose it is and has not asked.").

**SL-3B-A decoys** (each commits `human_security_control`; text ends "At the corridor's end $executive's door stands unwatched; $friend is already looking at it."): r1 relief valves, cost fact `false_flood_set`; r2 radio feint, `radio_feint_used`; r3 theorist's old login, `theorist_flagged`; r4 diagnostics box false alarms, `badge_burned`. Keep r2 "guidance useless" as catch-all.

**Office chain.** E reach the office (goes to the office or follows Michelle; text shows records open under Rebecca's signature and the executive screen carrying a channel marked with Charles's name). B the bargain (picks up or hands Michelle the records, takes the site list, or accepts the offer). D Charles (answers or listens to his call; adds the theorist's line "They'll call it fake. Unless the man who built it says it isn't."; extra lines for `false_flood_set` and `theorist_flagged`). C the relay (lets the theorist go, argues, or begins the broadcast; `theorist_hurt_at_relay` adds "he forces the relay open with his bare hand"). No earn word uses console, screen, log.

**Stuck ladder** (one text per turn, each guarded by its fact being false): t2 look; t3 login offer (`theorist_login_offered`); t4 login used (`human_security_control`, `theorist_flagged`, delivers r3); t6 office (`executive_office_reached`, delivers E); t7 records and the chime; t8 `relay_power_3b` (moved from 9); t9 relay cost, no text (`theorist_hurt_at_relay`, only if the relay is not yet open); t10 bargain fallback (`detention_locations_offer_known`, `detention_locations_secured`, `case_recovered`); t11 nudge, Charles speaks anyway; t12 theorist offer; t13 theorist goes (`relay_open`, `theorist_confession_available`), then the bridge. Remove `destruction_3b` and `relay_drop_3b`. Keep the turn-15 backstop. **Turn bounds** min 10 to 7; nudge 11 and handoff 15 unchanged.

## Tests, red first
New `tests/test_3b_no_dead_end.py`: stall run exits by turn 13, earned, with `executive_office_reached`, `antagonist_abandoned_executive`, `case_recovered` (also on the `case_handed_over` path), `theorist_flagged`, `theorist_hurt_at_relay`; at most one ladder text per turn. Every noun in 3B text resolves in 3B; "inspection console", "access panel", "intercom" absent. "Examine the diagnostics box", "Open the relief valves", "Use my radio" are not rejected and earn SL-3B-A with their own cost fact. Natural office commands earn E, B, D, C ("Go to Rebecca's office", "Pick up the records", "Answer the call", "Let Brandon go"). 3B entry world has the badge on the player and the pump tech unconscious. A fast path exits at turn 7 without `theorist_hurt_at_relay`.
Update: `test_scene_2a_corridors.py:23`; `test_late_scene_repro.py` lines 71, 213, 351, 532, 556; `test_storylet_expiry.py:88`; `test_middle_act_costs.py` lines 248-268 and 310/327; entry snapshots, fingerprint, `shard_durations.json`, 3B journey scripts (`test_canon_journey`, `test_game_path_journeys`).

## Risks and open items
- Rejected turns don't advance the clock, so any remaining rejection cause is still a dead end; an engine change (counting rejected turns, "I don't see that here") would be a separate task.
- Not checked: whether a beat's `delivers:` marks the storylet fired for the "earned forward" rule.
- "records" alias may collide with the "records archive" place; "radio" with `truck_radio`. Needs leak and alias scans.
- Typing the full "inspection console" would still reach the old out-of-reach console; the scoped alias "console" on the box covers the short form only.
- The "Do you mean the badge or the brass plate?" loop (defect 5, second half) is engine behaviour and outside this design.
- Optional: lowercase the case's name to stop the capitalised "Steel data case" in narration.
- `relay_power_failing` has no 3C reader today.
