# Work units: what changes, in what order

Part of [the middle-act redesign](../middle-act-redesign.md). Read this before
building any part of it.

## How every unit is built

- **Story source:** edit only through `python -m storygame.story_cli`, then run
  `python -m storygame.runtime.entry_snapshots write`. Under the repo rule,
  approved prose goes in directly, with targeted checks and no Ringer worker.
  Any code or worldkeeper change goes through a one-task Ringer manifest.
- **One change per unit.** Each unit ships on its own and leaves the game
  playable.
- **Per unit:** Claude drafts the prose. The owner approves it. Then: the
  story CLI, entry snapshots, the targeted tests named below, ruff, and
  `scripts/gap_rules.py` plus `scripts/branch_report.py` on the touched
  anchors. Run the full suite once, at the end of the series. Time any new
  pytest test and report any over 10 seconds.
- **Plan upkeep:** this file records each unit's status as it lands. Plan
  updates ride in the unit's own PR.
- **Tests:** update pinned old-behaviour tests where the change is intended.
  Add new tests only where they give complete, useful coverage.

Units are ordered so that the cheapest, clearest wins come first.

## Status

| Unit | State |
| --- | --- |
| U1 to U5 | story edits and green tests done; full suite green (2026-12-21) |
| Heist revision (2B heist, 2C case dilemma, act 3 around one case) | story edits, red tests and green tests done; full suite 6177 passed (2026-12-21). Gap rules clean on t_2a_2b, t_2b_2c, t_2c_3a. Not yet played: pacing, whether the swap reads clearly, and the three-way 2C choice against the turn budget need a playthrough |
| Heist costs (V4) | story edits, red tests and green tests done; full suite 6245 passed (2026-12-21). In: 2C carts clock (carts_rolling_2c, carts_gone from recovery), 3A signal incident i_3a_signal (3A turns 12/13/16), 3B relay cost (3B turns 10/11/15), blocks_sealed_late and theorist_hurt_at_relay carried to 3B and 3C. Scoped down: plate readers are a 3B entry line and a 3C ending line only. Not yet played: whether the pressure reads as a real threat needs a playthrough. Opus read of the prose and a scripted transcript (2026-12-21): fixed Rebecca leaving before the dilemma, the carts and ticket repeating after a case choice (missed-window beats now show a fallback line once a choice is made, in 2A, 2B, 2C, 3A), the sweep line naming Charles, the 3A late signal no longer citing codes the player may not hold, the doubled reunion; left as is: 2B options beat stays at turn 2, 3C epilogue storylets that need facts no earlier scene sets (older than this work) |
| 3A no dead end | Opus-designed, owner-approved (2026-12-21). 3A turns 13/14/17. A staller or a player who never wins the official now gets: Michelle sighting Kristin (turn 3), a hint at the treatment wing (turn 8), a runner bringing the one-use authorization (turn 10, the official stays sealed behind: `official_left_behind`), a last call (turn 11), a rushed reunion if they never met (turn 12, `reunion_deferred`), then Michelle gives the signal (turn 13). SL-3A-K is textless. Costs reach 3B and the 3C ending. Full suite 6289 passed. Not yet played |
| Playthrough 2026-12-21 | Seeded run of 2A to 3C found nine defects; findings, ranking and fix order in `playthrough-2026-12-21.md`, transcript beside it. Fixes 1 (3A authorization item) and 2 (3B dead end) built test-first and Opus-reviewed in PR `story/middle-act-playthrough` (design and review in `3b-fix-design-2026-12-21.md`); a seeded staging replay of 3A and 3B after merge is still to do. Defects 3 to 9 are verified and designed in `defects-3-to-9-design-2026-12-22.md`, built as seven PRs in that file's order: PR 1 engine guards (defect 5 clarify loop, pressure moment after a scene change) merged as #995; PR 2 catalog aliases (defect 6) merged as #996; PR 3 silent 2B and 2C recoveries (2B recovery paragraph, 2C purge texts, carts_gone, route ticket item, notched door closed once forced) merged as #997; PR 4 2C choice coherence merged as #998; PR 5 3C broadcast cut-in merged as #999; PR 6 3A reunion merged as #1000; PR 7 2A bridge (exit bridge names the cooling-service panel, console introduced before its limits) open; next: staging verification run |
| Emotional pass | partly in the prose of U1 to U5; the dedicated read-through is still to do |

## U1: Remove the recited steps and the empty hurry lines (subtractive)

- 2A `entry`: drop "Put your hands on the lines, read the gauge, trace the
  vent, and tell me exactly what is failing." Keep "If there is a fault, show
  me."
- 2B `pressure_moments.theorist`: delete the "Two minutes" and "next minute"
  lines. Keep the third, which is an action.
- 2C `lines.theorist_choice_2c`: replace it with the theorist's one-sided
  argument line.
- 3A `override_deadline_3a`: add `when: {military_override_codes_available: true}`.
- Each removal ships only with its replacement, so the game stays playable.
  The 2B "Pull your own file first" pointer is removed in U6, together with
  the designation search. Michelle's "where the experiment records wait"
  pointer is removed in U2, together with her problem line and the ungated
  official.
- Tests likely touched: `tests/test_scene_wants.py` (pins "Two minutes"),
  `tests/test_report_telemetry.py` and `tests/test_canon_journey.py` (name
  `override_deadline_3a`), `tests/fixtures/narration_corpus.json`, and any
  baseline prompt pin found by grep. Parity fixtures under
  `tests/fixtures/parity/` are legacy snapshots. Leave them unless a test
  compares them live.

## U2: Experiment records with a reason, and the official without the hidden gate (3A, 3B)

- Catalog: new fixed things `records_cabinet` and `records_transfer_slip`
  (3A, in `medical_level`). Give `detention_medical_records` a placement in
  `executive_office`. Add "experiment records" to its `scoped_aliases`.
- 3A: remove the `on_assert` move of the records under
  `behavioral_experiments_known` (3A.yaml:129-132). Place `senior_official` in
  `medical_level` (the treatment wing). Rework SL-3A-B so the treatment room
  is seen and heard. Retire SL-3A-E, whose job moves to the slip. Gate SL-3A-D
  on a new `official_believes`, not on `behavioral_experiments_known`, and add
  three earn routes (show the copied files, Michelle vouches, the loop word).
  Add Michelle's problem line to SL-3A-A's text and a `wants.friend` update.
  Drop "where the experiment records wait" from `lines.medical_point_3a` and
  `friend_points_3a`. Remove the `senior_official` entries from the SL-3A-A
  and SL-3A-B `speaker_text`, because he is no longer in the block.
- 3B: the records on `executive_desk`; optional `records_taken_from_desk`,
  read by the 3C broadcast-list wording.
- 3A.match.yaml: evidence for the slip and the cabinet, the official's three
  routes, and `leak_terms` for "executive office" before the slip is read.
- Tests likely touched: `tests/test_3a_records_followup.py`,
  `tests/test_medical_records_alias.py`, `tests/test_richer_3a.py`,
  `tests/test_speaker_text.py`, `tests/test_late_scene_repro.py`,
  `tests/test_markdown_story_package.py`, `tests/test_2c_paths_repro.py`;
  regenerate `.plans/disclosure-matrix.*`.

## U3: The transit token's job (2C, 3A)

- Catalog: new fixed opening `transfer_stair_door`, with a "three square
  notches" description. `route_clue` moves from 2A `items` to 2C and 3A.
- 2C: Michelle's ticket text in SL-2C-D and SL-2C-E names the notched key. A
  new small storylet commits `transfer_door_opened` (uses the token) or, as
  the fallback, `transfer_door_forced` (the theorist's card). Two bridges
  commit `transfer_stairs_reached` from either fact. The exit `t_2c_3a` needs
  `combined_broadcast_rescue_plan_known` and `transfer_stairs_reached`. The
  purge recovery `sl_2c_e` commits `transfer_door_forced`, so no strand.
  Check that a bridge may feed an exit fact (as `bridge_2a_restricted_access`
  does), and that holding the token lets the engine perform the unlock as a
  prerequisite step.
- 3A: an `entry_additions` line for `transfer_door_forced`, and a "You kept
  it." line on the reunion when the token is held.
- First, verify token custody after 1C-R2 with `scripts/situation_trace.py`.
- Tests likely touched: `tests/test_world_placements.py`,
  `tests/test_audit_unbound_item.py`, `tests/test_bench_item_facts.py`,
  `tests/story_words.py`.

## U4: 2A The Gate rebuild (largest unit)

- Catalog: new character `pump_tech`, with a `conscious` / `unconscious`
  axis and no `unavailable`. New item `tech_badge` (held by `pump_tech`). New
  fixed things `pump_truck`, `pump_shed`, `side_gate` and its `side_gate_reader`.
  Retire `inspector_badges` (the jackets come in by entry text only, or as a
  new item). Fix the 1C to 2A bridge and 2A `entry`.
- Name collisions to avoid. Read `docs/world-model-grounding/things.md` and
  `characters-and-names.md` first. Fix any collision by renaming the fiction.
  - "van" is taken by `transfer_van`, so say "pump truck".
  - "reader" is taken by `checkpoint_reader` (3A). Name the new one "side-gate
    reader", and keep "reader" out of its scoped aliases.
  - "badge" was `inspector_badges`, which is retired. The new `tech_badge` may
    take "badge" only after that.
  - "gate" is taken by `facility_gate`. Use "side gate".
  - Add at most two new named people per scene (the fun plan's limit).
- 2B outline 2B.3 says "That is how two badges were forged in one night."
  Rewrite it as "That is why a stolen badge with the wrong face still passed"
  (or as the talk-in wording), and carry the same change into SL-2B-E's text.
- 2A: replace incident `i_2a_real_leak` with outcomes `gate_talked_in` and
  `badge_taken`, keeping its recovery `sl_2a_d`. New storylets: talk-in, take
  badge (three earn routes), and hide the tech. SL-2A-E's three-checks line
  moves to the reader. The supervisor's rant line carries the pumps plant. The
  console limits line goes to the theorist. The 2A `wants` gain `pump_tech`.
- `restricted_corridor_access` and `executive_observing_infiltrators` stay as
  route facts, so 2B and 3A wording are untouched.
- Tests likely touched: `tests/test_scene_2a_*`,
  `tests/test_2a_supervisor_impatience.py`,
  `tests/test_recovery_after_choice.py`,
  `tests/test_phase1_slice_playthroughs.py`, `tests/test_canon_journey.py`,
  `tests/test_spine_expected_reveals.py`, `tests/test_incident_loader.py`,
  `tests/test_branch_report.py`, `tests/test_gap_rules.py`,
  `tests/test_situation_trace.py`, `tests/test_guard_vocabulary.py`,
  `tests/test_narration_term_traps.py`, and the place-feed baseline prompts.

## U5: The body is found (2B, 2C)

- 2B: beats `tech_found_open_2b` (turn 1) and `tech_found_hidden_2b` (turn 3),
  guarded by U4's facts, with `verbatim` radio lines. An `entry_additions`
  line for each.
- 2C: `entry_additions` and `text_when` lines for Rebecca's leverage, guarded
  by `tech_found`.
- Depends on U4.

## U6: 2B search from Michelle's number, and the sweep count

- 2B `entry` rewrite (designation search). SL-2B-A's `earn_when` widens to
  "searches for Michelle or her designation, or pulls her own file". The
  held-transfer text folds into the record.
- Sweep beats `sweep_far` / `sweep_near` / `sweep_here`, each with a
  `cover_suspected` variant that starts closer. Stall options: the theorist's
  bluff (new storylet, sets `theorist_stalled_sweep`) and killing the aisle
  lights.
- Recovery `sl_2b_d` gains costs `archive_alarm_raised` and a `stolen_badge`
  move back to the supervisor. Michelle's reply is handed over as a printout.
  Verify that the loader accepts a cost on the recovery path.
- Tests likely touched: `tests/test_scene_wants.py`,
  `tests/test_recovery_after_choice.py`, the 2B paths in
  `tests/test_phase1_slice_playthroughs.py`, and `tests/test_branch_report.py`.

## U7: 2C carts clock and its cost

- Beats `carts_rolling_2c` and `carts_gone_2c`, guarded so they stop when a
  commitment is made. The recovery `sl_2c_e` adds `carts_gone`. The
  `transfer_carts` placement text gets the hand and the voice. 3A
  `entry_additions` read `carts_gone`.

## U8: 3A signal incident and the lockdown count

- New incident `i_3a_signal`. Outcomes: Kristin's signal after the codes
  (SL-3A-C-R1/R2) vs. Michelle's recovery signal. The missed window comes
  from the lockdown beats. The cost is `blocks_sealed_late`, read by the 3B
  entry and the 3C ending wording. `detention_lockdown_spreading` gets
  readers. The gate panel placement text carries the countdown. Fix
  SL-3A-C-R1's `earn_when` ("gives the signal on the radio").
- The codes-to-Michelle fallback commits the existing 3C
  `gate_authorization_with_friend`. Check 3C SL-3C-I/F for any assumption
  that Kristin holds the codes.

## U9: 3B decoys with the hands, and co-location (lighter pass)

- Place a wall diagnostics box (`corridor_diagnostics_box`, scoped alias
  "diagnostics box", never "panel": "panel" belongs to the cooling-service
  archive panel and the gate-status panel), or move `inspection_console`, in
  `security_corridors`. New fixed `relief_valves`. SL-3B-A gets variants for
  the valves, the radio feint and the theorist's login (cost
  `theorist_flagged`). The 3B entry is rewritten to show JANUS waiting.
- Office chain: the records under Rebecca's signature on `executive_desk`;
  SL-3B-B earned by taking or handing over the records; the chiming channel on
  the screen, with a nudge-turn beat in which Charles speaks anyway; the
  theorist's own confession line, which makes SL-3B-C earned by letting him go
  or arguing.
- The `relay_power_failing` reader, the relay-drop beat, and the cost the
  owner picks in decision 7 (recommended: `theorist_hurt_at_relay`).
- Tests likely touched: `tests/test_late_scene_repro.py`,
  `tests/test_scene_2a_corridors.py` (console placement), and the 3B journey
  tests found by grep for `SL-3B-`.

## U10 (optional, after play): engine support

- A worldkeeper `World` method for the turn a fact was asserted, plus a beat
  `after:` field. And/or a worldkeeper place query usable in `when:`. Each
  goes in its own Ringer task, tests-first in `packages/worldkeeper`, with
  `storygame` only adapting. Do it only if playtests show the approximations
  in U5 feel mechanical.

## Paid proof

After U1 to U4, and again after U8: one smoke, then a whole-span bench run on
the blind player, 2A to 3B, with an estimate written before and the actual
after. Measures: the earned-transition rate (80% bar) and stalled turns per
scene. Also count turns where the player asked a companion "what now". This
is a new reading, with no pass bar until the owner sets one.

| Remaining five (2026-12-22) | Design `remaining-five-design-2026-12-22.md`. PR A official wording merged as #1003; PR B 3B office door merged as #1004; PR C 2B affordances merged as #1005; PR D 3C ladder open (an idle player now gets Michelle's warning at turn 3, Michelle answering on air at turn 5, Rebecca at the case, the prisoners taking her at turn 7, the pump call; the active path keeps its cues; engine: in a resolution scene a fact a beat also sets keeps its cue); then E relief-valve axis (after a staging trace) |
| Staging replay 2026-12-22 at 81ef7996 (2B, 3B, 3C; 33 billed turns) | 3C reaches its ending in 9 turns with the new ladder (Michelle copies, the prisoners take Rebecca, the pump call, pumps and barrier). 3B exits to 3C in 10 turns. 2B exits only by the supervisor recovery (turn 14): the cart, radio and distraction commands matched locally but the model often refused or the reply was rejected ("That did not work."). Fix in `story/exact-handoff-heist`: SL-2B-A r1 and r2 and SL-3B-A r1 get `draft_exact_handoff`, the technique 1A already uses, so short forms such as "Shove the cart of binders." and "Open the relief valves." are delivered deterministically; wordier phrasing still goes to the model. PR E (relief-valve axis) is dropped: "open" works without an axis locally, so the miss was the model's choice. Replay again after this merges |
| Staging replay 2 at 3a4c251d (2B, 3B; 19 billed turns) | 2B exits at turn 9 and 3B at turn 10, no dead end. 2B rejections fell from 6 of 14 turns to 1 of 9, but the model still answered a shove with "it doesn't budge" because of the cart's wheel, wording written in this work. Fix in `story/2b-cart-no-wheel`: the wheel is removed from the cart wording (subtractive), and "the night clerk's radio" counts as the radio. Replay 2B once after this merges |
| Staging replay 3 at 834380b2 (2B; 14 turns) and the real cause | Every matched 2B cart, radio and distraction command answered "That did not work.", even after exact handoff. Reproduced locally with the live draft path (`run_draft_line` and a stubbed reply): the authored text of SL-2B-A r1, r2 and r3 ended with `file_retained_2b` ("left behind as bait"), a term owned by the name-choice scene SL-2B-B, which the live leak check refuses before it is earned. The heist therefore never delivered live in any replay; the scene exited only through the supervisor recovery. Fix in `story/2b-heist-leak`: SL-2B-A shows the file with a new line `file_kept_2b` (\"She was not lost. She was kept here for Brandon to find...\") that carries no guarded term, and the bait line `file_retained_2b` stays in the fact fallback and SL-2B-B (the seeded entry snapshot now reaches 3B at turn 38 instead of 43 and no longer fires the three missed-window events, so the walk takes the case in time); 3A-C r2 loses the unearned official's term "emergency gate authorization". A new test runs the heist through the live draft path and audits same-scene sibling terms across the middle scenes (four items proven live are allowed by name). Lesson: tests that hand the engine a scripted reply cannot see the leak check; run the stub-model draft path for any claim a player must reach. Replay 2B after this merges |
| Staging replay 4 at 120a00f2 (2B; 8 turns) and draft-trace capture | 0 of 8 turns rejected, but the exact command "Shove the cart of binders." was narrated by the model alone: no authored tip text, no case taken, window closed at turn 5. The same three opening commands deliver the tip in the local live draft path, so the cause is in what the live model returned. The replay report held no draft data on staging. Fix in `story/draft-trace-telemetry`: with `FREYTAG_EXPOSE_TURN_TELEMETRY=1` (already on in staging) the draft turn payload carries `draft_trace` (each piece record: raw model replies, refusals, offered openings, matched claim), and the blind-player report copies it into each turn. Tests: `tests/test_draft_web.py` (2), `frontend/e2e/blind-player.test.js` (1). | Open: replay 5 reads the trace |
| Staging replay 5 at b2664813 (2B, 3B; 19 turns) and cue fixes (design: `cues-3b-2b-design-2026-12-22.md`) | The 2B heist lands live (cart tips, case taken, photograph and signed order shown); both scenes exit with no dead end. Two weak spots: 3B players spent turns 4-10 on the chiming executive screen, which earned nothing before the bargain, and in 2B the name choice was shown only in its own reward text, so it went unnoticed. Fix in `story/middle-cues-3b-2b`: 3B chime now names Charles's channel and shows Rebecca guarding it; new SL-3B-B r3 (reaching for the chiming screen before the bargain makes Rebecca trade the site list to keep Charles out; guarded by a new fact `bargain_fallback_given_3b` set by the fallback beat); SL-3B-D r1 gains screen verbs and exact handoff. 2B: each heist text ends on Brandon whispering the choice (`plate_choice_2b`), turns 5 and 6 keep it alive after the case is taken, walking out with the case counts as keeping the name, the cart text reads right whether or not the model already tipped it. Tests: `tests/test_3b_screen_lever.py` (12), `tests/test_2b_name_choice_cue.py` (18); pins updated. | Open: replay 6 |
| Staging replay 6 at 355b3706 (2B 17 turns, 3B 10) and the note dead end | 3B: office entered at turn 2, files and bargain at turn 3, Charles on the screen at turn 4, relay and exit at turn 10. 2B: the cart heist landed at turn 3 and the name choice at turn 4 (taken through the model). Then no exit in 17 turns: the runner's note is the only way to earn `friend_reply_received`, its window closed at turn 7, the model said Kristin had no note, and the supervisor recovery beat only covers an unchosen name. Fix in `story/2b-note-dead-end`: new beat `note_recovery_2b` (turn 8, name chosen and no reply yet: the runner takes Kristin's nod for her answer), exact handoff and article-free phrases on SL-2B-C r3 so "Write Shelly on the folded note." delivers even when the model denies the note. Tests: `tests/test_2b_note_dead_end.py` (9). | Open: replay 7 |
| Replay 7 (dd059ede) polish | 2B exits by play in 5 turns. SL-2B-A r2 cart text no longer tips an already-fallen cart a second time ("Rocking or upright, it goes over for good…"); 2C Rebecca's technician line now states the leverage (the badge number is read aloud in every aisle and she has not named whose hands it is in). Test `tests/test_2b_cart_and_badge_tail.py`. | done |
| Replay 8 (0c4eee81) cart echo | Cart beat no longer redescribes the spill the model already narrated: "Rocking or upright, he puts his shoulder to it until nothing is left standing, binders and all, and every head in the archive turns." (`binders` kept for the delivery must_convey). | done |
| Brandon comic voice | Owner-approved riffs added on existing beats, no new turns: 1B (disciplined voice, oiled door), 1C (four letters), 2A (three questions), 2B (pipe; "Not a tape" guarded on `stranger_knows_script`), 3A ("Still three", guarded on `badge_craft_noted`), 3B (key under the mat). 3C: smoke set up in the 3B relay beat and, in 3C, a scorched-black housing with bitter air in the entry plus "hoarse and coughing on the fumes" in his relay call (replay 9: a smoking prop in the entry sent the player on a three-turn put-it-out chore, so fumes are in the air, not an object), then the farewell `lines.theorist_farewell_3c` (ellipses only there) opens the ending text so every path shows it once (replay 9: the escape delivery text never showed on the barrier path) Fate stays uncertain. Design by Opus; test `tests/test_theorist_voice.py`. | done |
| Forced clues and consequence backstops in 1A and 1B | Audit found only 1A and 1B had no turn-based way out. Typed exact commands now deliver the drawer card (1A) and the bench clues, the question to the stranger and the gate (1B), with the phrasing widened ("reach under the desk drawer", "feel underneath", and so on). Idle players get a hint ladder, then a consequence, not a hand-out. 1A: officer rams the drawer (turn 8), a white corner flicks into view (9), the card drops at Kristin's feet while an officer watches and she is marked by the patrol (12). 1B: the stranger glances at the bench (3), mouths "under it" (5), takes the clues himself and leads her down the drain (7). Backstops set a world-only marker and a new bridge commits the facts, so the existing drawer and bench hint cues stay staged. The handoff now delivers only facts that have a delivery. Idle-scene test no longer accepts reaching the turn cap. | done |
| Last prose-only retry before the generic refusal, and 3C floodwater | When a drafted reply fails its checks and the one repair also fails, the engine now asks the model once more for prose and attempt only (a concrete obstacle already in the scene plus one character line). Everything else in the reply is blanked, so nothing in the world changes, and the prose goes through the same name and leak checks. Only if that also fails does the old "That did not work." line appear. A scripted test model with no entry for this try treats it as unavailable. The 3C entry text named water that was not a declared thing, which made "water" fail the name check in the 3C replay; `floodwater` (aliases water, flood) is now a fixed thing in the maintenance network. The refusal line itself is unchanged: the scorer and about 30 tests key on its prefix, and the retry makes it rare. | done |
| 1A unread-card backstop (replay 10 dead end) | Replay 10 on staging: the player found the card by their own search at turn 10, could never read it (the laptop is in the truck and every laptop command was refused), so the exit's lead fact never came true and 1A never ended. New beat `card_unread_1a` (turn 12, only when the card is found and the lead is not yet known) puts the read in the truck, sets its own marker `card_read_1a` plus the patrol-return pressure, and a new bridge commits the lead facts without marking the player (no officer saw this search). Opus reviewed the wording and the three fixes. Replay 10 also showed no "That did not work." in 1A, 1B or 3C, and the last retry rescued a floodwater turn in 3C and a gate turn in 1B. | done |
| Last-retry trace | Replay 11 (1A on 351d9e2e) showed "That did not work." for "Reach beneath the workstation drawer." with only two model calls logged, so it is unknown whether the new last prose-only try ran and failed or never ran. A failed last try (no answer, unreadable, or refused again) is now recorded in the line's record: its raw reply, refusals and a third model call. The player-facing result is unchanged. | done |
| Forced finds survive a refused invention | Replay 11, turn 9: "Reach beneath the workstation drawer." was an exact forced find, but the model's draft named the find as a made-up "small metallic object", both drafts were refused for the unknown name, and the card was missed (the next phrase found it). When a forced exact find applies, only the model's refused changes are now dropped (valid ones are kept), since the authored find owns the world change. Opus vetted the fix and narrowed it from dropping everything. The drawer phrases also accept "examine", "run my hand/fingers" and "feel along". | done |
| 3C pumps forced; thing-elsewhere refusal (2026-12-22) | Opus triage ranked the stalled 3C pump commands (11 turns lost in replay 10) and 1A laptop refusals highest. SL-3C-C r1 is now `draft_exact_handoff` with wider verbs (power, turn on, switch on, restart, run) and things (maintenance pumps, pump, drainage pump), so the step lands even when the model improvises a block; looking at the pumps does not deliver it. Root cause of the 1A laptop refusal: the card-reading claims need the laptop in reach and it is in the truck, so "Get my laptop from my truck" was answered "finds no laptop here". The refusal line now says where a named thing is when it sits in another reachable place and is not hidden ("Kristin's laptop is on the center console of Kristin's truck."); later-scene and hidden things keep the plain line. Option 1 (engine walks Kristin to the truck first) remains a possible follow-up and would need to respect the patrol and the officer at the door |
| 3A official ending lines exclusive (2026-12-22) | Opus triage flagged the two 3C ending lines about the senior official (stayed sealed behind the treatment-wing door vs came up through the surface gates). A test showed a real hole: after the turn-10 beat leaves him behind, the framed-official claims stayed earnable, so both facts and both lines could play. SL-3A-D r1 and r2 now require `official_left_behind: false`. The ending lines are unchanged to keep their emotional weight; Opus's optional sharper rewrites were not applied |
| Staging replay 13 at 5b358cfd (3A 12 turns, 3C 6) and the ticket lure (2026-12-22) | 3C now ends in 6 turns (was 15): "Power the maintenance pumps." delivers the pump and barrier step. 3A exits by play at turn 12 with no refused turns; the official is left behind at turn 10. The model invented a notched door on the 3A landing because the held ticket's catalog description named it (four stuck turns); the description now only says the ticket marks the way down to her holding block, and the door stays in the 2C delivery text. Left as is: "use my authorization on the surface gates" in 3A is answered coherently (the gates are far above) and Michelle recovers the turn. Spend 18 turns, ledger 315 of 345 |
| Per-verb refusal lines (2026-12-22, Opus design) | The engine's last-resort line is now chosen by the command's first verb (look, take, use, force, talk, go, generic) in `storygame/runtime/draft_refusal.py`: each line starts the action and stops before it takes effect, names one visible thing (never the thing the command named; people only on non-take/force lines), and rotates by turn. Never says a thing is absent or implies partial success. Missing-name and located-thing lines keep priority; "That part was not done. Type it again." is unchanged. The scorer term `fallback(names one visible thing)` accepts the new lines. A per-story override (`lines` keys `refusal_<class>_<n>`) was not built; the engine defaults are story-agnostic |
| Staging replay 14 at 474ab4d5 (3A 12 turns) and the treatment-wing door (2026-12-22) | 3A exits by play at turn 12, no refused turns; the ticket no longer lures the player to a notched door. One miss: the narration put the runner "at the treatment-wing door" for five turns, then "Knock on the treatment-wing door." was answered "finds no treatment-wing door" because the door was never a world thing (narrated things must be world entities). Declared fixed `treatment_wing_door` in 3A (detention level, scoped aliases treatment wing door / door to the treatment wing; text does not claim it is sealed, since the wing is open until the turn-10 beat). Not yet replayed. Spend 12 turns, ledger 327 of 345 |
| 1B forced finds: photograph and gate code (2026-12-22) | Showing the photograph to the stranger (SL-1B-B r1) and asking Brandon for the gate code (SL-1B-C r2) now land even if the live model ignores the command: both claims hand off exactly, and their evidence accepts article-free phrases (`for gate code`, `to open gate`, `photograph to`). Tests: `tests/test_1b_forced_finds.py` (18). Not yet replayed live |
| Forced finds carry real costs and rewards (2026-12-22) | One thread, designed with Opus: when Kristin waits, someone else makes the move and later scenes read it. 1B idle take-over now also marks her (a flashlight finds her face, a patrol radio reads her description); 1C entry has two new lines (patrol cars reading her description, Brandon checking every corner and finding a wall), read from `player_marked_by_patrol` (also set by the 1A card timeout) and `stranger_took_over_1b`. 1B gate code line shows the unease instead of "trusts him less"; 2A reader callback gives `theorist_retains_system_access` its first reader. 3B idle bargain: 3C prisoners scene has Michelle answer Rebecca ("You gave us a list. That was the deal."). Active rewards: 3B voice reveal gains the false-flood line; 3C pump step is now a scene (pumps coughing back to life, barrier held, wet to the knees). 2B and 3C timeouts already had readers (no change). Ending text untouched. Tests: `tests/test_forced_finds_have_costs.py` (15); two pins adjusted. Not yet replayed live |
| Staging replay 16 at 9763848d (1B, 1C, 3B, 3C; 29 turns, ledger 369 of 390) and the denying lead (2026-12-22) | All four scenes exit by play or reach the ending; the 1B gate-code line and the 3C pump scene landed live. Waiting costs are not seen live (each blind run starts a scene fresh and plays actively); tests cover them. One miss: 3C turn 6 published the model's "controls are not immediately visible" and then the authored pump scene. Cause: the model had also invented a scenery map, and any addition kept the model's prose in front of a forced find. Fix: a forced exact find keeps only additions a change names, so a lead that merely denies is replaced by the authored scene; a real change still keeps the model's narration of it. Tests: `tests/test_forced_find_drops_a_denying_lead.py` (8; red without the fix). Not yet replayed. 3C turn 3 "finds no guards here" left as is |
| Narrated guards and the 3A messenger are real things (2026-12-22) | Replay 16 turn 3 ("Confront Rebecca and her guards.") got "Kristin finds no guards here." because the guards were only narrated. The existing guards group (display name now "guards", scoped names guard, corridor guards, her guards, armored guards, armored team(s)) is placed in 1C on the dock ramp, in 3A at the far doors (the lockdown fact moves them to sealing the block), and in 3C with Rebecca (they move to her side when she reaches the case). 3A gets a messenger character (Opus reviewed; named so it cannot collide with 2B's runner or a model-invented courier). New `tests/test_3c_executive_guards_are_a_group.py` (11). Pins updated: 3A narration size, fact effects, scoped aliases. |
| 1B stranger's script is a forced find (2026-12-23) | Replays 18 and 19 never delivered the stranger mouthing the loudspeaker's words, so the 2B "Not a tape" payoff had no setup. SL-1B-G r1 now hands off exactly (`draft_exact_handoff`) and its evidence accepts article-free forms (listen to, look at, man/stranger while broadcast plays, across path, emergency statement). Replay 22 confirmed live that the oiled-door line (1B), "Still three" (3A) and the 2A badge cost line land; four letters (1C), three questions (2A) and the key under the mat (3B) landed in replays 18 and 19. New `tests/test_1b_stranger_script_is_forced.py` (8). |
| Staging replays 18-23 on the comic lines and guards (2026-12-23) | Replay 18 (1B, 1C, 2A, 3A, 3B blind runs, 40 turns) and scripted replays 19-23 (about 70 turns, ledger 474 of cap 480) confirmed live: 1B stranger "disciplined" line (after #1031) and oiled door, 1C four letters, 2A three questions and the badge cost line, 3A "Still three", 3B key under the mat, and the 3A guards. Left as is: 3B turn 9 model refusal of the broadcast controls (fits the relay bottleneck) and the 3A "runner"/"messenger" wording (the player gets "comes up empty" while the messenger is away; renaming broke 15 tests). Scripts: `scripts/ringer/middle-playthrough/` replay 17-23. |
| 3C finale reachable, plate gone once scraped, record line (2026-12-23) | Opus's whole-game review of staging run `fullrun1` (82 turns, ending reached) found the 3C pump and barrier find missed the player's plain words ("barrier controls", "with my authorization", "reach"), the scraped brass plate still glinting in 2B to 3C, and a "development record" line paying off something the player never saw. Widened the finale claim; scraping the name now moves the plate to Brandon; the collapse line now says the scraped name leaves nothing saying who built JANUS; the surge ending line no longer says nobody knows how many while the captives are out. Left for the owner: reordering the ending so the farewell is last needs an engine change and could disturb the ending. |
| 1A exit matches the officer (2026-12-23) | Opus's whole-game review: with Officer Reyes blocking the door, the card-reading cue said she reaches the truck before the patrol comes back, and the patrol-returns cue announced a patrol turning onto the street while he was still inside. The card cue now has a branch where she slips past him and his radio reads out her description (the marked-by-patrol cost was already set by that route); the patrol-returns cue has a branch where a second car pulls up. |
| 2B/2A/3B/3A review fixes (2026-12-23) | From Opus's whole-game review: the note storylet now accepts the first name and "on the folded note" wordings (the player was told "there is no note" right after receiving it); the 2B stock-taking cue is skipped once the case is taken; the 2B confession is now whispered in Brandon's own voice, and the photograph lines say Kristin was the one left free on purpose (Opus corrected its first reading: "she" was Kristin, not Michelle); 3B's "He does not wait to be told" became "He has already decided." so it is true whether or not Kristin asked; the 2A entry shows Brandon's empty steel case on his shoulder strap, placed as a real thing, so the 2C swap is set up; 3A gets a Brandon line in the lockdown beat. Checked and left alone: the 3A "empty reply" was the parser's standard "I don't understand" rejection, not an empty published narration. |
| Run-2 review fixes (2026-12-23) | From Opus's score of the second whole-game run (fun 7, continuity 6, cohesion 7, pacing 7): 3B diagnostics no longer assumes a county badge Kristin never took (badge text only when `badge_taken`); 3B Charles takes the screen with a real line; 2C Brandon's "Yes" is answered to Rebecca's offer; 3A Michelle cues what the official will believe (paper or a voice he trusts); 1A drawer search "for the white corner" is a forced find; 3C "Give my gate authorization to Michelle" is a forced hand-over (claim made voiceable, pin updated); 2B "Write my answer on the folded note" is delivered. Left alone on purpose: blunt "take the badge" stays a cost the model may impose (3B now copes either way); the same-turn beat ordering (2B thumbnail, 2A supervisor, 1A patrol) needs an engine change and is proposed separately. |
| Timed lines chosen after the turn (2026-12-23) | Run 2 showed three timed lines contradicting the turn that triggered them. The engine already picks a "trailing" beat's text after the turn's changes; three beats with state-dependent text simply lacked the flag. Marked `inspection_window_2a`, `audit_window_2b` and `audit_nudge_2b` as trailing (no engine change). Tests: the scrape turn no longer says "he has not moved his thumbnail"; the diagnosis turn no longer says the supervisor lost patience; a quiet turn still fires them. Old pins updated: the replay test now treats `supervisor_impatience_2a` as already fired (a real run fires it at turn 3), the complication-text test makes earlier entries false for trailing beats. Not done: 1A `patrol_returns_1a` ("coming back to the house" printed after Kristin has left): making it trailing with an elsewhere line loses the text when the scene changes the same turn, so it needs a separate look. The other 19 beats with state-dependent text are unchanged until a run shows a stale line. |
| Patrol and window lines, Opus review (2026-12-23) | 1A `patrol_returns_1a` lines reworded so they are true wherever Kristin is (the street, not the kitchen); the beat stays plain so it still prints on the turn she leaves. New `officer_entered_house` fact (set when the officer walks in) lets `patrol_leaves_1a` show him walking out the front door instead of vanishing. `home_search_narrows_1a` no longer says the patrol that just left is still checking cars. 2A `inspection_window_2a` and `inspection_nudge_2a` no longer fire for a player who already has corridor access (fallback now "glances at his watch and waves them on"). 2B `audit_nudge_2b` thumbnail line is skipped once the plate is decided. Not done: "Question the federal officers" answers "they are not here" while the officers are outside by the car (engine located-thing line for people). Tests: `test_patrol_and_window_lines.py`; five older 1A/trailing tests now read their patrol text from the story source. |
| People in another place are located, not "not here" (2026-12-23) | Run 2, 1A command 7: "Question the federal officers." printed "…they are not here" while the officer stood at the front door. Causes: the request lists a person only when the command names them, and "federal officers" matched no alias (names were whole-name only), so the model improvised. Fix, with Opus: (1) worldkeeper `World.named_in` matches characters and groups with the leading article dropped and an optional plural; new `World.people_elsewhere`; (2) in the draft path a command that starts with a close-contact verb (ask, question, tell, show, give, take, search…) and names only people standing in another reachable place is answered by the engine with no model call: "The officer is outside the house, by the front door. <one of three rotating closing sentences>". It stays with the model when the command has a travel word, a signalling or channel word (radio, phone, shout, wave, watch, listen, over the…), names something in Kristin's own area, names a companion, or names a person an offered claim covers. Words that only say where the person is ("at the front door", "outside the house") do not defeat it. The refusal is a rejected piece, so the turn passes and the officer's entrance beat still fires. Tests: `tests/test_people_in_other_places.py`, `packages/worldkeeper/tests/test_people_named_by_descriptor.py`; two Ringer rounds (green 1, narrowing from Opus's review), both first-try passes. Not done: 1A arrival beat still says "Two officers get out" (other 1A text refers to "the officers", so changing it is a wider rewrite; the second officer is not a world entity). |
| One officer in 1A (2026-12-23) | The arrival line said "Two officers get out" but the world holds one officer, so "question the other officer" was improvised. Decision with Opus: one officer, no partner (a partner would imply watching the truck, sneaking past him, a fight, none of which any fact or cost tracks; it also keeps the quiet-threat shape: one man, one car, a radio, a strip of tape). Edited: `patrol_arrives_1a` ("An officer gets out, looks the street over once, and walks to the front door"), SL-1A-C r1/r2 text and `earn_when`, its notes, and `not_yet_known` in 1A.match.yaml; match aliases still accept "officers". Pins updated: `test_discovery_data.py`, `test_cloudflare_transport.py`. Test: `tests/test_1a_one_officer.py`. |
| Run 3 fairness, PR1 (2026-12-23) | Third whole game (Opus: fun 7, continuity 6, cohesion 7, pacing 7). Full plan from Opus saved in `run3-fix-plan-2026-12-23.md`. This PR: 3A `signal_recovery_3a` waits for the turn's changes and never fires after the player earned the signal (the run-3 unfair "two blocks stay shut" cost); signal find also accepts "tell Michelle to give it or free the captives"; 3A `override_deadline_3a` and 3C `evacuation_recovery_3c` guarded against their own earned finds; audit test over every scene lists beats that repeat an earnable outcome. 2B: removed the stray `sweep_let_them_walk` delivery that attached to the 1A back-door find (repeated back-door text and Rebecca's false "The sweep let you walk"). 2C: the swap now puts the real case back with Kristin and the find accepts "swap the real case for the empty twin"; 3C starts with the authorization on Kristin; gate-status panel reads out only. Tests: `test_recovery_beats_respect_earned_outcomes.py`, `test_swap_and_sweep_facts.py`. Next: PR2 (officer name, unknown names, Brandon voice, 3C lines), PR3-4 engine, PR5 3B timing, PR6 ending (owner approval). |
| Run 3 names and voice, PR2 (2026-12-23) | 1A: the phone find no longer lists the officer's name as a leak term (it hid him from the model's list, so "Approach the federal officer" fused him with Walt); the officer is shown as "the officer" until `officer_name_known` (never set); five authored lines that said "Reyes" now say "the officer"; the back-door backup line leads in with Kristin looking. 2B: Brandon's name dropped from two plate-find leak terms; the folded note and the runner are things, put in Kristin's palm and two steps from the aisle when the plate is decided. Aliases: `small white object`, `runner` (scoped), `man in the treatment wing`/`authorizer`, `broadcast console` (3B/3C only; plain "console" stays with the 3B wall box). 3C: pumps text no longer names stairs that do not exist; Rebecca lunges before Kristin pulls the case away. 1B: Brandon's bio now says he talks fast and sideways with dark jokes (replacing "guarded", which the model read as silent). Tests: `test_run3_names_and_voice.py`; pins updated (budget 1B/1C/2B/3A/3B, baseline prompts, presence, fact sets, T30 fixture). Full suite 7421 passed. Live check needed: 1B Brandon speaks, 2B note find, 1A approach the officer. |
| Run 3 engine, PR3 (2026-12-23) | Four fixes. (1) All ten timed lines that were not verbatim are verbatim now: the model's request never carries a timed line's text, and the draft path publishes a timed line only when it is verbatim, so lines like 3C "The surge is on them.", the 3A deadline warning and the 1B pursuit lines never printed live. Guard test: every timed line with text is verbatim. (2) E5: a timed line that cannot show its text this turn waits (`hold_text_beats` in `_activate_pacing`, used by every in-turn pass), and waiting lines go in schedule order (earliest `at_turn`, then package order) so none starves; a bare `_activate_pacing()` still fires everything due. Idle timelines: 3A leaves a turn later (14, limit 17), 3C ending unchanged (15, limit 19, guard test), 3B unchanged, 2B pair prints on turns 2 and 3. 15 old tests that jumped mid-scene with unfired lines now call `engine._activate_pacing()` after the jump; the collision test now pins that the later line waits and is never retried. (3) E2: a granted find with authored text publishes that text alone, with no "comes up empty" sentence or model prose in front of it. (4) E1 dropped: nobody is hidden by their own name in any scene; guard test added. |
| Run 3 engine, PR4 (2026-12-24) | E4: when the judge refuses a find the model asked for, the reply's place changes of things that find's facts would move (`on_assert` moves, never people or groups) are refused too (`find_owns_move`, one repair follows). Run 3, 2C command 3: a refused swap still handed the real data case to Brandon, then the next turn's delivery contradicted where the cases were. E3 (narrated travel with no place change) dropped with Opus: no typed reply field separates walking over from talking at a distance (radio, speakers, calls across a gap), and the only run-3 cases came from the invented "Walt", fixed in PR2; count such replies in the next live run and reopen only if known people appear. PR5 (3B Charles at turn 6) dropped with Opus: after E5 idle 3B already has a line every turn 5-10, and the retiming made Charles speak right after the screen lever, removing the player's choice to bring him on. |
| Run 3 ending, PR6 (2026-12-24, owner approved items 9 and 10) | Item 10: 3C recap now opens with Brandon's confession lines, the burned-hand line follows them ("His burned hand had held the relay open long enough for that confession to go out."), and "The lower levels stand." is gone (it sat beside "went under" and "Two holding blocks never opened"). Item 9: new timed 3C line `sealed_blocks_answer_3c` (turn 2, only when `blocks_sealed_late`, verbatim, sets `sealed_blocks_answered_3c`): Michelle tries the two sealed blocks from the broadcast controls ("We come back for them."), which makes the recap's "names $friend keeps saying aloud" pay off. Opus found the approved last sentence put the captives in Michelle's room, where they never are, so it now reads "She keys the emergency speakers and tells the captives in the maintenance tunnels to keep moving." Alias `panel` added to the broadcast controls. Idle 3C still ends at turn 15 (deadline 19). Emotional landing, dawn paragraph, farewell and Rebecca's unanswered offer untouched. |
| Run 3 find text, PR7 (2026-12-24) | Targeted staging runs (target24, 50 turns) showed the model's prose published in front of an authored find text and contradicting it: 1A phone ("Meet me at the old warehouse at midnight" ahead of the real 4:07am text), 2C swap (cases handed the wrong way in prose, then the authored result), 3A "Talk to Michelle." (Michelle explaining the plan before the authored reunion). Fix (Opus design): when a granted find has authored delivery text and the reply has no additions or commitments and changes only things the find owns (its fact moves, entity and reach ids), the authored text is published instead of the model's retelling; a reply that brings anything else keeps its prose, and a refused find keeps the repair prose. Also: the 1A neighbor goes by first name in all authored text (owner's first-name rule; the model had been writing "Walt Pruitt"). Open and not fixed: 3A idle turns 2-7 are filler, "Question the officer." before the patrol arrives questions the neighbor, one 3A "Wait." gave "That part was not done. Type it again." (needs the staging draft log). |
| Run 3 recheck, PR8 (2026-12-24) | Recheck on staging fc9948c6 (11 turns, ledger 761 of 800): 1A phone and 3A reunion fixed by PR7. Two defects left, both replayed locally by Opus with no billed turns. (1) 1A "Question the officer." before the patrol arrives: the officer has no place so he is not in the request, the only person shown is the neighbor, and the model wrote "the officer, Walt". Fix: when a command names only people who are not here, one standing fact per absent person says "<display name> is not here." (display name respects named_by so the surname cannot appear). (2) 2C swap with no discovery: the swap place changes committed, and the later handoff find moved the real case out of Brandon's hands to Rebecca, so she ended with both cases. Fix: a reply that does not claim a find cannot hand a thing a listed find owns to a person (`find_owns_custody`, repair names the owning handle); moves to places stay allowed. Cost: while that find is offered the player cannot hand a find-owned thing to a companion by hand. |
| 3A idle lines and request trim, PR9 (2026-12-24) | Owner: no idle filler. 3A turns 2-7 printed only the model's generic waiting prose. Seven new verbatim beats (turns 2-7 and 9, each guarded to detention_level and switched off once the lockdown spreads or the uprising starts): a captive hiding his wrist tag, the runner's report (only after the player reached Michelle), the one-word signal the captives all reacted to (Brandon's reaction), the armored teams numbering the blocks, Brandon watching the door reader, the teams finishing the count, a sealed block's radio held to the door. `treatment_wing_sealed_3a` now also records the code deadline as known, so "will expire soon" no longer repeats the runner's line and the signal window keeps turn 11. Idle 3A now leaves at turn 13 (was 14). Root cause of the live "That part was not done. Type it again." in 3A: the request passed its 12 KB limit because every fired timed line stays in `already_shown`, and the turn could never advance. E7: when a request is still too large after the invented-thing trim, the oldest `already_shown` lines are dropped (binary search for the smallest skip); a request that fits is unchanged. Idle audit of the other scenes (empty idle turns): 1A 2-3, 1B 2/6, 1C 7, 2A 2/4, 2B 4/7, 2C 4, 3C 2/9/11-13. 3C needs owner sign-off on wording since it is the ending. |
| Idle lines 3C, 1A, 3A guards, PR10 (2026-12-24) | Owner narrowed idle filler to stretches where a clock runs with nothing happening (a single empty turn while the player gets bearings is fine). 3C turns 11 and 13: two plain radio calls from Michelle (water rising in the maintenance tunnel, pumps dead, barrier open, captives with her; then the choice between the pumps and the lower levels, "the surge decides for us" which plants the ending line); turn 12 stays quiet, ending unchanged. The first wording was rejected by the owner ("stolen", "clicks open", "counting off by twos" under the water, an implied drowning) and rewritten with Opus. 1A: new kitchen-only line at turn 3 noticing the tea has stopped steaming (a clock plant, no voiced worry; the silent cooling beat is unchanged). 3A: `runner_report_3a` no longer fires once the official's experiments are known and keeps only its default text; `tag_hidden_3a` no longer fires after the wrist tags are read. Known and open: idle lines can still print on a turn that grants a find (engine change `waits_for_quiet_turn` approved by the owner, separate PR); the world model keeps Michelle in the broadcast chamber for all of 3C although the pumps call has her leading the captives. |
